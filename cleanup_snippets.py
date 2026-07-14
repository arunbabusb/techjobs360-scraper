#!/usr/bin/env python3
"""
Delete legacy Code Snippets entries from the live site, keeping only the
TJ360 fixes the deploy pipeline manages.

The wp_snippets table carries ~190 snippets accumulated over years of
experiments. All non-TJ360 ones were deactivated in the July 2026 quarantine
(inactive snippets never execute), and the owner has asked for them to be
deleted outright.

Safety model:
  - A full JSON dump of every snippet (code included) is written to
    snippets-backup.json BEFORE anything is deleted. The workflow uploads it
    as a private Actions artifact — NOT committed to this public repo, since
    old snippets may embed API keys.
  - Only snippets that are BOTH inactive AND not in KEEP_NAMES are deleted.
    Anything active is skipped no matter what it is called.
  - Deletes are paced (0.5s) and the front page is health-checked at the end.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD (same as the deploy script).
"""

import json
import logging
import os
import sys
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

http = requests.Session()
http.mount("https://", HTTPAdapter(max_retries=Retry(
    total=6, connect=6, read=4, backoff_factor=3,
    status_forcelist=[429, 502, 503, 504],
    allowed_methods=None)))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("cleanup_snippets")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

try:
    _probe = http.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
CS_API = f"{WP_URL}/wp-json/code-snippets/v1/snippets"
UA = {"User-Agent": "Mozilla/5.0 (TJ360 snippet cleanup)"}

# The live fixes managed by deploy_code_snippets.py — never deleted.
KEEP_NAMES = {
    "TJ360 Ad Revenue Fix",
    "TJ360 URL & SEO Hygiene",
    "TJ360 Jobs Page SEO Head Fix",
    "TJ360 Company Box Fix",
    "TJ360 Menu Unblock",
    "TJ360 Snippet Table Cleanup",
}

BACKUP_PATH = "snippets-backup.json"


def main() -> int:
    # Cache-bust the listing: LiteSpeed served a stale copy of this GET on
    # 2026-07-12 (both cleanup passes saw an identical pre-deploy snapshot
    # with "0 active"), which made pass 2 re-attempt already-deleted rows.
    r = http.get(CS_API, auth=AUTH, timeout=90,
                 params={"nocache": str(int(time.time()))},
                 headers={"Cache-Control": "no-cache", **UA})
    if r.status_code != 200:
        log.error("Cannot list snippets (HTTP %s): %s", r.status_code, r.text[:300])
        return 1
    snippets = r.json()
    log.info("Live snippets: %d total, %d active", len(snippets),
             sum(1 for s in snippets if s.get("active")))

    with open(BACKUP_PATH, "w") as f:
        json.dump(snippets, f, indent=1)
    log.info("Backup of all %d snippets (code included) written to %s",
             len(snippets), BACKUP_PATH)

    keep, doomed = [], []
    for s in snippets:
        name = (s.get("name") or "").strip()
        if s.get("active") or name in KEEP_NAMES:
            keep.append((s.get("id"), name, s.get("active")))
        else:
            doomed.append((s.get("id"), name))

    log.info("Keeping %d snippets: %s", len(keep), keep)
    log.info("Deleting %d inactive legacy snippets...", len(doomed))

    def try_delete(sid, name):
        resp = http.delete(f"{CS_API}/{sid}", auth=AUTH, timeout=90)
        if resp.status_code in (200, 204):
            log.info("  deleted #%s %r", sid, name[:50])
            return True
        if resp.status_code in (404, 410):
            log.info("  #%s %r already gone", sid, name[:50])
            return True
        log.warning("  could not delete #%s %r (HTTP %s)", sid, name[:50],
                    resp.status_code)
        return False

    failed = []
    for sid, name in doomed:
        if not try_delete(sid, name):
            failed.append((sid, name))
        time.sleep(0.5)

    if failed:
        log.info("Retrying %d failures after a pause...", len(failed))
        time.sleep(15)
        failed = [(sid, name) for sid, name in failed if not try_delete(sid, name)]

    try:
        fp = http.get(f"{WP_URL}/", headers=UA, timeout=90,
                      params={"snipcheck": str(int(time.time()))})
        code = fp.status_code
    except Exception:
        code = 0
    log.info("Front page after cleanup: HTTP %s", code)

    if failed:
        log.error("%d snippets could not be deleted: %s", len(failed), failed)
        return 1
    if code >= 500 or code == 0:
        log.error("Front page unhealthy after cleanup!")
        return 1
    log.info("SUCCESS: %d legacy snippets deleted, %d kept.", len(doomed), len(keep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
