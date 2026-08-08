#!/usr/bin/env python3
"""Repair and de-duplicate half-posted job_listing posts.

Why these exist
---------------
Publishing on the shared host can take longer than the scraper's old 30s
client timeout. When the client gave up and retried, WP had usually already
created the post — so every retry minted another copy. Worse, PHP aborts the
original request when it notices the client disconnect, which happens AFTER
the post insert but BEFORE the WPJM meta / taxonomy / featured-media writes.
The result, visible live on 2026-07-18:

  * duplicate clusters posted seconds apart (slugs like ...-ocho-5,
    ...-ocho-dc963d),
  * posts with an empty `_company_name` (the literal "Company" cards with the
    grey TJ fallback logo),
  * none of them recorded in posted_jobs.json, so later runs re-scraped and
    re-posted them again (...-miro-4, -5 suffixes accumulating over days).

The scraper now checks by slug before retrying (see post_to_wp in
job_scraper.py), so no NEW half-posts should appear. This script cleans up
the ones already live, and is safe to run on a schedule as a backstop.

What it does (idempotent, re-runnable)
--------------------------------------
Phase 1 — scan every job_listing once:
  * Where `_company_name` meta is empty, recover company/location/apply-URL
    from the rendered content (the scraper writes them into the
    .tjobs-header-card markup, which survives the abort).
  * Compute the content fingerprint (same job_fingerprint the scraper uses)
    for every post.

Phase 2 — act:
  * Groups sharing a fingerprint: keep the best copy (meta intact, else
    oldest), TRASH the rest (reversible, 30-day retention — same policy as
    cleanup_junk_jobs.py).
  * Kept posts with empty meta: PATCH `_company_name`, `_job_location`,
    `_job_fingerprint`, `_application` and the fsp_* aliases from the
    recovered values.
  * With --dedup-file: add the kept posts' fingerprints to posted_jobs.json
    so the scraper stops re-posting them (the workflow commits the change).

Writes go through the `?rest_route=` URL form to dodge the host WAF rule
that 403s writes to /wp-json/wp/v2/job-listings/{id} (same as every other
backfill in this repo).

Usage
-----
    python3 repair_half_posted_jobs.py                    # dry-run report
    python3 repair_half_posted_jobs.py --execute          # trash + patch
    python3 repair_half_posted_jobs.py --execute --dedup-file posted_jobs.json

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""
import argparse
import hashlib
import html
import json
import logging
import os
import re
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests

from job_quality_filter import is_high_quality_job
from job_scraper import job_fingerprint

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("repair")

WP_URL = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

PER_PAGE = 100
SLEEP_BETWEEN_WRITES = 0.3

# The scraper writes these into every post's content; they survive the abort
# because the post insert (title/content/slug) happens before the meta writes.
_COMPANY_RE = re.compile(r'class="tjobs-company-name">\s*([^<]*?)\s*<')
_LOCATION_RE = re.compile(r'class="tjobs-badge tjobs-loc">(?:&#128205;|\U0001F4CD)?\s*([^<]*?)\s*<')
_APPLY_RE = re.compile(r'class="tjobs-apply-btn"[^>]*href="([^"]+)"|href="([^"]+)"[^>]*class="tjobs-apply-btn"')


def wp_session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers["User-Agent"] = "Mozilla/5.0 (TJ360 repair script)"
    return s


def fetch_page(session: requests.Session, page: int) -> List[Dict]:
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {
        "per_page": PER_PAGE, "page": page,
        "status": "publish,draft,pending",
        "_fields": "id,date,date_gmt,slug,link,title,content,meta",
    }
    for attempt in (1, 2, 3):
        try:
            r = session.get(url, params=params, timeout=60)
        except Exception as e:
            logger.warning("Page %d fetch attempt %d failed: %s", page, attempt, e)
            time.sleep(5 * attempt)
            continue
        if r.status_code == 400 and "rest_post_invalid_page_number" in r.text:
            return []
        if r.status_code == 200:
            return r.json()
        logger.warning("WP API %s on page %d (attempt %d): %s",
                       r.status_code, page, attempt, r.text[:200])
        time.sleep(5 * attempt)
    return []


def analyse_post(post: Dict) -> Dict:
    """Extract effective title/company/location/apply URL for one post,
    recovering from content when the meta writes were aborted."""
    title = html.unescape(((post.get("title") or {}).get("rendered") or "")).strip()
    content = (post.get("content") or {}).get("rendered") or ""
    meta = post.get("meta") or {}
    meta_company = (meta.get("_company_name") or "").strip()
    meta_location = (meta.get("_job_location") or "").strip()

    parsed_company = ""
    parsed_location = ""
    parsed_apply = ""
    m = _COMPANY_RE.search(content)
    if m:
        parsed_company = html.unescape(m.group(1)).strip()
    m = _LOCATION_RE.search(content)
    if m:
        parsed_location = html.unescape(m.group(1)).strip()
    m = _APPLY_RE.search(content)
    if m:
        parsed_apply = html.unescape(m.group(1) or m.group(2) or "").strip()

    company = meta_company or parsed_company
    location = meta_location or parsed_location
    # Plain-text sample of the body, kept so plan() can run the quality
    # filter: patching a listing the junk sweep is about to trash wastes the
    # per-run time budget (the 2026-07-19 run spent it on "Healthcare
    # Recruiter"-grade backlog).
    text_sample = re.sub(r"<[^>]+>", " ", content)
    text_sample = re.sub(r"\s+", " ", html.unescape(text_sample)).strip()[:800]
    raw_date = (post.get("date_gmt") or post.get("date") or "").rstrip("Z")
    try:
        first_seen = int(datetime.fromisoformat(raw_date).timestamp())
    except ValueError:
        first_seen = int(time.time())

    return {
        "id": post.get("id"),
        "slug": post.get("slug") or "",
        "link": post.get("link") or "",
        "title": title,
        "company": company,
        "location": location,
        "apply_url": parsed_apply,
        "meta_missing": not meta_company,
        "has_fingerprint_meta": bool((meta.get("_job_fingerprint") or "").strip()),
        "date": post.get("date") or "",
        "first_seen": first_seen,
        "fingerprint": job_fingerprint(title, company, location),
        "text_sample": text_sample,
    }


def scan(session: requests.Session, max_pages: int) -> List[Dict]:
    out: List[Dict] = []
    page = 1
    while page <= max_pages:
        posts = fetch_page(session, page)
        if not posts:
            break
        out.extend(analyse_post(p) for p in posts)
        if page % 20 == 0:
            logger.info("Scanned %d pages (%d posts)...", page, len(out))
        page += 1
        time.sleep(0.2)
    logger.info("Scan complete: %d posts", len(out))
    return out


def plan(records: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    """Return (to_trash, to_patch)."""
    groups: Dict[str, List[Dict]] = {}
    for r in records:
        if r["fingerprint"]:
            groups.setdefault(r["fingerprint"], []).append(r)

    to_trash: List[Dict] = []
    keepers: List[Dict] = []
    for fp, items in groups.items():
        if len(items) == 1:
            keepers.append(items[0])
            continue
        # Prefer a copy whose meta survived; among those, the oldest (its URL
        # has been indexed the longest). Everything else is a retry copy.
        items.sort(key=lambda x: (x["meta_missing"], x["date"]))
        keeper, rest = items[0], items[1:]
        keepers.append(keeper)
        for dup in rest:
            to_trash.append({**dup, "reason": f"retry duplicate of post {keeper['id']} (same fingerprint)"})

    needs_patch = [k for k in keepers
                   if (k["meta_missing"] or not k["has_fingerprint_meta"]) and k["company"]]
    # Don't spend the time budget repairing listings the daily junk sweep is
    # going to trash anyway — most of the historical meta-less backlog is
    # exactly that kind of junk.
    to_patch, junk_skipped = [], 0
    for k in needs_patch:
        # require_tech is off here for the same reason the cleanup path pins it
        # off: this repairs posts that are already published, and non-tech ones
        # are not being deleted. Inheriting the ingest gate would leave them on
        # the site with broken badges and filter meta — worse than either
        # publishing them properly or removing them.
        ok, _reason, _score = is_high_quality_job({
            "title": k["title"], "company": k["company"] or "Company",
            "description": k["text_sample"] or "(no description)",
            "url": k["apply_url"] or k["link"] or "https://example.com/x",
            "location": k["location"],
        }, require_tech=False)
        if ok:
            to_patch.append(k)
        else:
            junk_skipped += 1
    if junk_skipped:
        logger.info("Skipping %d meta-less posts that fail the quality filter "
                    "— left for the junk sweep to trash.", junk_skipped)
    return to_trash, to_patch


def trash_posts(session: requests.Session, items: List[Dict],
                deadline: Optional[float] = None) -> Tuple[int, int]:
    ok = failed = 0
    for i, item in enumerate(items, 1):
        if deadline and time.time() > deadline:
            logger.info("Time budget reached during trash phase (%d/%d done) — "
                        "remainder picked up by the next scheduled run.", i - 1, len(items))
            break
        url = f"{WP_URL}/?rest_route=/wp/v2/job-listings/{item['id']}"
        try:
            r = session.delete(url, timeout=30)  # no force => reversible Trash
            if r.status_code in (200, 204, 404):
                ok += 1
                logger.info("[%d/%d] TRASHED id=%s — %s", i, len(items), item["id"], item["title"][:70])
            else:
                failed += 1
                logger.warning("[%d/%d] trash id=%s -> %s (%s)",
                               i, len(items), item["id"], r.status_code, r.text[:150])
        except Exception as e:
            failed += 1
            logger.warning("[%d/%d] trash id=%s exception: %s", i, len(items), item["id"], e)
        time.sleep(SLEEP_BETWEEN_WRITES)
    return ok, failed


def patch_posts(session: requests.Session, items: List[Dict],
                deadline: Optional[float] = None) -> Tuple[int, int]:
    ok = failed = 0
    for i, item in enumerate(items, 1):
        if deadline and time.time() > deadline:
            logger.info("Time budget reached during patch phase (%d/%d done) — "
                        "remainder picked up by the next scheduled run.", i - 1, len(items))
            break
        meta = {
            "_company_name": item["company"],
            "_job_fingerprint": item["fingerprint"],
            "fsp_employer": item["company"],
        }
        if item["location"]:
            meta["_job_location"] = item["location"]
            meta["fsp_location"] = item["location"]
        if item["apply_url"]:
            meta["_application"] = item["apply_url"]
            meta["fsp_apply_url"] = item["apply_url"]
        url = f"{WP_URL}/?rest_route=/wp/v2/job-listings/{item['id']}"
        try:
            r = session.post(url, json={"meta": meta}, timeout=60)
            if r.status_code == 200:
                ok += 1
                logger.info("[%d/%d] PATCHED id=%s — %s @ %s",
                            i, len(items), item["id"], item["title"][:60], item["company"][:40])
            else:
                failed += 1
                logger.warning("[%d/%d] patch id=%s -> %s (%s)",
                               i, len(items), item["id"], r.status_code, r.text[:150])
        except Exception as e:
            failed += 1
            logger.warning("[%d/%d] patch id=%s exception: %s", i, len(items), item["id"], e)
        time.sleep(SLEEP_BETWEEN_WRITES)
    return ok, failed


def update_dedup_file(path: str, records: List[Dict], trashed_ids: set) -> int:
    """Add kept posts' fingerprints to posted_jobs.json so the scraper stops
    re-posting jobs whose original publish was never recorded."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            dedup = json.load(f)
    except Exception as e:
        logger.error("Cannot read dedup file %s: %s", path, e)
        return 0
    if not isinstance(dedup, list):
        logger.error("Unexpected dedup file format; expected list.")
        return 0
    known_fps = {d.get("fingerprint") for d in dedup if isinstance(d, dict) and d.get("fingerprint")}
    added = 0
    for r in records:
        if not r["fingerprint"] or r["fingerprint"] in known_fps or r["id"] in trashed_ids:
            continue
        dedup.append({
            "hash": hashlib.sha1(f"wp-slug:{r['slug']}".encode("utf-8")).hexdigest(),
            "fingerprint": r["fingerprint"],
            "title": r["title"],
            "company": r["company"],
            "location": r["location"],
            "url": r["apply_url"] or r["link"],
            "first_seen": r["first_seen"],
        })
        known_fps.add(r["fingerprint"])
        added += 1
    if added:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dedup, f, ensure_ascii=False, indent=1)
        logger.info("Added %d fingerprint entries to %s", added, path)
    else:
        logger.info("Dedup file already covers every kept post; nothing added.")
    return added


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--execute", action="store_true",
                        help="Actually trash duplicates and patch meta (default: dry-run)")
    parser.add_argument("--max-pages", type=int, default=400)
    parser.add_argument("--dedup-file", default="",
                        help="Path to posted_jobs.json; kept posts' fingerprints are added so the scraper stops re-posting them")
    parser.add_argument("--time-budget-min", type=int, default=0,
                        help="Stop the write phases cleanly after this many minutes "
                             "(0 = unlimited). The 2026-07-19 unbounded run spent 5h "
                             "patching the historical backlog and hit the workflow "
                             "timeout, which skipped every later maintenance step; a "
                             "budgeted run always exits 0 in time and lets the next "
                             "scheduled run continue where it left off.")
    args = parser.parse_args()

    if not (WP_USERNAME and WP_APP_PASSWORD):
        logger.error("WP_USERNAME / WP_APP_PASSWORD not set")
        return 2

    start = time.time()
    session = wp_session()
    records = scan(session, args.max_pages)
    if not records:
        logger.error("Scan returned nothing — aborting (site down?)")
        return 1

    half_posted = [r for r in records if r["meta_missing"]]
    recovered = [r for r in half_posted if r["company"]]
    to_trash, to_patch = plan(records)
    # Newest first: recent half-posts are the ones visitors (and Google) see
    # on the homepage/jobs feed, so under a time budget they get fixed first.
    to_patch.sort(key=lambda x: x["date"], reverse=True)
    logger.info("Posts with empty _company_name: %d (company recoverable for %d)",
                len(half_posted), len(recovered))
    logger.info("Duplicate copies to trash: %d | kept posts needing meta patch: %d",
                len(to_trash), len(to_patch))

    if not args.execute:
        for item in to_trash[:200]:
            logger.info("DRY-RUN would trash id=%s — %s (%s)", item["id"], item["title"][:70], item["reason"])
        for item in to_patch[:200]:
            logger.info("DRY-RUN would patch id=%s — %s @ %s", item["id"], item["title"][:60], item["company"][:40])
        logger.info("DONE mode=DRY-RUN trash=%d patch=%d", len(to_trash), len(to_patch))
        return 0

    # Record fingerprints FIRST: this is what stops the scraper re-posting
    # these jobs, it's cheap (local file), and it must not be lost if the
    # write phases run out of time (on 2026-07-19 it sat after a 5h patch
    # loop and never ran).
    added = 0
    if args.dedup_file:
        trashed_ids = {i["id"] for i in to_trash}
        added = update_dedup_file(args.dedup_file, records, trashed_ids)

    deadline = (start + args.time_budget_min * 60) if args.time_budget_min else None
    t_ok, t_fail = trash_posts(session, to_trash, deadline)
    p_ok, p_fail = patch_posts(session, to_patch, deadline)
    logger.info("DONE mode=EXECUTE trashed=%d/%d patched=%d/%d failed_writes=%d dedup_added=%d",
                t_ok, len(to_trash), p_ok, len(to_patch), t_fail + p_fail, added)
    # Transient per-item write failures (the slow host drops the odd
    # connection) are retried naturally on the next run — they must NOT fail
    # the step, or the workflow skips the dedup commit and every later
    # maintenance step (exactly what run 29683404829 did over 5 write
    # failures out of ~1600). Only a systemic failure — most writes failing —
    # is worth a non-zero exit.
    attempts = t_ok + t_fail + p_ok + p_fail
    if attempts and (t_fail + p_fail) > max(10, attempts // 2):
        logger.error("Majority of writes failed (%d/%d) — flagging the run.",
                     t_fail + p_fail, attempts)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
