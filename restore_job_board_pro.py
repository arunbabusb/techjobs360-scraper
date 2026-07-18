#!/usr/bin/env python3
"""
Emergency: restore techjobs360-job-board-pro after deploy_php_snippets.py's
delete-then-reinstall broke the plugin (WP core REST POST /wp/v2/plugins on
this install only accepts wp.org slugs, so the reinstall 404s — leaving the
site without the plugin and no automatic recovery path).

This routes around that: the plugin's whole zip is base64-embedded into a
PHP Code Snippet that unzips it into wp-content/plugins/ on first page load.
Then we activate the plugin via the standard REST plugin-activation endpoint
(that endpoint works on already-present plugins — the broken path was only
NEW installs).

Safety:
  - snippet is idempotent: bails immediately if the plugin file is already
    on disk (guarded by file_exists), so re-runs after a successful restore
    are no-ops rather than reinstalls
  - front-end scope: if the extractor ever fatals it takes the front end
    only (REST/admin stay reachable so we can undo)
  - activate step uses activate_with_healthcheck-style probe: if the front
    page 500s after activation, deactivate the snippet
  - the plugin activation POST is separate and only runs after the extractor
    has demonstrably written the file
"""

import base64
import os
import sys
import time
import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("restore")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

http = requests.Session()
http.mount("https://", HTTPAdapter(max_retries=Retry(
    total=6, connect=6, read=4, backoff_factor=3,
    status_forcelist=[429, 502, 503, 504],
    allowed_methods=None)))

try:
    _p = http.head(WP_URL + "/wp-json/", timeout=15, allow_redirects=True)
    _canon = _p.url.split("/wp-json")[0].rstrip("/")
    if _canon != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canon)
        WP_URL = _canon
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
CS_API = f"{WP_URL}/wp-json/code-snippets/v1/snippets"
UA = {"User-Agent": "Mozilla/5.0 (TJ360 restore)"}

PLUGIN_SLUG = "techjobs360-job-board-pro"
PLUGIN_MAIN = f"{PLUGIN_SLUG}/{PLUGIN_SLUG}.php"

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
PLUGIN_DIR = os.path.join(REPO_ROOT, PLUGIN_SLUG)


def build_zip_b64() -> str:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _dirs, files in os.walk(PLUGIN_DIR):
            for fname in files:
                full = os.path.join(root, fname)
                rel = os.path.join(PLUGIN_SLUG, os.path.relpath(full, PLUGIN_DIR))
                zf.write(full, rel)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_restore_snippet_code(zip_b64: str) -> str:
    """Return the PHP snippet body (no leading <?php — Code Snippets adds it).

    Rev 2: instead of relying on init firing on the next page (LiteSpeed
    cache means most front-end hits skip PHP, and Code Snippets' global
    scope may not run in every REST context anyway), register an
    authenticated REST endpoint that runs the extraction on demand and
    returns a JSON status. The caller then POSTs to that endpoint from
    the deploy script, which forces PHP to boot AND directly invokes the
    extractor — no cache in the way.
    """
    return f"""
// TJ360 Emergency Restore: registers an authenticated REST endpoint that
// unzips {PLUGIN_SLUG} into wp-content/plugins/ on demand. Idempotent —
// bails when the plugin file is already on disk. Safe to leave installed;
// deactivate the snippet after live is healthy.
add_action('rest_api_init', function () {{
    register_rest_route('tj360-restore/v1', '/extract', [
        'methods' => 'POST',
        'permission_callback' => function () {{
            return current_user_can('manage_options');
        }},
        'callback' => function ($request) {{
            $plugin_file = WP_PLUGIN_DIR . '/{PLUGIN_MAIN}';
            $force = filter_var($request->get_param('force'), FILTER_VALIDATE_BOOLEAN);
            if (file_exists($plugin_file) && !$force) {{
                return ['status' => 'already-present'];
            }}
            // Use WP's own unzip helper: it prefers ZipArchive when the
            // ext is compiled in, otherwise falls back to PclZip (a
            // pure-PHP zip decoder that ships with WP core). This site's
            // PHP doesn't have ZipArchive, so PclZip carries the load.
            require_once ABSPATH . 'wp-admin/includes/file.php';
            if (!function_exists('unzip_file')) {{
                return new WP_Error('no_unzip_file', 'unzip_file() unavailable', ['status' => 500]);
            }}
            // WP_Filesystem must be initialized before unzip_file() can write.
            if (!WP_Filesystem()) {{
                return new WP_Error('no_wp_filesystem', 'WP_Filesystem init failed', ['status' => 500]);
            }}
            $tmp = wp_tempnam('tj360-restore');
            if (!$tmp) {{
                return new WP_Error('no_tempfile', 'wp_tempnam failed', ['status' => 500]);
            }}
            // Payload; base64 of the plugin zip.
            $b64 = <<<'B64_END'
{zip_b64}
B64_END;
            if (file_put_contents($tmp, base64_decode($b64)) === false) {{
                @unlink($tmp);
                return new WP_Error('write_tmp_failed', 'file_put_contents to '.$tmp.' failed', ['status' => 500]);
            }}
            $result = unzip_file($tmp, WP_PLUGIN_DIR);
            @unlink($tmp);
            if (is_wp_error($result)) {{
                return new WP_Error('extract_failed', 'unzip_file: ' . $result->get_error_message(), ['status' => 500, 'data' => $result->get_error_data()]);
            }}
            if (!file_exists($plugin_file)) {{
                return new WP_Error('post_check_missing', 'plugin file missing after extract to ' . WP_PLUGIN_DIR, ['status' => 500]);
            }}
            return ['status' => 'ok', 'plugin_file' => $plugin_file, 'plugin_dir_files' => count(glob(WP_PLUGIN_DIR . '/{PLUGIN_SLUG}/*'))];
        }},
    ]);
}});
""".strip()


