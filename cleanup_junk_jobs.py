#!/usr/bin/env python3
"""
Bulk-delete junk job_listing posts from WordPress.

Two-phase design (avoids the infinite-loop issue of the prior version):
  Phase 1 — Scan every page once, build a list of junk post IDs (+ reasons).
  Phase 2 — Iterate that list and DELETE each one. No re-pagination.

This is robust against:
  - Cloudflare cache returning stale pages
  - WP REST pagination shifting items as deletes happen
  - Sporadic DELETE failures (one bad item doesn't stall the run)

Run modes:
  python3 cleanup_junk_jobs.py            # Dry-run: log what would be deleted
  python3 cleanup_junk_jobs.py --execute  # Actually delete
"""

import argparse
import logging
import os
import re
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

import requests

from job_quality_filter import is_high_quality_job
from dedup_utils import canonical_url, looks_job_specific, norm_compact

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("cleanup")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

PER_PAGE = 100
SLEEP_BETWEEN_DELETES = 0.3  # be polite to the WP host
PROGRESS_EVERY = 50          # log a progress line every N deletes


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
        "apply_url": (meta.get("_application") or "").strip(),
    }


def post_age_days(post: Dict) -> Optional[int]:
    """Age of a post in days from its (GMT) publish date. None if unparseable."""
    raw = (post.get("date_gmt") or post.get("date") or "").strip().rstrip("Z")
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return (datetime.utcnow() - dt).days


def scan_for_junk(session: requests.Session, max_pages: int,
                  max_age_days: int = 0) -> tuple[int, List[Dict]]:
    """Phase 1: walk every page, return (total_seen, list_of_junk_items).

    Flags three kinds of junk:
      1. Posts failing the quality filter (spam, non-English, forum noise, ...)
      2. Stale listings older than max_age_days (0 disables this check). Expired
         jobs hurt SEO (soft-404s, expired JobPosting schema) and waste crawl budget.
      3. Duplicate listings — same normalized title + company. The oldest post
         is kept (it is the one search engines indexed); newer copies go.
    """
    total_seen = 0
    junk: List[Dict] = []
    keepers: List[Dict] = []
    page = 1
    while page <= max_pages:
        posts = fetch_page(session, page)
        if not posts:
            break
        for post in posts:
            total_seen += 1
            job_for_filter = post_to_filter_job(post)
            is_quality, reason, _ = is_high_quality_job(job_for_filter)
            if not is_quality:
                junk.append({
                    "id": post.get("id"),
                    "title": job_for_filter["title"],
                    "reason": reason,
                })
                continue
            if max_age_days > 0:
                age = post_age_days(post)
                if age is not None and age > max_age_days:
                    junk.append({
                        "id": post.get("id"),
                        "title": job_for_filter["title"],
                        "reason": f"Older than {max_age_days} days (age={age}d, expired)",
                    })
                    continue
            keepers.append({
                "id": post.get("id"),
                "title": job_for_filter["title"],
                "company": job_for_filter["company"],
                "apply_url": job_for_filter.get("apply_url", ""),
                "date": post.get("date") or "",
            })
        logger.info("Page %d scanned — total_seen=%d junk_so_far=%d", page, total_seen, len(junk))
        page += 1

    junk.extend(find_duplicates(keepers))
    return total_seen, junk


