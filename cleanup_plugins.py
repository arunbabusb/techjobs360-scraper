#!/usr/bin/env python3
"""
Remove unnecessary/duplicate plugins from techjobs360.com via the core
Plugins REST API (same endpoint deploy_php_snippets.py uses).

Targets (from USABILITY_REVIEW_AND_PLUGIN_AUDIT.md, July 2026):

  1. easy-mcp-ai            - public MCP/AI control endpoints; nothing uses
                              them (the scraper talks plain REST). Pure
                              attack surface.
  2. techjobs360-location-filter   - superseded by Smart Filters' own
  3. techjobs360-location-sidebar    Location facet (see deploy notes).
  4. techjobs360-channel-poster (ROOT single-file copy only) - duplicate of
     the folder install; if both are active every job double-posts to
     Telegram/WhatsApp/Slack/Discord. The folder copy
     techjobs360-channel-poster/techjobs360-channel-poster.php is the one
     deploy_php_snippets.py manages and is KEPT (and activated first if it
     wasn't, so channel posting never goes dark during the swap).

Dry-run by default; set EXECUTE=true to actually deactivate + delete.
"""

import os
import sys
import logging

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("cleanup_plugins")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")
EXECUTE = (os.environ.get("EXECUTE") or "").lower() == "true"

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

# Follow redirects to the canonical host so Authorization survives (same
# probe deploy_php_snippets.py does).
try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
API = f"{WP_URL}/wp-json/wp/v2/plugins"

# Plugin IDs are "<dir>/<file-sans-.php>" for folder plugins and just
# "<file-sans-.php>" for root single-file plugins.
CHANNEL_POSTER_KEEP = "techjobs360-channel-poster/techjobs360-channel-poster"
CHANNEL_POSTER_DUPE = "techjobs360-channel-poster"

# Deleted if the plugin ID starts with any of these prefixes.
DELETE_PREFIXES = (
    "easy-mcp-ai",
    "techjobs360-location-filter",
)

# Deactivated but NOT deleted: location-sidebar is still ACTIVE on the live
# site (status check 2026-07-09) and may render a visible location facet.
# Deactivation is reversible from wp-admin in one click; delete it manually
# once the /jobs/ page is confirmed fine without it.
DEACTIVATE_PREFIXES = (
    "techjobs360-location-sidebar",
)


def list_plugins():
    r = requests.get(API, auth=AUTH, params={"per_page": 100}, timeout=30)
    r.raise_for_status()
    return r.json()


def set_status(plugin_id: str, status: str) -> bool:
    r = requests.post(f"{API}/{plugin_id}", auth=AUTH,
                      json={"status": status}, timeout=60)
    ok = r.status_code in (200, 201)
    log.info("  %s -> status=%s: %s", plugin_id, status,
             "OK" if ok else f"HTTP {r.status_code} {r.text[:200]}")
    return ok


def delete_plugin(plugin_id: str) -> bool:
    r = requests.delete(f"{API}/{plugin_id}", auth=AUTH, timeout=60)
    ok = r.status_code in (200, 204)
    log.info("  DELETE %s: %s", plugin_id,
             "OK" if ok else f"HTTP {r.status_code} {r.text[:200]}")
    return ok


def main() -> int:
    plugins = {p["plugin"]: p for p in list_plugins()}
    log.info("Site has %d plugins:", len(plugins))
    for pid, p in sorted(plugins.items()):
        log.info("  [%s] %s (%s)", p.get("status"), pid, p.get("version", "?"))

    failures = 0

    # --- 1) Generic deletions -------------------------------------------
    to_delete = [pid for pid in plugins
                 if pid.startswith(DELETE_PREFIXES) and pid != CHANNEL_POSTER_DUPE]
    # (CHANNEL_POSTER_KEEP doesn't match any DELETE_PREFIXES; the dupe is
    # handled separately below with its keep-copy safety check.)

    # --- 2) Channel-poster duplicate ------------------------------------
    dupe = plugins.get(CHANNEL_POSTER_DUPE)
    keep = plugins.get(CHANNEL_POSTER_KEEP)
    if dupe:
        if not keep:
            log.warning("Root channel-poster copy found but the folder copy "
                        "is MISSING — keeping the root copy so channel "
                        "posting doesn't go dark. Run deploy_php_snippets.py "
                        "first, then re-run this cleanup.")
        else:
            to_delete.append(CHANNEL_POSTER_DUPE)

    to_deactivate = [pid for pid in plugins
                     if pid.startswith(DEACTIVATE_PREFIXES)
                     and plugins[pid].get("status") == "active"]

    if not to_delete and not to_deactivate:
        log.info("Nothing to remove — site already clean.")
        return 0

    verb = "Will" if EXECUTE else "[DRY-RUN] Would"
    if to_delete:
        log.info("%s delete: %s", verb, ", ".join(sorted(to_delete)))
    if to_deactivate:
        log.info("%s deactivate (keep installed): %s", verb, ", ".join(sorted(to_deactivate)))
    if not EXECUTE:
        log.info("Set EXECUTE=true to apply.")
        return 0

    for pid in to_deactivate:
        if not set_status(pid, "inactive"):
            failures += 1

    # Make sure the kept channel-poster is active BEFORE removing the dupe.
    if CHANNEL_POSTER_DUPE in to_delete and keep and keep.get("status") != "active":
        log.info("Activating kept copy %s first…", CHANNEL_POSTER_KEEP)
        if not set_status(CHANNEL_POSTER_KEEP, "active"):
            log.error("Could not activate the kept channel-poster — leaving "
                      "the duplicate in place.")
            to_delete.remove(CHANNEL_POSTER_DUPE)
            failures += 1

    for pid in sorted(to_delete):
        if plugins[pid].get("status") == "active":
            if not set_status(pid, "inactive"):
                failures += 1
                continue
        if not delete_plugin(pid):
            failures += 1

    log.info("Done. %d failure(s).", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
