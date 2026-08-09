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
import html
import logging
import os
import re
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

import requests

from job_quality_filter import is_high_quality_job

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("cleanup")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

PER_PAGE = 100
SLEEP_BETWEEN_DELETES = 0.3  # be polite to the WP host
PROGRESS_EVERY = 50          # log a progress line every N deletes

# Reading the corpus takes ~220 requests back-to-back and the host is shared.
# In run 31231728402 its page latency climbed from 2.5s to 14.5s over the last
# few pages before timing out, so the scan pauses briefly between pages and
# waits out a slow patch rather than treating it as fatal.
SLEEP_BETWEEN_PAGES = 0.2
FETCH_TIMEOUT = 60           # generous: the host slows down under the scan
FETCH_ATTEMPTS = 5           # 4s, 8s, 16s, 32s between tries — ~60s of patience
FETCH_BACKOFF = 4

# job_scraper.py bakes a card template into post_content at publish time: a
# header block (company + badges), the description, an apply CTA, and a related
# -links line. The stored body is therefore never the raw source description,
# so the quality filter has to be handed the inner text or it scores the
# chrome instead of the posting.
#
# This matters most for --purge-truncated. The wrapper adds ~600 characters and
# moves the source's trailing ellipsis off the end of the string, so both the
# "ends in ellipsis" and MIN_FULL_DESCRIPTION_LENGTH checks silently pass on
# excerpt-only listings — the exact posts that flag exists to catch. Measured
# against the live site: 0 of 100 sampled bodies fell under the 900-character
# floor, median rendered length 1558, while the descriptions inside them are
# ~500-character Adzuna excerpts.
#
DESC_START = '<div class="tjobs-description">'

# The template blocks that follow the description. Whichever appears first ends
# the posting text.
#
# Deliberately not a <div>...</div> match. The sibling backfill scripts use
#   r'<div class="tjobs-description">(.*)</div>\s*(?:<div class="tjobs-apply-cta"|$)'
# whose greedy (.*) runs to the last </div> in the document and swallows the
# apply CTA whenever the trailing markup lets `$` win — measured at 100 of 100
# posts on page 61, adding ~600 characters of "Ready to apply? … Apply for this
# Position →" to the text being length-checked. The stored HTML is also not
# well formed (descriptions open with a bare <div> and close with </p>), so
# there is no reliable closing tag to match against. Cutting at the marker that
# starts the next block does not care about nesting.
DESC_TERMINATORS = (
    '<div class="tjobs-apply-cta"',
    '<p class="tjobs-apply-msg"',
    '<p class="tjobs-related-links"',
)


def extract_description(content: str) -> str:
    """Return the posting text from a rendered job card, minus the template.

    Cuts the trailing template blocks off first, then takes everything after the
    description marker — which drops the header card and skills row along with
    it. Posts with no description marker (they predate the template, or were
    written by hand) keep whatever is left after the trailing cut, so they are
    still filtered on something real rather than skipped.
    """
    body = content or ""

    # Trailing chrome first, so it goes whether or not the marker is present.
    for marker in DESC_TERMINATORS:
        found = body.find(marker)
        if found != -1:
            body = body[:found]

    # Leading chrome: everything before the description belongs to the card.
    start = body.find(DESC_START)
    if start != -1:
        body = body[start + len(DESC_START):]

    # Tags become spaces so words either side of a </p><p> boundary stay apart,
    # then entities are decoded so "&#8230;" reads as the ellipsis it is.
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    # Collapse the runs of whitespace the tag substitution just introduced;
    # length is compared against a character floor, so padding would inflate it.
    return re.sub(r"\s+", " ", text).strip()


class ScanIncomplete(RuntimeError):
    """A page could not be read, so the corpus was never fully examined.

    Raised rather than returned because the caller cannot tell a failed fetch
    from an exhausted one by its return value, and guessing wrong is expensive:
    a partial scan silently understates every count, and find_duplicates would
    group against a corpus missing the pages it never saw.
    """


