#!/usr/bin/env python3
"""
Backfill normalized location meta on existing job_listing posts.

Why this exists
---------------
job_scraper.py now stores queryable location meta on every new job so the site
can filter by place instead of running a keyword search:

  _tj_workplace_type   remote | hybrid | onsite
  _tj_job_country      ISO-3166 alpha-2 (IN, US, GB, …) or ""
  _tj_job_city         canonical city name (Bengaluru, Mumbai, …) or ""
  _tj_remote_scope     country code or "global" for remote roles, else ""
  _remote_position     "1" for remote, "0" otherwise (WP Job Manager's flag)

The TechJobs360 Job Filters plugin reads these. This script applies the same
normalization to the existing backlog (derived from each post's _job_location),
so "Jobs in India" / "Remote" / city chips pile up the whole archive, not just
jobs scraped after the change.

It MERGES per key: a value is only written when it differs from what's stored,
so re-running is safe and idempotent. Nothing else on the post is touched.

Run modes:
  python3 backfill_location_meta.py                 # Dry-run: log what would change
  python3 backfill_location_meta.py --execute       # Actually write the meta
  python3 backfill_location_meta.py --max-pages 50 --execute
"""

import argparse
import logging
import sys
import time
from typing import Dict, List

from bs4 import BeautifulSoup

# Reuse the live scraper's normalizers so backfilled jobs are classified
# identically to freshly scraped ones (single source of truth).
import job_scraper as js

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("backfill-location")

PER_PAGE = 100
SLEEP_BETWEEN_WRITES = 0.3   # be polite to the WP host
PROGRESS_EVERY = 50

# Meta keys this script manages.
MANAGED_KEYS = ("_tj_workplace_type", "_tj_job_country", "_tj_job_city",
                "_tj_remote_scope", "_remote_position")


def _request_with_retry(session, method: str, url: str, **kwargs):
    """HTTP with exponential backoff on transient connection errors."""
    kwargs.setdefault("timeout", 45)
    delay = 1.0
    for attempt in range(1, 5):
        try:
            return session.request(method, url, **kwargs)
        except js.requests.exceptions.RequestException as e:
            logger.warning("HTTP %s failed (%d/4): %s", method, attempt, e)
            if attempt == 4:
                raise
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


def _fetch_page(session, page: int) -> List[Dict]:
    """One page of listings (edit context → raw title/content + meta)."""
    url = f"{js.WP_URL}/wp-json/wp/v2/job-listings"
    params = {
        "per_page": PER_PAGE, "page": page, "context": "edit",
        "status": "publish,draft,pending",
        "_fields": "id,title,content,meta",
    }
    r = _request_with_retry(session, "GET", url, params=params)
    if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
        return []  # ran past the last page — legitimate end of pagination
    if r.status_code != 200:
        raise RuntimeError(f"WP API {r.status_code} on page {page}: {r.text[:200]}")
    return r.json()


def _visible_text(content_html: str) -> str:
    """Strip the inline <style>/<script> blocks the scraper injects, return text."""
    if not content_html:
        return ""
    try:
        soup = BeautifulSoup(content_html, "html.parser")
        for tag in soup(["style", "script"]):
            tag.decompose()
        return soup.get_text(" ", strip=True)
    except Exception:
        return content_html


def _desired_meta(title: str, text: str, location: str) -> Dict[str, str]:
    """Normalized location meta for a post, mirroring job_scraper.post_to_wp."""
    cls = js.classify_job(title, text)
    work_type = cls.get("work_type") or "onsite"

    # A location string that says "remote" is a stronger remote signal than the
    # title/description alone, so honour it (matches the plugin's inference).
    loc_l = (location or "").lower()
    if work_type != "remote" and (
        "remote" in loc_l or "anywhere" in loc_l or "work from home" in loc_l
        or "work-from-home" in loc_l or "wfh" in loc_l
    ):
        work_type = "remote"

    is_remote = work_type == "remote"
    country = js.normalize_country(location)
    city = js.normalize_city(location)
    return {
        "_tj_workplace_type": work_type,
        "_tj_job_country": country,
        "_tj_job_city": city,
        "_tj_remote_scope": (country or "global") if is_remote else "",
        "_remote_position": "1" if is_remote else "0",
    }


