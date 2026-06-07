#!/usr/bin/env python3
"""
Bulk-delete junk job_listing posts from WordPress.

Reads every job listing via WP REST API, runs each one through the same quality
filter used by the scraper, and DELETEs anything that fails the filter.

Run modes:
  python3 cleanup_junk_jobs.py            # Dry-run: log what would be deleted
  python3 cleanup_junk_jobs.py --execute  # Actually delete

Required env vars (read from GitHub Secrets via the workflow):
  WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""

import argparse
import logging
import os
import sys
import time
from typing import Dict, List

import requests

from job_quality_filter import is_high_quality_job

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("cleanup")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

PER_PAGE = 100
SLEEP_BETWEEN_DELETES = 0.3  # be polite to the WP host


def fetch_page(session: requests.Session, page: int) -> List[Dict]:
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {"per_page": PER_PAGE, "page": page, "status": "publish,draft,pending"}
    r = session.get(url, params=params, timeout=30)
    if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
        return []
    if r.status_code != 200:
        logger.error("WP API %s on page %d — body: %s", r.status_code, page, r.text[:200])
        return []
    return r.json()


def post_to_filter_job(post: Dict) -> Dict:
    title = (post.get("title") or {}).get("rendered") or ""
    content = (post.get("content") or {}).get("rendered") or ""
    meta = post.get("meta") or {}
    return {
        "title": title.strip(),
        "company": (meta.get("_company_name") or "Company").strip() or "Company",
        "description": content.strip() or "(empty description)",
        "url": post.get("link") or "https://example.com/x",
        "location": (meta.get("_job_location") or "").strip(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Actually delete instead of dry-run")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap on pages")
    args = parser.parse_args()

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    session = requests.Session()
    session.auth = (WP_USERNAME, WP_APP_PASSWORD)
    session.headers.update({"User-Agent": "techjobs360-cleanup/1.0"})

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Running cleanup in %s mode against %s", mode, WP_URL)

    total_seen = 0
    total_junk = 0
    total_deleted = 0
    total_failed_delete = 0
    page = 1

    while page <= args.max_pages:
        posts = fetch_page(session, page)
        if not posts:
            break
        for post in posts:
            total_seen += 1
            job_for_filter = post_to_filter_job(post)
            is_quality, reason, _ = is_high_quality_job(job_for_filter)
            if is_quality:
                continue

            total_junk += 1
            post_id = post.get("id")
            title_preview = job_for_filter["title"][:80]
            logger.info("[%s] id=%s — %s | reason: %s", mode, post_id, title_preview, reason)

            if not args.execute:
                continue

            del_url = f"{WP_URL}/wp-json/wp/v2/job-listings/{post_id}"
            try:
                r = session.delete(del_url, params={"force": "true"}, timeout=30)
                if r.status_code in (200, 204):
                    total_deleted += 1
                else:
                    total_failed_delete += 1
                    logger.warning("DELETE %s -> %s (%s)", post_id, r.status_code, r.text[:160])
            except Exception as e:
                total_failed_delete += 1
                logger.warning("DELETE %s exception: %s", post_id, e)
            time.sleep(SLEEP_BETWEEN_DELETES)

        logger.info("Page %d done — seen=%d junk=%d deleted=%d", page, total_seen, total_junk, total_deleted)
        # When executing, deletions shrink the result set, so stay on page 1.
        # In dry-run, paginate forward to scan everything.
        if not args.execute:
            page += 1
        else:
            # Re-fetch page 1 since IDs we deleted are gone; remaining junk shifts up.
            # Bail out when a fetched page is fully clean (no junk on the page).
            pre_page_junk = total_junk
            posts_after = fetch_page(session, 1)
            if not posts_after:
                break
            page_junk_count = 0
            for p in posts_after:
                jf = post_to_filter_job(p)
                ok, _, _ = is_high_quality_job(jf)
                if not ok:
                    page_junk_count += 1
            if page_junk_count == 0:
                logger.info("Page 1 fully clean — stopping.")
                break

    logger.info("DONE — mode=%s seen=%d junk_identified=%d deleted=%d failed=%d",
                mode, total_seen, total_junk, total_deleted, total_failed_delete)
    return 0


if __name__ == "__main__":
    sys.exit(main())
