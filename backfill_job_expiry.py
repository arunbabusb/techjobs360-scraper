#!/usr/bin/env python3
"""
Backfill the _job_expires meta on existing WordPress job_listing posts.

Why this exists
---------------
For a long time the scraper wrote `_job_expires = ""` on every job. The
SEO-enhancer plugin only noindexes a job when `_job_expires` is set AND in the
past, so with an empty value *no job ever expired* — they piled up in the index
(≈8k indexed URLs vs ≈4k active). This script gives every existing job a real
expiry date (post_date + N days) so anything older than the window immediately
flips to noindex via the plugin you already run, and becomes eligible for the
cleanup workflow.

Run once after deploying the scraper change. New jobs already get a real
_job_expires, so this only needs to touch the historical backlog.

Run modes:
  python3 backfill_job_expiry.py                 # Dry-run: log what would change
  python3 backfill_job_expiry.py --execute       # Actually write _job_expires
  python3 backfill_job_expiry.py --expiry-days 45 --execute
  python3 backfill_job_expiry.py --overwrite --execute   # recompute even non-empty
"""

import argparse
import logging
import os
import random
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("backfill-expiry")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

PER_PAGE = 100
SLEEP_BETWEEN_WRITES = 0.3  # be polite to the WP host
PROGRESS_EVERY = 50
REQUESTS_TIMEOUT = 30
HTTP_ATTEMPTS = 4
# Must match the scraper's UA exactly: the host WAF allowlists this string and
# resets the connection (RemoteDisconnected, no HTTP response) for other UAs.
USER_AGENT = "TechJobs360Scraper-final (+https://techjobs360.com)"


class _SameDomainAuthAdapter(requests.adapters.HTTPAdapter):
    """Preserve Basic auth across redirects within the same base domain
    (e.g. example.com -> www.example.com); drop it on cross-domain redirects.
    Mirrors job_scraper.py so the backfill talks to WP the same proven way."""

    @staticmethod
    def _base_domain(url: str) -> str:
        host = urlparse(url).hostname or ""
        parts = host.split(".")
        return ".".join(parts[-2:]) if len(parts) >= 2 else host

    def rebuild_auth(self, prepared_request, response):
        if "Authorization" not in prepared_request.headers:
            return
        if self._base_domain(response.request.url) != self._base_domain(prepared_request.url):
            del prepared_request.headers["Authorization"]


def make_session() -> requests.Session:
    """WP session matching the scraper: allowlisted UA + auth preserved across
    same-domain (www/https) redirects, which is what gets past the host WAF."""
    s = requests.Session()
    if WP_USERNAME and WP_APP_PASSWORD:
        s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": USER_AGENT})
    adapter = _SameDomainAuthAdapter()
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def request_with_retry(session: requests.Session, method: str, url: str, **kwargs) -> requests.Response:
    """HTTP with exponential backoff on transient connection errors, mirroring
    the scraper's http_request. Re-raises the last error if all attempts fail."""
    kwargs.setdefault("timeout", REQUESTS_TIMEOUT)
    delay = 1.0
    for attempt in range(1, HTTP_ATTEMPTS + 1):
        try:
            return session.request(method, url, **kwargs)
        except requests.exceptions.RequestException as e:
            logger.warning("HTTP %s failed (%d/%d): %s", method, attempt, HTTP_ATTEMPTS, e)
            if attempt == HTTP_ATTEMPTS:
                raise
            time.sleep(delay + random.random())
            delay *= 2
    raise RuntimeError("unreachable")


def fetch_page(session: requests.Session, page: int) -> List[Dict]:
    """Fetch one page of job listings.

    Returns [] only at the genuine end of pagination (WP replies 400
    rest_post_invalid_page_number past the last page). Any other non-200 is
    raised so the caller fails fast instead of silently truncating the backfill
    and reporting success.
    """
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {"per_page": PER_PAGE, "page": page, "status": "publish,draft,pending"}
    r = request_with_retry(session, "GET", url, params=params)
    if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
        return []  # ran past the last page — legitimate end of pagination
    if r.status_code != 200:
        raise RuntimeError(f"WP API {r.status_code} on page {page}: {r.text[:200]}")
    return r.json()


