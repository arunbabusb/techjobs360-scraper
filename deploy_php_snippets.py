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
local file's; if they match and it's already active, does nothing.

IMPORTANT LIMITATION (learned the hard way on 2026-07-08): the core
/wp-json/wp/v2/plugins endpoint IGNORES the multipart file upload — it only
installs by `slug` from the wordpress.org directory, so every install of a
custom plugin fails with 404 "Plugin not found". The old delete-then-install
flow therefore deleted the live techjobs360-job-board-pro plugin and could
not put anything back. This script now NEVER deletes or deactivates an
installed plugin: a version mismatch is reported as needing a MANUAL update
(wp-admin -> Plugins -> Add New -> Upload, or FTP), and `--build-zips` writes
the ready-to-upload zip files to ./plugin-zips/ for exactly that.
"""

import os
import sys
import io
import re
import zipfile
import logging

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("deploy_php_snippets")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]) and "--build-zips" not in sys.argv:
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

# Files to deploy. Each must already have a standard WP plugin header block.
SNIPPETS = [
    "techjobs360-location-filter.php",
    "techjobs360-location-sidebar.php",
    # Naukri/LinkedIn-grade faceted search for the [jobs] page. Supersedes the
    # two location helpers above as the primary filter UI (it adds its own
    # Location facet), but coexists with them harmlessly — they use different
    # field names and hooks. Registers the _tj_* meta the scraper writes.
    "techjobs360-smart-filters.php",
    # Defers Telegram/WhatsApp/Slack/Discord notifications to wp-cron instead
    # of firing them inline on every job publish (was blocking a PHP-FPM
    # worker per publish at ~once/minute publish cadence).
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
    r = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=15)
    r.raise_for_status()
    return r.json()


def find_plugin(plugins, slug):
    for p in plugins:
        if p.get("plugin", "").startswith(slug + "/"):
            return p
    return None


def set_plugin_status(plugin_file: str, status: str) -> bool:
    r = requests.post(f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_file}",
                       auth=AUTH, json={"status": status}, headers=HEADERS, timeout=15)
    return r.status_code in (200, 201)


def build_zips(out_dir: str = "plugin-zips") -> list:
    """Write wp-admin-uploadable zips for every managed plugin to out_dir."""
    os.makedirs(out_dir, exist_ok=True)
    built = []
    for path in SNIPPETS:
        slug = os.path.splitext(os.path.basename(path))[0]
        zip_path = os.path.join(out_dir, f"{slug}.zip")
        with open(path, "r", encoding="utf-8") as f:
            php_source = f.read()
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{slug}/{slug}.php", php_source)
        log.info("built %s (v%s)", zip_path, get_local_version(php_source))
        built.append(zip_path)
    for dir_path in FOLDER_PLUGINS:
        slug = os.path.basename(os.path.normpath(dir_path))
        zip_path = os.path.join(out_dir, f"{slug}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, _dirs, files in os.walk(dir_path):
                for fname in files:
                    full = os.path.join(root, fname)
                    zf.write(full, os.path.join(slug, os.path.relpath(full, dir_path)))
        with open(os.path.join(dir_path, f"{slug}.php"), "r", encoding="utf-8") as f:
            version = get_local_version(f.read())
        log.info("built %s (v%s)", zip_path, version)
        built.append(zip_path)
    return built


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

    if existing:
        # REST cannot replace a custom plugin (see module docstring), and
        # deleting the live copy first just leaves the site without it.
        log.error("%s: live v%s differs from local v%s — MANUAL update needed "
                  "(run with --build-zips and upload via wp-admin). Live copy left untouched.",
                  slug, existing.get("version"), local_version)
        return False

    log.error("%s: not installed, and the REST API cannot install custom plugins "
              "(wordpress.org-only). Run with --build-zips and upload %s.zip via "
              "wp-admin -> Plugins -> Add New -> Upload.", slug, slug)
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

    if existing:
        log.error("%s: live v%s differs from local v%s — MANUAL update needed "
                  "(run with --build-zips and upload via wp-admin). Live copy left untouched.",
                  slug, existing.get("version"), local_version)
        return False

    log.error("%s: not installed, and the REST API cannot install custom plugins "
              "(wordpress.org-only). Run with --build-zips and upload %s.zip via "
              "wp-admin -> Plugins -> Add New -> Upload.", slug, slug)
    return False


def main():
    if "--build-zips" in sys.argv:
        build_zips()
        return

    log.info("Connecting to WordPress: %s", WP_URL)

    me = requests.get(f"{WP_URL}/wp-json/wp/v2/users/me", auth=AUTH, timeout=15)
    if me.status_code != 200:
        log.error("WordPress auth failed (%s): %s", me.status_code, me.text[:300])
        sys.exit(1)
    log.info("Authenticated as: %s", me.json().get("name"))

    if "--status-only" in sys.argv:
        plugins = list_installed_plugins()
        log.info("FULL INVENTORY: %d plugins installed on the live site", len(plugins))
        for p in sorted(plugins, key=lambda x: (x.get("status") != "active", x.get("plugin", ""))):
            log.info("PLUGIN: %s | status=%s | version=%s | name=%s",
                     p.get("plugin"), p.get("status"), p.get("version"),
                     (p.get("name") or "")[:60])
        watch = SNIPPETS + FOLDER_PLUGINS
        slugs = {os.path.splitext(os.path.basename(p))[0] if p.endswith(".php") else p for p in watch}
        found_slugs = {p.get("plugin", "").split("/")[0] for p in plugins}
        for s in sorted(slugs):
            if s not in found_slugs:
                log.warning("MISSING (managed by this repo but not installed): %s", s)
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