def _changes(existing: Dict, desired: Dict[str, str]) -> Dict[str, str]:
    """Subset of desired meta whose value differs from what's stored."""
    out = {}
    for k, v in desired.items():
        cur = existing.get(k)
        if isinstance(cur, list):  # WP can return single meta as a 1-element list
            cur = cur[0] if cur else ""
        if (cur or "") != (v or ""):
            out[k] = v
    return out


def _write_meta(session, post_id: int, meta: Dict[str, str]) -> bool:
    """Write the meta dict to a post. Returns True on verified success.

    Uses the ?rest_route= URL form: the host WAF 403s writes to the plain
    /wp-json/wp/v2/job-listings/{id} path (same trick as the other backfills).
    """
    url = f"{js.WP_URL}/?rest_route=/wp/v2/job-listings/{post_id}"
    try:
        r = _request_with_retry(session, "POST", url, json={"meta": meta})
    except Exception as e:
        logger.warning("id=%s write exception: %s", post_id, e)
        return False
    if r.status_code not in (200, 201):
        logger.warning("id=%s POST -> %s (%s)", post_id, r.status_code, r.text[:160])
        return False
    saved = (r.json().get("meta") or {})
    for k, v in meta.items():
        cur = saved.get(k)
        if isinstance(cur, list):
            cur = cur[0] if cur else ""
        if (cur or "") != (v or ""):
            logger.warning("id=%s write accepted but %s not persisted (got %r). Is the "
                           "TechJobs360 Job Filters plugin active to register the meta?",
                           post_id, k, cur)
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--execute", action="store_true", help="Actually write instead of dry-run")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap on pages to scan")
    args = parser.parse_args()

    if not (js.WP_URL and js.WP_USERNAME and js.WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env (WP_URL / WP_USERNAME / WP_APP_PASSWORD)")
        return 2

    session = js.wp_session()
    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Backfill location meta in %s mode against %s", mode, js.WP_URL)

    seen = updated = failed = skipped = 0
    page = 1
    while page <= args.max_pages:
        posts = _fetch_page(session, page)
        if not posts:
            break
        for post in posts:
            seen += 1
            post_id = post.get("id")
            title = ((post.get("title") or {}).get("raw")
                     or (post.get("title") or {}).get("rendered") or "")
            content = ((post.get("content") or {}).get("raw")
                       or (post.get("content") or {}).get("rendered") or "")
            meta = post.get("meta") or {}
            location = meta.get("_job_location") or ""
            if isinstance(location, list):
                location = location[0] if location else ""

            desired = _desired_meta(title, _visible_text(content), location)
            changes = _changes(meta, desired)
            if not changes:
                skipped += 1
                continue

            summary = ", ".join(f"{k}={v!r}" for k, v in changes.items())
            if not args.execute:
                logger.info("[DRY-RUN] id=%s loc=%r -> %s | %s",
                            post_id, location[:40], summary, title[:60])
                updated += 1
                continue

            if _write_meta(session, post_id, changes):
                updated += 1
                logger.info("[%d] id=%s %s | %s", updated, post_id, summary, title[:60])
            else:
                failed += 1
            time.sleep(SLEEP_BETWEEN_WRITES)
            if updated and updated % PROGRESS_EVERY == 0:
                logger.info("Progress: seen=%d updated=%d failed=%d", seen, updated, failed)

        logger.info("Page %d done — seen=%d updated=%d skipped=%d failed=%d",
                    page, seen, updated, skipped, failed)
        page += 1

    logger.info("DONE — mode=%s seen=%d updated=%d skipped=%d failed=%d",
                mode, seen, updated, skipped, failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