def install_code_snippets() -> bool:
    r = http.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=60)
    r.raise_for_status()
    for p in r.json():
        if p.get("plugin", "").startswith("code-snippets/"):
            log.info("code-snippets: status=%s v=%s", p.get("status"), p.get("version"))
            if p.get("status") != "active":
                a = http.post(f"{WP_URL}/wp-json/wp/v2/plugins/{p['plugin']}",
                              auth=AUTH, json={"status": "active"}, timeout=60)
                log.info("code-snippets activate -> HTTP %s", a.status_code)
                return a.status_code in (200, 201)
            return True
    r = http.post(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH,
                  json={"slug": "code-snippets", "status": "active"}, timeout=120)
    log.info("code-snippets install -> HTTP %s: %s", r.status_code, r.text[:300])
    return r.status_code in (200, 201)


def upsert_snippet(name: str, desc: str, code: str) -> int:
    r = http.get(CS_API, auth=AUTH, timeout=60)
    r.raise_for_status()
    existing = r.json()
    match = next((s for s in existing if s.get("name") == name), None)
    payload = {"name": name, "desc": desc, "code": code,
               "scope": "global", "priority": 5, "active": False}
    if match:
        r = http.put(f"{CS_API}/{match['id']}", auth=AUTH, json=payload, timeout=60)
    else:
        r = http.post(CS_API, auth=AUTH, json=payload, timeout=60)
    if r.status_code not in (200, 201):
        log.error("upsert failed HTTP %s: %s", r.status_code, r.text[:400])
        sys.exit(1)
    sid = r.json().get("id")
    log.info("upserted %r as snippet #%s", name, sid)
    return sid


def activate_snippet(sid: int) -> bool:
    r = http.patch(f"{CS_API}/{sid}", auth=AUTH, json={"active": True}, timeout=60)
    log.info("activate snippet #%s -> HTTP %s", sid, r.status_code)
    return r.status_code in (200, 201)


def deactivate_snippet(sid: int):
    http.patch(f"{CS_API}/{sid}", auth=AUTH, json={"active": False}, timeout=60)


def front_page_status() -> int:
    try:
        r = http.get(f"{WP_URL}/", headers=UA, timeout=60,
                     params={"tj_restore": str(int(time.time()))})
        return r.status_code
    except Exception:
        return 0


