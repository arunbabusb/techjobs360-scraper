#!/usr/bin/env python3
"""
Deploy TechJobs360 PHP snippet files to WordPress via the core Plugins REST API.

Each file in SNIPPETS already carries a standard WP plugin header ("Plugin
Name: ...", "Version: ..."), the same files documented in README.md as
"deploy via Code Snippets / mu-plugins". This script does that deployment
automatically: it zips each file up as a single-file plugin, installs it
(/wp-json/wp/v2/plugins), and activates it -- the same REST endpoint
apply_css.py's apply_via_snippet_plugin() already uses successfully on this
site, so the host/theme is known to support it.

Idempotent: compares the live plugin's reported "Version" header against the
local file's; if they match and it's already active, does nothing. If a
different version is installed, the old one is deactivated and deleted before
the new zip is installed, so re-running this after editing a snippet's
Version header redeploys it.
"""

import os
import sys
import io
import re
import time
import zipfile
import logging

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("deploy_php_snippets")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

# Resolve canonical URL by following redirects (no auth on probe) -- prevents
# a 403 when WP_URL is non-www and the site redirects to www, since requests
# strips the Authorization header on cross-host redirects.
try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}


def wp_request(method: str, url: str, *, attempts: int = 4, timeout: int = 60, **kw):
    """requests.request with a 60s default timeout and exponential-backoff
    retries on timeouts/connection errors. Authenticated calls bypass the
    LiteSpeed page cache and hit PHP directly; a cold hit on this host takes
    10-15s+ when workers are busy (measured 14s TTFB on /wp-json/ 2026-07-15),
    which is what killed the July 9/15 deploy runs at timeout=15 with no
    retry. Only pass attempts=1 for non-idempotent calls (plugin install)."""
    for attempt in range(attempts):
        try:
            return requests.request(method, url, timeout=timeout, **kw)
        except requests.exceptions.RequestException as e:
            if attempt == attempts - 1:
                raise
            wait = 2 ** (attempt + 1)
            log.warning("%s %s failed (%s) — retrying in %ss…",
                        method.upper(), url, e.__class__.__name__, wait)
            time.sleep(wait)

# Files to deploy. Each must already have a standard WP plugin header block.
SNIPPETS = [
    # NOTE (July 2026 audit):
    #  - techjobs360-location-filter.php / techjobs360-location-sidebar.php
    #    removed: superseded, cleanup_plugins.py deletes them from the site.
    #  - techjobs360-smart-filters.php removed: the live copy is deliberately
    #    DEACTIVATED (job-board-pro >=1.2 renders the /jobs/ filter UI now);
    #    listing it here would re-activate it on every deploy. The repo file
    #    stays as reference.
    #
    # NOTE (2026-07-15): techjobs360-url-hygiene.php and
    # techjobs360-speed-fix.php are NOT deployable here. The core REST
    # POST /wp/v2/plugins only installs by wordpress.org slug — it cannot
    # accept a zip upload, so installing a NEW custom plugin 404s with
    # "plugins_api_failed" (run 29408250920). Both ship as Code Snippets via
    # deploy_code_snippets.py instead (url-hygiene already lives there as
    # "TJ360 URL & SEO Hygiene"). This script can still manage plugins that
    # are ALREADY installed (version check / activate).
    #
    # Defers Telegram/WhatsApp/Slack/Discord notifications to wp-cron instead
    # of firing them inline on every job publish (was blocking a PHP-FPM
    # worker per publish at ~once/minute publish cadence).
    # Live is v2.3.0 (> repo copy) — the no-downgrade guard skips it until the
    # live changes are pulled back into the repo.
    "techjobs360-channel-poster.php",
]

# Full directory-based plugins to deploy (multiple files under one folder).
# Each folder's main file at "<slug>/<slug>.php" must carry the plugin header.
FOLDER_PLUGINS = [
    "techjobs360-job-board-pro",
]


def get_local_version(php_source: str) -> str:
    m = re.search(r"Version:\s*([0-9][0-9.]*)", php_source)
    return m.group(1) if m else ""


def list_installed_plugins():
    r = wp_request("get", f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH)
    r.raise_for_status()
    return r.json()


