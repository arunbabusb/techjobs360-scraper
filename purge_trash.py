#!/usr/bin/env python3
"""Permanently delete trashed and expired job listings.

Why this exists
---------------
cleanup_junk_jobs.py trashes rather than force-deletes, so this morning's
19,386 removals are still rows in wp_posts, each still carrying its wp_postmeta
(_company_name, _job_location, _tj_* and the rest). Trash keeps a post out of
the index but not out of the database: every listing query still walks those
rows, and every backup still copies them.

WordPress empties trash by itself after EMPTY_TRASH_DAYS (30 by default). This
does the same thing now, on request.

This is irreversible
--------------------
Trash is the undo button for the purge. Once a post is force-deleted the post
and its meta are gone — no REST call brings them back, only a database backup
will. That is the whole point of the operation and also its entire risk, so:

  * dry-run is the default and reports exactly what would go,
  * --execute is required to delete anything,
  * --statuses defaults to `trash` only; expired listings are live content
    that a visitor can still reach, so removing them is opt-in,
  * a time budget stops cleanly and reports what remains, because ~19,000
    deletes do not fit in one hosted-runner job.

Usage:
    python purge_trash.py                                  # dry run, trash only
    python purge_trash.py --execute
    python purge_trash.py --statuses trash,expired --execute
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("purge-trash")

WP_URL = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

POST_TYPE = os.environ.get("TJ360_POST_TYPE", "job-listings")

# Reads work on /wp-json; writes go through ?rest_route= to get past the host
# WAF rule that 403s writes to /wp-json/wp/v2/* — same reason
# cleanup_junk_jobs.py and publish_market_report.py use this form.
READ_BASE = f"{WP_URL}/wp-json/wp/v2/{POST_TYPE}"
WRITE_BASE = f"{WP_URL}/?rest_route=/wp/v2/{POST_TYPE}"

SLEEP_BETWEEN_DELETES = float(os.environ.get("TJ360_DELETE_SLEEP", "0.35"))
PAGE_SIZE = 100


class ScanIncomplete(RuntimeError):
    """Raised when a listing page could not be read after retries."""


def session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": "techjobs360-purge-trash/1.0"})
    return s


def fetch_batch(s: requests.Session, status: str):
    """Always read page 1: deleted posts leave the set, so the queue refills.

    Paginating while deleting skips records — offsets shift under you. Reading
    page 1 each time is the same trick cleanup_junk_jobs.py relies on for
    re-runs, applied within a single run.
    """
    last_err = None
    for attempt in range(5):
        try:
            r = s.get(READ_BASE, params={"status": status, "per_page": PAGE_SIZE,
                                         "page": 1, "_fields": "id,title,status"},
                      timeout=60)
            if r.status_code == 200:
                return r.json(), int(r.headers.get("X-WP-Total", 0))
            if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
                return [], 0
            last_err = f"HTTP {r.status_code} — {r.text[:160]}"
        except requests.RequestException as exc:
            last_err = str(exc)
        wait = 4 * (2 ** attempt)
        logger.warning("Read of status=%s failed (%s); retrying in %ss", status, last_err, wait)
        time.sleep(wait)
    raise ScanIncomplete(f"could not read status={status}: {last_err}")


def force_delete(s: requests.Session, post_id: int) -> bool:
    try:
        r = s.delete(f"{WRITE_BASE}/{post_id}", params={"force": "true"}, timeout=60)
    except requests.RequestException as exc:
        logger.warning("DELETE id=%s raised %s", post_id, exc)
        return False
    if r.status_code in (200, 410):
        return True
    logger.warning("DELETE id=%s -> HTTP %s %s", post_id, r.status_code, r.text[:140])
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true",
                    help="actually force-delete (default: dry run)")
    ap.add_argument("--statuses", default="trash",
                    help="comma-separated statuses to purge (default: trash). "
                         "'expired' listings are still reachable by visitors, so "
                         "include them only deliberately.")
    ap.add_argument("--time-budget-min", type=float, default=300.0)
    ap.add_argument("--max-deletes", type=int, default=0, help="0 = no cap")
    args = ap.parse_args()

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2
    if args.time_budget_min < 0:
        logger.error("--time-budget-min must not be negative")
        return 2

    statuses = [x.strip() for x in args.statuses.split(",") if x.strip()]
    deadline = time.monotonic() + args.time_budget_min * 60
    s = session()

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("mode=%s statuses=%s budget=%smin", mode, ",".join(statuses), args.time_budget_min)

    removed = failed = seen = 0
    remaining_total = 0

    for status in statuses:
        try:
            batch, total = fetch_batch(s, status)
        except ScanIncomplete as exc:
            logger.error("%s — aborting before deleting anything for this status", exc)
            return 3

        logger.info("status=%s: %s post(s) present", status, f"{total:,}")
        if not args.execute:
            for p in batch[:5]:
                logger.info("  [DRY-RUN] would delete id=%s — %s", p["id"],
                            (p.get("title") or {}).get("rendered", "")[:70])
            if total > 5:
                logger.info("  [DRY-RUN] … and %s more", f"{total - 5:,}")
            remaining_total += total
            continue

        while batch:
            for p in batch:
                if time.monotonic() >= deadline:
                    logger.warning("Time budget reached — stopping cleanly.")
                    remaining_total += max(total - seen, 0)
                    logger.info("DONE — mode=%s removed=%d failed=%d remaining=%d",
                                mode, removed, failed, remaining_total)
                    return 0
                if args.max_deletes and removed >= args.max_deletes:
                    logger.info("Hit --max-deletes cap of %d", args.max_deletes)
                    remaining_total += max(total - seen, 0)
                    logger.info("DONE — mode=%s removed=%d failed=%d remaining=%d",
                                mode, removed, failed, remaining_total)
                    return 0

                seen += 1
                if force_delete(s, p["id"]):
                    removed += 1
                    if removed % 100 == 0:
                        logger.info("[%s/%s] deleted so far (status=%s)",
                                    f"{removed:,}", f"{total:,}", status)
                else:
                    failed += 1
                time.sleep(SLEEP_BETWEEN_DELETES)

            try:
                batch, _ = fetch_batch(s, status)
            except ScanIncomplete as exc:
                logger.error("%s — stopping; %d already deleted", exc, removed)
                return 3

    logger.info("DONE — mode=%s removed=%d failed=%d remaining=%d",
                mode, removed, failed, remaining_total)
    if not args.execute:
        logger.info("Nothing was deleted. Re-run with --execute to purge.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