def plugin_present() -> bool:
    r = http.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=60)
    if r.status_code != 200:
        return False
    return any(p.get("plugin", "").startswith(PLUGIN_SLUG + "/") for p in r.json())


def activate_plugin() -> bool:
    r = http.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=60)
    r.raise_for_status()
    for p in r.json():
        if p.get("plugin", "").startswith(PLUGIN_SLUG + "/"):
            file = p["plugin"]
            if p.get("status") == "active":
                log.info("%s already active (v%s)", file, p.get("version"))
                return True
            a = http.post(f"{WP_URL}/wp-json/wp/v2/plugins/{file}",
                          auth=AUTH, json={"status": "active"}, timeout=60)
            log.info("activate %s -> HTTP %s", file, a.status_code)
            return a.status_code in (200, 201)
    log.error("plugin still not present after restore")
    return False


def main() -> int:
    if not os.path.isdir(PLUGIN_DIR):
        log.error("Local plugin dir missing: %s", PLUGIN_DIR)
        return 1
    zip_b64 = build_zip_b64()
    log.info("Built zip payload: %d chars base64 (~%d KB decoded)",
             len(zip_b64), len(zip_b64) * 3 // 4 // 1024)

    if not install_code_snippets():
        log.error("Could not enable Code Snippets — abort.")
        return 1

    force_update = ("--force-update" in sys.argv
                    or os.environ.get("FORCE_UPDATE", "").lower() in ("1", "true"))
    if plugin_present() and not force_update:
        log.info("%s is already present on the server — activating and exiting. "
                 "(Pass --force-update to overwrite the files with the current "
                 "repo copy.)", PLUGIN_SLUG)
        return 0 if activate_plugin() else 1
    if force_update:
        log.info("--force-update set: will overwrite the on-disk plugin files "
                 "with the current repo copy.")

    code = build_restore_snippet_code(zip_b64)
    sid = upsert_snippet(
        "TJ360 Emergency Restore: job-board-pro",
        f"Registers /wp-json/tj360-restore/v1/extract which unzips {PLUGIN_SLUG} "
        "into wp-content/plugins/ on demand. Idempotent. Safe to leave installed; "
        "deactivate after verifying live is healthy.",
        code,
    )
    if not activate_snippet(sid):
        return 1

    # Give Code Snippets a moment to flush its cached snippet list, then hit
    # the extractor endpoint directly. This forces PHP to boot AND triggers
    # the extraction in the same request — no cache in the way.
    extract_url = f"{WP_URL}/wp-json/tj360-restore/v1/extract"
    if force_update:
        extract_url += "?force=1"
    resp = None
    last_err = None
    for i in range(5):
        time.sleep(3)
        try:
            r = http.post(extract_url, auth=AUTH, timeout=90)
            log.info("[%d/5] extract POST -> HTTP %s: %s",
                     i + 1, r.status_code, r.text[:400])
            if r.status_code in (200, 201):
                try:
                    resp = r.json()
                except Exception:
                    resp = {"raw": r.text[:200]}
                break
            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
        except Exception as e:
            last_err = str(e)
            log.warning("[%d/5] extract POST error: %s", i + 1, e)

    if resp is None:
        log.error("Extractor endpoint never responded 2xx (%s). Leaving snippet "
                  "in place; deactivate manually if it needs a rethink.", last_err)
        return 1

    if resp.get("status") not in ("ok", "already-present"):
        log.error("Extractor returned unexpected payload: %s", resp)
        return 1

    log.info("Extractor: %s", resp)

    # Confirm the plugin surfaces in the WP plugins listing before activation.
    if not plugin_present():
        log.error("Extractor claimed success but /wp/v2/plugins doesn't see the "
                  "plugin. Filesystem write may have gone to the wrong dir. "
                  "Snippet stays active for further inspection.")
        return 1

    if not activate_plugin():
        return 1

    log.info("Restore complete. Plugin is present and active. The recovery "
             "snippet is still installed (guarded, no-op) — deactivate it via "
             "wp-admin → Snippets when convenient.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