def find_plugin(plugins, slug):
    for p in plugins:
        if p.get("plugin", "").startswith(slug + "/"):
            return p
    return None


def version_tuple(v: str):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def live_is_newer(existing, local_version: str) -> bool:
    """True when the installed copy is AHEAD of the repo file. The live site
    has been edited past the repo before (job-board-pro 1.2.1 vs repo 1.1.0,
    channel-poster 2.3.0 vs 1.1.0, July 2026) — deploying over that would be
    a silent downgrade, so we skip and warn instead."""
    return version_tuple(existing.get("version", "0")) > version_tuple(local_version)


def set_plugin_status(plugin_file: str, status: str) -> bool:
    # Idempotent (sets a target state), so wp_request's retries are safe.
    r = wp_request("post", f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_file}",
                   auth=AUTH, json={"status": status}, headers=HEADERS)
    return r.status_code in (200, 201)


def delete_plugin(plugin_file: str) -> bool:
    r = wp_request("delete", f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_file}", auth=AUTH)
    return r.status_code in (200, 201)


def deploy_snippet(path: str) -> bool:
    slug = os.path.splitext(os.path.basename(path))[0]
    with open(path, "r", encoding="utf-8") as f:
        php_source = f.read()
    local_version = get_local_version(php_source)

    plugins = list_installed_plugins()
    existing = find_plugin(plugins, slug)

    if existing and existing.get("version") == local_version:
        if existing.get("status") == "active":
            log.info("%s: already deployed and active (v%s).", slug, local_version)
            return True
        if set_plugin_status(existing["plugin"], "active"):
            log.info("%s: already deployed (v%s), activated.", slug, local_version)
            return True
        log.warning("%s: failed to activate existing install.", slug)
        return False

    if existing and live_is_newer(existing, local_version):
        log.warning("%s: live v%s is NEWER than repo v%s -- skipping to avoid a downgrade. "
                    "Pull the live changes into the repo before redeploying this plugin.",
                    slug, existing.get("version"), local_version)
        return True

    if existing:
        log.info("%s: replacing installed v%s with v%s", slug, existing.get("version"), local_version)
        set_plugin_status(existing["plugin"], "inactive")
        if not delete_plugin(existing["plugin"]):
            log.warning("%s: failed to delete old version before reinstall.", slug)
            return False

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{slug}/{slug}.php", php_source)
    buf.seek(0)

    r = wp_request(
        "post",
        f"{WP_URL}/wp-json/wp/v2/plugins",
        attempts=1,  # install is not idempotent — don't auto-retry
        timeout=180,  # unzip + activation hooks can be slow on this host
        auth=AUTH,
        files={"file": (f"{slug}.zip", buf.read(), "application/zip")},
        data={"slug": slug, "status": "active"},
    )
    if r.status_code in (200, 201):
        log.info("%s: installed and activated (v%s).", slug, local_version)
        return True
    log.warning("%s: install failed (%s): %s", slug, r.status_code, r.text[:300])
    return False