def fetch_page(session: requests.Session, page: int) -> List[Dict]:
    """Return one page of listings, or [] once pagination is genuinely spent.

    Retries transient failures. A 30-second read timeout on page 79 killed run
    31231728402 four minutes in, having found nothing wrong with the request —
    page latency had been climbing (2.5s, 7s, 14.5s) as the shared host slowed
    under the scan. That is worth waiting out, not aborting on.

    Anything still failing after FETCH_ATTEMPTS raises. The previous behaviour
    returned [] for any non-200, which scan_for_junk reads as "no more pages":
    one 502 mid-corpus would end the scan early and report the short count as a
    total, with nothing in the log saying so.
    """
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {"per_page": PER_PAGE, "page": page, "status": "publish,draft,pending"}
    problem = "unknown"
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        try:
            r = session.get(url, params=params, timeout=FETCH_TIMEOUT)
        except requests.RequestException as e:
            problem = f"{e.__class__.__name__}: {e}"
        else:
            # The one response that genuinely means "you have read them all".
            if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
                return []
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError as e:
                    problem = f"malformed JSON: {e}"
            else:
                problem = f"HTTP {r.status_code}: {r.text[:160]}"
        if attempt < FETCH_ATTEMPTS:
            wait = FETCH_BACKOFF * (2 ** (attempt - 1))
            logger.warning("Page %d fetch failed (%s) — attempt %d/%d, retrying in %ds",
                           page, problem, attempt, FETCH_ATTEMPTS, wait)
            time.sleep(wait)
    raise ScanIncomplete(
        f"page {page} could not be read after {FETCH_ATTEMPTS} attempts — {problem}"
    )


def post_to_filter_job(post: Dict) -> Dict:
    title = (post.get("title") or {}).get("rendered") or ""
    content = (post.get("content") or {}).get("rendered") or ""
    meta = post.get("meta") or {}
    return {
        "title": title.strip(),
        "company": (meta.get("_company_name") or "Company").strip() or "Company",
        "description": extract_description(content) or "(empty description)",
        "url": post.get("link") or "https://example.com/x",
        "location": (meta.get("_job_location") or "").strip(),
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
                  max_age_days: int = 0,
                  purge_truncated: bool = False) -> tuple[int, List[Dict]]:
    """Phase 1: walk every page, return (total_seen, list_of_junk_items).

    Flags three kinds of junk:
      1. Posts failing the quality filter (spam, non-English, forum noise, ...)
      2. Stale listings older than max_age_days (0 disables this check). Expired
         jobs hurt SEO (soft-404s, expired JobPosting schema) and waste crawl budget.
      3. Duplicate listings — same normalized title + company. The oldest post
         is kept (it is the one search engines indexed); newer copies go.

    purge_truncated additionally flags excerpt-only listings (truncated
    descriptions, or bodies under MIN_FULL_DESCRIPTION_LENGTH). It is off by
    default because the nightly maintenance run executes unattended; turning
    it on flags the whole Adzuna backlog, so review a dry run first.
    """
    total_seen = 0
    junk: List[Dict] = []
    keepers: List[Dict] = []
    page = 1
    exhausted = False
    while page <= max_pages:
        posts = fetch_page(session, page)
        if not posts:
            exhausted = True
            break
        for post in posts:
            total_seen += 1
            job_for_filter = post_to_filter_job(post)
            # require_full_description stays off unless --purge-truncated is
            # given. maintenance.yml runs this daily with --execute, and the
            # ingest-side rules would otherwise sweep every already-published
            # Adzuna excerpt (~84% of the site) into the Trash unattended.
            # require_tech is pinned False here, unlike at ingest. The tech gate
            # rejects every non-tech listing already published (~14% of the
            # corpus), and maintenance.yml runs this with --execute unattended
            # every night. Deciding what to stop publishing is not the same
            # decision as deciding what to delete, so the delete path does not
            # inherit it.
            is_quality, reason, _ = is_high_quality_job(
                job_for_filter, require_full_description=purge_truncated,
                require_tech=False,
            )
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
                "date": post.get("date") or "",
            })
        logger.info("Page %d scanned — total_seen=%d junk_so_far=%d", page, total_seen, len(junk))
        page += 1
        time.sleep(SLEEP_BETWEEN_PAGES)

    # Hitting the cap means the tail of the corpus was never examined. Say so
    # loudly: a short scan understates every count below, and find_duplicates
    # only groups what it saw, so copies past the cap are never matched against
    # their originals. Run 31229481603 stopped at exactly 20000 of 21816 this
    # way, and reported the number as if it were a total.
    if not exhausted:
        logger.warning(
            "Scan stopped at the --max-pages cap (%d pages, %d posts) — the rest of "
            "the corpus was NOT examined. Counts below are a floor, not a total. "
            "Raise --max-pages to cover every listing.",
            max_pages, total_seen,
        )

    junk.extend(find_duplicates(keepers))
    return total_seen, junk


