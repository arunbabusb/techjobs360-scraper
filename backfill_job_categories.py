#!/usr/bin/env python3
"""
Backfill WP Job Manager "job-categories" on existing job_listing posts.

Why this exists
---------------
For a long time the scraper only filed jobs under a ROLE category (Backend,
Data, DevOps, …). It *detected* seniority (junior / fresher / off-campus) but
never turned that into a category — so the "Fresher Jobs" and "Off-Campus"
sections the homepage advertises were effectively empty. job_scraper.py now
assigns those experience-level categories to every new job; this script applies
the same classification to the existing backlog so those sections fill up
immediately instead of trickling in one continent per scraper run.

It MERGES: categories already on a post are kept, we only ADD missing terms.
Nothing is ever removed, so re-running is safe and idempotent.

Run modes:
  python3 backfill_job_categories.py                  # Dry-run: log what would change
  python3 backfill_job_categories.py --execute        # Actually assign categories
  python3 backfill_job_categories.py --only-seniority --execute   # add Fresher/Off-Campus only
  python3 backfill_job_categories.py --max-pages 50 --execute
"""

import argparse
import logging
import sys
import time
from typing import Dict, List, Optional, Tuple

from bs4 import BeautifulSoup

# Reuse the live scraper's classification + term-creation so backfilled jobs are
# categorised identically to freshly scraped ones (single source of truth).
import job_scraper as js

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("backfill-categories")

PER_PAGE = 100
SLEEP_BETWEEN_WRITES = 0.3   # be polite to the WP host
PROGRESS_EVERY = 50


# Transient HTTP statuses the WP host (Cloudflare/WAF/origin) returns under
# load. These are retried with backoff instead of crashing the run — a single
# 503 on one page of a multi-hour, multi-thousand-listing backfill must not
# abort the whole job and lose all progress.
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
_MAX_ATTEMPTS = 6

def _request_with_retry(session, method: str, url: str, **kwargs):
    """HTTP with exponential backoff on transient connection errors AND on
    transient 5xx/429 responses, so one hiccup from the WP host doesn't abort
    the backfill. Returns the final response (caller still handles non-200)."""
    kwargs.setdefault("timeout", 45)
    delay = 2.0
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            resp = session.request(method, url, **kwargs)
        except js.requests.exceptions.RequestException as e:
            logger.warning("HTTP %s failed (%d/%d): %s", method, attempt, _MAX_ATTEMPTS, e)
            if attempt == _MAX_ATTEMPTS:
                raise
        else:
            if resp.status_code not in _RETRY_STATUSES or attempt == _MAX_ATTEMPTS:
                return resp
            logger.warning("HTTP %s -> %s (%d/%d); retrying in %.0fs",
                           method, resp.status_code, attempt, _MAX_ATTEMPTS, delay)
        time.sleep(delay)
        delay = min(delay * 2, 30.0)
    raise RuntimeError("unreachable")


def _fetch_page(session, page: int) -> List[Dict]:
    """One page of listings (edit context → raw title/content + job-categories)."""
    url = f"{js.WP_URL}/wp-json/wp/v2/job-listings"
    params = {
        "per_page": PER_PAGE, "page": page, "context": "edit",
        "status": "publish,draft,pending",
        "_fields": "id,title,content,job-categories",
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


def _desired_terms(title: str, text: str, only_seniority: bool) -> List[Tuple[str, Optional[str]]]:
    """(name, slug) job-category terms a post should carry, per current rules.

    slug is None for role terms (derived from the label) and explicit for the
    experience-level terms so they share the homepage's deep-link slugs.
    """
    cls = js.classify_job(title, text)
    terms: List[Tuple[str, Optional[str]]] = []
    if not only_seniority:
        role_key = cls.get("role") or "other"
        role_label = js.ROLE_CATEGORY_LABELS.get(role_key) or js.DEFAULT_JOB_CATEGORY_NAME
        # Pass the canonical slug so the term matches the live site's existing
        # category (e.g. GenAI -> "genai", not a new "genai-llm").
        terms.append((role_label, js.ROLE_CATEGORY_SLUGS.get(role_key)))
    for name, slug in js.seniority_category_terms(title, text, cls.get("seniority") or ""):
        terms.append((name, slug))
    return terms


def _resolve_ids(terms: List[Tuple[str, Optional[str]]]) -> List[int]:
    """Map (name, slug) terms to WP term IDs, creating any that don't exist."""
    ids: List[int] = []
    for name, slug in terms:
        tid = js._get_or_create_job_category_id(name, slug)
        if tid and tid not in ids:
            ids.append(tid)
    return ids


def _write_categories(session, post_id: int, category_ids: List[int]) -> bool:
    """Assign the merged category id list to a post. Returns True on success.

    Uses the ?rest_route= URL form: the host WAF 403s writes to the plain
    /wp-json/wp/v2/job-listings/{id} path (same trick as the expiry backfill).
    """
    url = f"{js.WP_URL}/?rest_route=/wp/v2/job-listings/{post_id}"
    try:
        r = _request_with_retry(session, "POST", url, json={"job-categories": category_ids})
    except Exception as e:
        logger.warning("id=%s write exception: %s", post_id, e)
        return False
    if r.status_code not in (200, 201):
        logger.warning("id=%s POST -> %s (%s)", post_id, r.status_code, r.text[:160])
        return False
    saved = set(r.json().get("job-categories") or [])
    if not set(category_ids).issubset(saved):
        logger.warning("id=%s write accepted but terms not persisted; got=%s", post_id, sorted(saved))
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--execute", action="store_true", help="Actually write instead of dry-run")
    parser.add_argument("--only-seniority", action="store_true",
                        help="Only add Fresher/Off-Campus terms; don't touch role categories")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap on pages to scan")
    args = parser.parse_args()

    if not (js.WP_URL and js.WP_USERNAME and js.WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env (WP_URL / WP_USERNAME / WP_APP_PASSWORD)")
        return 2

    session = js.wp_session()
    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Backfill job-categories in %s mode (only_seniority=%s) against %s",
                mode, args.only_seniority, js.WP_URL)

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
            existing = [t for t in (post.get("job-categories") or []) if isinstance(t, int)]

            terms = _desired_terms(title, _visible_text(content), args.only_seniority)
            if not terms:
                skipped += 1
                continue

            wanted_ids = _resolve_ids(terms)
            if js._JOB_CATEGORY_ENDPOINT_MISSING:
                logger.error("job-categories REST endpoint is missing — is the WPJM "
                             "Job Categories addon active? Aborting.")
                return 3

            merged = existing + [i for i in wanted_ids if i not in existing]
            if set(merged) == set(existing):
                skipped += 1
                continue

            term_names = ", ".join(n for n, _ in terms)
            if not args.execute:
                logger.info("[DRY-RUN] id=%s would add %s -> %s | %s",
                            post_id, term_names, merged, title[:70])
                updated += 1
                continue

            if _write_categories(session, post_id, merged):
                updated += 1
                logger.info("[%d] id=%s +[%s] | %s", updated, post_id, term_names, title[:70])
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