def parse_post_date(post: Dict) -> Optional[datetime]:
    """Prefer GMT date; fall back to local date. WP returns ISO 8601 w/o tz."""
    raw = (post.get("date_gmt") or post.get("date") or "").strip().rstrip("Z")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def scan(session: requests.Session, max_pages: int, expiry_days: int,
         overwrite: bool) -> List[Dict]:
    """Walk every page; return list of {id,title,new_expires} needing a write."""
    todo: List[Dict] = []
    total = 0
    skipped_has_value = 0
    skipped_no_date = 0
    page = 1
    while page <= max_pages:
        posts = fetch_page(session, page)
        if not posts:
            break
        for post in posts:
            total += 1
            meta = post.get("meta") or {}
            current = (meta.get("_job_expires") or "").strip()
            if current and not overwrite:
                skipped_has_value += 1
                continue
            posted = parse_post_date(post)
            if posted is None:
                skipped_no_date += 1
                continue
            new_expires = (posted + timedelta(days=expiry_days)).strftime("%Y-%m-%d")
            title = ((post.get("title") or {}).get("rendered") or "").strip()
            todo.append({
                "id": post.get("id"),
                "title": title,
                "old": current,
                "new_expires": new_expires,
            })
        logger.info("Page %d scanned — total_seen=%d to_update=%d", page, total, len(todo))
        page += 1

    logger.info(
        "Scan complete — seen=%d need_update=%d skipped(has_value)=%d skipped(no_date)=%d",
        total, len(todo), skipped_has_value, skipped_no_date,
    )
    return todo


def write_expiry(session: requests.Session, items: List[Dict]) -> tuple[int, int]:
    """Set _job_expires on each post. Returns (updated, failed)."""
    updated = 0
    failed = 0
    total = len(items)
    for i, item in enumerate(items, start=1):
        post_id = item["id"]
        # The ?rest_route= URL form evades a host WAF rule that 403s writes to
        # the /wp-json/wp/v2/job-listings/{id} path (same trick as cleanup).
        url = f"{WP_URL}/?rest_route=/wp/v2/job-listings/{post_id}"
        try:
            r = request_with_retry(session, "POST", url, json={"meta": {"_job_expires": item["new_expires"]}})
            if r.status_code in (200, 201):
                # Confirm the value actually stuck (meta must be REST-writable).
                saved = ((r.json().get("meta") or {}).get("_job_expires") or "").strip()
                if saved == item["new_expires"]:
                    updated += 1
                    logger.info("[%d/%d] set id=%s expires=%s — %s",
                                i, total, post_id, item["new_expires"], item["title"][:70])
                else:
                    failed += 1
                    logger.warning("[%d/%d] id=%s write accepted but meta not persisted "
                                   "(is _job_expires registered for REST?) got=%r",
                                   i, total, post_id, saved)
            else:
                failed += 1
                logger.warning("[%d/%d] POST %s -> %s (%s)",
                               i, total, post_id, r.status_code, r.text[:160])
        except Exception as e:
            failed += 1
            logger.warning("[%d/%d] POST %s exception: %s", i, total, post_id, e)
        time.sleep(SLEEP_BETWEEN_WRITES)
        if i % PROGRESS_EVERY == 0:
            logger.info("Progress: %d/%d updated, %d failed", updated, total, failed)
    return updated, failed


def positive_int(value: str) -> int:
    """argparse type: accept only integers strictly greater than zero."""
    ivalue = int(value)
    if ivalue <= 0:
        raise argparse.ArgumentTypeError(f"must be a positive integer, got {value!r}")
    return ivalue


def main() -> int:
    """CLI entry point: scan job listings and optionally write _job_expires."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Actually write instead of dry-run")
    parser.add_argument("--expiry-days", type=positive_int, default=30,
                        help="Days after post date the job expires (must be > 0)")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap on pages to scan")
    parser.add_argument("--overwrite", action="store_true",
                        help="Recompute even jobs that already have a non-empty _job_expires")
    args = parser.parse_args()

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    session = make_session()

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Backfill _job_expires in %s mode (expiry_days=%d overwrite=%s) against %s",
                mode, args.expiry_days, args.overwrite, WP_URL)

    todo = scan(session, args.max_pages, args.expiry_days, args.overwrite)

    if not args.execute:
        for item in todo:
            logger.info("[DRY-RUN] id=%s old=%r -> %s | %s",
                        item["id"], item["old"], item["new_expires"], item["title"][:70])
        logger.info("DONE — mode=DRY-RUN need_update=%d updated=0 failed=0", len(todo))
        return 0

    if not todo:
        logger.info("DONE — mode=EXECUTE need_update=0 updated=0 failed=0")
        return 0

    updated, failed = write_expiry(session, todo)
    logger.info("DONE — mode=EXECUTE need_update=%d updated=%d failed=%d",
                len(todo), updated, failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