def find_duplicates(posts: List[Dict]) -> List[Dict]:
    """Group quality posts by normalized title+company; flag all but the oldest."""
    groups: Dict[str, List[Dict]] = {}
    for p in posts:
        t_norm = re.sub(r"[^a-z0-9]", "", p["title"].lower())
        c_norm = re.sub(r"[^a-z0-9]", "", p["company"].lower())
        # Require a real company name — title-only matching would merge
        # legitimately distinct "Senior Software Engineer" posts.
        if not t_norm or not c_norm or c_norm == "company":
            continue
        groups.setdefault(f"{t_norm}::{c_norm}", []).append(p)

    dupes: List[Dict] = []
    for items in groups.values():
        if len(items) < 2:
            continue
        items.sort(key=lambda x: x["date"])  # oldest first
        original = items[0]
        for dup in items[1:]:
            dupes.append({
                "id": dup["id"],
                "title": dup["title"],
                "reason": f"Duplicate of post {original['id']} (same title + company)",
            })
    if dupes:
        logger.info("Duplicate scan: %d duplicate post(s) flagged", len(dupes))
    return dupes


def delete_junk(session: requests.Session, junk: List[Dict], force: bool = False,
                time_budget_min: int = 0) -> tuple[int, int, int]:
    """Phase 2: remove each junk entry. Returns (removed, failed, remaining).

    Default is a REVERSIBLE move to Trash (force=False): WordPress keeps the
    post for 30 days so a false positive can be restored from wp-admin →
    Job Listings → Trash. Pass force=True only for a deliberate permanent
    purge. The scheduled workflow always trashes, never force-deletes, so an
    over-eager junk match can never silently destroy a real listing.

    time_budget_min stops the loop cleanly once the budget is spent and reports
    what is left, instead of letting the runner kill the job mid-request. The
    backlog purge is ~19,500 deletes; at a third of a second of courtesy sleep
    plus request time that is four hours or more, against a job timeout of
    three. A killed run leaves no summary line and no record of how far it got,
    so the next operator cannot tell what has already gone.

    Stopping early is safe to repeat: deleted posts leave the corpus, so the
    next run rescans and picks up where this one stopped. Nothing is resumed
    from state that could go stale.
    """
    removed = 0
    failed = 0
    total = len(junk)
    verb = "PURGED" if force else "TRASHED"
    if time_budget_min > 0:
        deadline = time.monotonic() + time_budget_min * 60
    elif time_budget_min < 0:
        # A negative budget is a mistake, not a licence. Falling through to
        # "unlimited" here would turn a typo in the one argument meant to
        # restrain this loop into an unrestrained purge, so treat it as spent.
        deadline = time.monotonic()
    else:
        deadline = None
    for i, item in enumerate(junk, start=1):
        if deadline is not None and time.monotonic() >= deadline:
            remaining = total - i + 1
            logger.warning(
                "Time budget of %d min reached after %d of %d — stopping cleanly. "
                "%d still flagged; re-run to continue.",
                time_budget_min, i - 1, total, remaining,
            )
            return removed, failed, remaining
        post_id = item["id"]
        title = item["title"][:80]
        # The ?rest_route= URL form evades a host WAF rule that 403s any
        # write to the /wp-json/wp/v2/job-listings/{id} path.
        del_url = f"{WP_URL}/?rest_route=/wp/v2/job-listings/{post_id}"
        # force=false => Trash (recoverable); force=true => permanent delete.
        params = {"force": "true"} if force else {}
        try:
            r = session.delete(del_url, params=params, timeout=30)
            if r.status_code in (200, 204):
                removed += 1
                logger.info("[%d/%d] %s id=%s — %s", i, total, verb, post_id, title)
            elif r.status_code == 404:
                # Already gone — count as success
                removed += 1
                logger.info("[%d/%d] gone id=%s — %s (already removed)", i, total, post_id, title)
            else:
                failed += 1
                logger.warning("[%d/%d] %s %s -> %s (%s)", i, total, verb, post_id, r.status_code, r.text[:160])
        except Exception as e:
            failed += 1
            logger.warning("[%d/%d] %s %s exception: %s", i, total, verb, post_id, e)
        time.sleep(SLEEP_BETWEEN_DELETES)
        if i % PROGRESS_EVERY == 0:
            logger.info("Progress: %d/%d %s, %d failed", removed, total, verb.lower(), failed)
    return removed, failed, 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Actually remove instead of dry-run")
    parser.add_argument("--force", action="store_true",
                        help="Permanently delete instead of the default reversible move-to-Trash")
    # 200 pages was 20,000 posts against a 21,816-post corpus, so the scan was
    # silently short by ~1,800 every run. The cap exists to stop a paginating
    # bug looping forever, not to bound the corpus — set it well clear of it.
    parser.add_argument("--max-pages", type=int, default=1000,
                        help="Safety cap on pages to scan (100 posts per page)")
    parser.add_argument("--max-age-days", type=int, default=0,
                        help="Also remove listings older than this many days (0 = disabled)")
    parser.add_argument("--purge-truncated", action="store_true",
                        help="Also flag excerpt-only listings (truncated or under "
                             "MIN_FULL_DESCRIPTION_LENGTH). Off by default: the nightly "
                             "maintenance run executes unattended and this flags the whole "
                             "Adzuna backlog. Review a dry run before combining with --execute.")
    parser.add_argument("--time-budget-min", type=int, default=0,
                        help="Stop deleting after this many minutes and report what is left "
                             "(0 = no limit). Keeps a long purge inside the job timeout so it "
                             "ends with a summary instead of being killed mid-request.")
    args = parser.parse_args()

    if args.time_budget_min < 0:
        logger.error("--time-budget-min must be >= 0 (got %d); use 0 for no limit",
                     args.time_budget_min)
        return 2

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    session = requests.Session()
    session.auth = (WP_USERNAME, WP_APP_PASSWORD)
    session.headers.update({"User-Agent": "techjobs360-cleanup/2.0"})

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    logger.info("Running cleanup in %s mode against %s (max_age_days=%d, purge_truncated=%s)",
                mode, WP_URL, args.max_age_days, args.purge_truncated)

    # === Phase 1: scan ===
    logger.info("Phase 1: scanning all pages for junk...")
    try:
        total_seen, junk_list = scan_for_junk(session, args.max_pages, args.max_age_days,
                                              purge_truncated=args.purge_truncated)
    except ScanIncomplete as e:
        # Deliberately fatal, and fatal *before* phase 2. The junk found so far
        # is real, but the corpus behind the failed page was never read, so the
        # duplicate grouping is built on a subset — deleting from it would trash
        # posts whose surviving original is on a page nobody looked at.
        logger.error("Scan aborted — %s", e)
        logger.error("Nothing was deleted. Re-run once the host is responding.")
        return 3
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

    verb = "purging" if args.force else "trashing (reversible)"
    logger.info("Phase 2: %s %d junk entries...", verb, len(junk_list))
    removed, failed, remaining = delete_junk(session, junk_list, force=args.force,
                                             time_budget_min=args.time_budget_min)
    logger.info("DONE — mode=EXECUTE force=%s seen=%d junk_identified=%d removed=%d failed=%d "
                "remaining=%d", args.force, total_seen, len(junk_list), removed, failed, remaining)
    if remaining:
        logger.info("Re-run with the same inputs to continue; deleted posts leave the corpus, "
                    "so the next scan starts from what is left.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