def deploy_folder_plugin(dir_path: str) -> bool:
    slug = os.path.basename(os.path.normpath(dir_path))
    main_file = os.path.join(dir_path, f"{slug}.php")
    with open(main_file, "r", encoding="utf-8") as f:
        local_version = get_local_version(f.read())

    plugins = list_installed_plugins()
    existing = find_plugin(plugins, slug)

    if existing and existing.get("version") == local_version:
        if existing.get("status") == "active":
            log.info("%s: already deployed and active (v%s).", slug, local_version)
            return True
        if set_plugin_status(existing["plugin"], "active"):
            log.info("%s: already deployed (v%s), activated.", slug, local_version)
            return True
        log.warning("%s: failed to activate existing install.", slug)
        return False

    if existing and live_is_newer(existing, local_version):
        log.warning("%s: live v%s is NEWER than repo v%s -- skipping to avoid a downgrade. "
                    "Pull the live changes into the repo before redeploying this plugin.",
                    slug, existing.get("version"), local_version)
        return True

    # SAFETY GUARD: WP core REST POST /wp/v2/plugins on this install cannot
    # accept zip uploads for a NEW install — it always tries the wp.org
    # lookup and 404s with plugins_api_failed (see the comment block above
    # SNIPPETS). If we go through with delete-then-install we'll take the
    # plugin OFFLINE with no way to auto-recover (a folder plugin has too
    # many files to inject as a Code Snippet). Only proceed when the caller
    # has explicitly acknowledged they'll manually re-upload on failure.
    force = "--force-folder-reinstall" in sys.argv
    if existing and not force:
        log.error(
            "%s: repo v%s ≠ live v%s but folder-plugin reinstall via REST is "
            "known-broken on this WP (see plugins_api_failed history). Skipping "
            "to avoid taking the site offline. Update the plugin by uploading "
            "the zip via wp-admin → Plugins → Add New → Upload Plugin, then "
            "re-run to verify (or pass --force-folder-reinstall if you have a "
            "manual recovery zip ready).",
            slug, local_version, existing.get("version"))
        return False

    if existing:
        log.warning("%s: --force-folder-reinstall set; deleting live v%s. "
                    "If the reinstall 404s the site will be missing the plugin!",
                    slug, existing.get("version"))
        set_plugin_status(existing["plugin"], "inactive")
        if not delete_plugin(existing["plugin"]):
            log.warning("%s: failed to delete old version before reinstall.", slug)
            return False

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _dirs, files in os.walk(dir_path):
            for fname in files:
                full = os.path.join(root, fname)
                rel = os.path.join(slug, os.path.relpath(full, dir_path))
                zf.write(full, rel)
    buf.seek(0)

    r = wp_request(
        "post",
        f"{WP_URL}/wp-json/wp/v2/plugins",
        attempts=1,  # install is not idempotent — don't auto-retry
        timeout=180,  # unzip + activation hooks can be slow on this host
        auth=AUTH,
        files={"file": (f"{slug}.zip", buf.read(), "application/zip")},
        data={"slug": slug, "status": "active"},
    )
    if r.status_code in (200, 201):
        log.info("%s: installed and activated (v%s).", slug, local_version)
        return True
    log.error(
        "%s: install failed (%s): %s -- the plugin is NOT present on the "
        "server. Upload the repo's zip via wp-admin manually to restore.",
        slug, r.status_code, r.text[:300])
    return False


def main():
    log.info("Connecting to WordPress: %s", WP_URL)

    try:
        me = wp_request("get", f"{WP_URL}/wp-json/wp/v2/users/me", attempts=5, auth=AUTH)
    except requests.exceptions.RequestException as e:
        log.error("WordPress unreachable after 5 attempts: %s", e)
        sys.exit(1)
    if me.status_code != 200:
        log.error("WordPress auth failed (%s): %s", me.status_code, me.text[:300])
        sys.exit(1)
    log.info("Authenticated as: %s", me.json().get("name"))

    if "--status-only" in sys.argv:
        plugins = list_installed_plugins()
        watch = SNIPPETS + FOLDER_PLUGINS
        slugs = {os.path.splitext(os.path.basename(p))[0] if p.endswith(".php") else p for p in watch}
        for p in plugins:
            plugin_slug = p.get("plugin", "").split("/")[0]
            if plugin_slug in slugs or any(s in plugin_slug for s in slugs):
                log.info("FOUND: %s | status=%s | version=%s", p.get("plugin"), p.get("status"), p.get("version"))
        found_slugs = {p.get("plugin", "").split("/")[0] for p in plugins}
        for s in slugs:
            if s not in found_slugs:
                log.warning("MISSING (not installed at all): %s", s)
        return

    ok = True
    for path in SNIPPETS:
        if not os.path.exists(path):
            log.error("%s: file not found.", path)
            ok = False
            continue
        if not deploy_snippet(path):
            ok = False

    for dir_path in FOLDER_PLUGINS:
        if not os.path.isdir(dir_path):
            log.error("%s: directory not found.", dir_path)
            ok = False
            continue
        if not deploy_folder_plugin(dir_path):
            ok = False

    if not ok:
        sys.exit(1)
    log.info("Done. Remember to purge the page cache so the change shows up immediately.")


if __name__ == "__main__":
    main()