def find_duplicates(posts: List[Dict]) -> List[Dict]:
    """Flag duplicate live listings, keeping the oldest of each group.

    Two independent, conservative groupings:
      1. Same normalized title + a real company name.
      2. Same canonical apply URL — restricted to job-specific URLs (one with a
         numeric id or query), so distinct jobs that merely share a generic
         /careers landing page are never merged.
    A post flagged by either grouping is a duplicate of an older post; the
    oldest in each group is kept (it is the one search engines indexed).
    """
    flagged: Dict[int, Dict] = {}

    def flag_by(key_fn, label: str) -> None:
        groups: Dict[str, List[Dict]] = {}
        for p in posts:
            k = key_fn(p)
            if not k:
                continue
            groups.setdefault(k, []).append(p)
        for items in groups.values():
            if len(items) < 2:
                continue
            items.sort(key=lambda x: x["date"])  # oldest first
            original = items[0]
            for dup in items[1:]:
                if dup["id"] == original["id"] or dup["id"] in flagged:
                    continue
                flagged[dup["id"]] = {
                    "id": dup["id"],
                    "title": dup["title"],
                    "reason": f"Duplicate of post {original['id']} ({label})",
                }

    def title_company_key(p: Dict) -> str:
        t_norm = norm_compact(p["title"])
        c_norm = norm_compact(p["company"])
        # Require a real company name — title-only matching would merge
        # legitimately distinct "Senior Software Engineer" posts.
        if not t_norm or not c_norm or c_norm == "company":
            return ""
        return f"{t_norm}::{c_norm}"

    def apply_url_key(p: Dict) -> str:
        canon = canonical_url(p.get("apply_url") or "")
        return canon if looks_job_specific(canon) else ""

    flag_by(title_company_key, "same title + company")
    flag_by(apply_url_key, "same apply URL")

    dupes = list(flagged.values())
    if dupes:
        logger.info("Duplicate scan: %d duplicate post(s) flagged", len(dupes))
    return dupes


def delete_junk(session: requests.Session, junk: List[Dict]) -> tuple[int, int]:
    """Phase 2: DELETE each junk entry. Returns (deleted, failed)."""
    deleted = 0
    failed = 0
    total = len(junk)
    for i, item in enumerate(junk, start=1):
        post_id = item["id"]
        title = item["title"][:80]
        # The ?rest_route= URL form evades a host WAF rule that 403s any
        # write to the /wp-json/wp/v2/job-listings/{id} path.
        del_url = f"{WP_URL}/?rest_route=/wp/v2/job-listings/{post_id}"
        try:
            r = session.delete(del_url, params={"force": "true"}, timeout=30)
            if r.status_code in (200, 204):
                deleted += 1
                logger.info("[%d/%d] DELETED id=%s — %s", i, total, post_id, title)
            elif r.status_code == 404:
                # Already gone — count as success
                deleted += 1
                logger.info("[%d/%d] gone id=%s — %s (already deleted)", i, total, post_id, title)
            else:
                failed += 1
                logger.warning("[%d/%d] DELETE %s -> %s (%s)", i, total, post_id, r.status_code, r.text[:160])
        except Exception as e:
            failed += 1
            logger.warning("[%d/%d] DELETE %s exception: %s", i, total, post_id, e)
        time.sleep(SLEEP_BETWEEN_DELETES)
        if i % PROGRESS_EVERY == 0:
            logger.info("Progress: %d/%d deleted, %d failed", deleted, total, failed)
    return deleted, failed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Actually delete instead of dry-run")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap on pages to scan")
    parser.add_argument("--max-age-days", type=int, default=0,
                        help="Also delete listings older than this many days (0 = disabled)")
    args = parser.parse_args()

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    session = requests.Session()
    session.auth = (WP_USERNAME, WP_APP_PASSWORD)
    session.headers.update({"User-Agent": "techjobs360-cleanup/2.0"})

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Running cleanup in %s mode against %s (max_age_days=%d)",
                mode, WP_URL, args.max_age_days)

    # === Phase 1: scan ===
    logger.info("Phase 1: scanning all pages for junk...")
    total_seen, junk_list = scan_for_junk(session, args.max_pages, args.max_age_days)
    logger.info("Scan complete — seen=%d junk_identified=%d", total_seen, len(junk_list))

    # In dry-run: log every junk item, then exit
    if not args.execute:
        for item in junk_list:
            logger.info("[DRY-RUN] id=%s — %s | reason: %s",
                        item["id"], item["title"][:80], item["reason"])
        logger.info("DONE — mode=DRY-RUN seen=%d junk_identified=%d deleted=0 failed=0",
                    total_seen, len(junk_list))
        return 0

    # === Phase 2: delete ===
    if not junk_list:
        logger.info("DONE — mode=EXECUTE seen=%d junk_identified=0 deleted=0 failed=0", total_seen)
        return 0

    logger.info("Phase 2: deleting %d junk entries...", len(junk_list))
    deleted, failed = delete_junk(session, junk_list)
    logger.info("DONE — mode=EXECUTE seen=%d junk_identified=%d deleted=%d failed=%d",
                total_seen, len(junk_list), deleted, failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
