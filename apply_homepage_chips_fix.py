#!/usr/bin/env python3
"""
Install techjobs360-homepage-chips-fix.php as a live WordPress plugin via the
REST API, so the homepage chip + "Browse by Category" card link fixes go live
without any manual Code Snippets / mu-plugins step.
Uses the same WP credentials as the scraper (WP_URL, WP_USERNAME, WP_APP_PASSWORD).
"""

import io
import os
import re
import sys
import zipfile
import logging
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("apply_homepage_chips_fix")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

# Resolve canonical URL by following redirects (no auth on probe), same as
# apply_css.py — prevents a 403 when WP_URL is non-www and the site redirects
# to www (requests strips the Authorization header on cross-host redirects).
try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass  # keep original WP_URL if probe fails

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
HEADERS = {"Accept": "application/json"}

PLUGIN_SLUG = "techjobs360-homepage-chips-fix"
PHP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{PLUGIN_SLUG}.php")


def read_plugin_version(php_source: str) -> str:
    m = re.search(r"^\s*\*\s*Version:\s*(.+?)\s*$", php_source, re.MULTILINE)
    return m.group(1) if m else ""


def build_zip(php_source: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{PLUGIN_SLUG}/{PLUGIN_SLUG}.php", php_source)
    return buf.getvalue()


def main():
    with open(PHP_FILE, "r", encoding="utf-8") as f:
        php_source = f.read()
    version = read_plugin_version(php_source)
    log.info("Connecting to WordPress: %s", WP_URL)

    me = requests.get(f"{WP_URL}/wp-json/wp/v2/users/me", auth=AUTH, timeout=15)
    if me.status_code != 200:
        log.error("WordPress auth failed (%s): %s", me.status_code, me.text[:300])
        sys.exit(1)
    log.info("Authenticated as: %s", me.json().get("name"))

    list_r = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=15)
    if list_r.status_code != 200:
        log.error("Could not list plugins (%s): %s", list_r.status_code, list_r.text[:300])
        sys.exit(1)

    existing = None
    for plugin in list_r.json():
        if PLUGIN_SLUG in plugin.get("plugin", ""):
            existing = plugin
            break

    if existing:
        if existing.get("version") == version:
            log.info("Plugin v%s already installed.", version)
            if existing.get("status") != "active":
                requests.post(
                    f"{WP_URL}/wp-json/wp/v2/plugins/{existing['plugin']}",
                    auth=AUTH, json={"status": "active"}, headers=HEADERS, timeout=15,
                )
                log.info("Plugin activated.")
            else:
                log.info("Plugin already active.")
            return
        log.info("Replacing installed v%s with v%s...", existing.get("version"), version)
        requests.post(
            f"{WP_URL}/wp-json/wp/v2/plugins/{existing['plugin']}",
            auth=AUTH, json={"status": "inactive"}, headers=HEADERS, timeout=15,
        )
        requests.delete(f"{WP_URL}/wp-json/wp/v2/plugins/{existing['plugin']}", auth=AUTH, timeout=15)

    zip_bytes = build_zip(php_source)
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/plugins",
        auth=AUTH,
        files={"file": (f"{PLUGIN_SLUG}.zip", zip_bytes, "application/zip")},
        data={"slug": PLUGIN_SLUG, "status": "active"},
        timeout=30,
    )
    if r.status_code in (200, 201):
        log.info("Plugin v%s installed and activated.", version)
        return
    log.error("Plugin install failed (%s): %s", r.status_code, r.text[:500])
    sys.exit(1)


if __name__ == "__main__":
    main()
