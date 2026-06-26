#!/usr/bin/env python3
"""Backfill: re-derive header-card location/seniority badges, the matching
job_listing_region taxonomy term, and strip a mismatched "About <Other
Company>" intro paragraph on already-published job listings.

Why this exists
----------------
job_scraper.py's post_to_wp() had three bugs (fixed for new jobs going
forward, see the PR that added this script):

1. The header-card region badge always named whichever continent's query
   batch surfaced the job (e.g. an India-based listing scraped under the
   Africa query batch was badged "Africa"), instead of the job's real
   location.
2. Badge <span> elements were concatenated with no separating space, so they
   could visually fuse into unreadable strings like "KarnatakaSeniorAfrica"
   if the theme's CSS ever dropped the flex gap.
3. Seniority classification used plain substring matching, so a company
   blurb saying "a leading provider" false-matched the "lead" keyword and
   mislabeled the listing "Senior".

This script re-applies the same corrected logic to the existing backlog so
already-live listings get fixed too, not just new ones.

The job_listing_region taxonomy term is checked on *every* post independently
of whether its badges/about-paragraph need a content rewrite — including
posts that predate the header-card format entirely — by comparing each
post's current region term(s) against freshly computed classify_region()
output, not just as a side effect of a content change.

What this does NOT fix
-----------------------
Short/truncated JSearch descriptions can't be backfilled here: upgrading them
requires re-fetching JSearch's /job-details by job_id, and that id was never
persisted on already-published posts (only hash/title/company/location/url
went into the dedup file). Re-matching an old post to a JSearch job_id by
title+company search would risk attaching a *different* job's details — the
same class of bug this script fixes — so it's intentionally not attempted.
Only newly scraped jobs get the full description.

Run modes:
  python3 backfill_listing_badges.py             # Dry-run: log what would change
  python3 backfill_listing_badges.py --execute   # Actually update posts
  python3 backfill_listing_badges.py --execute --limit 50
"""
import argparse
import html
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Reuse the scraper's exact classification/region logic so backfilled posts
# agree with freshly-scraped ones (single source of truth).
import job_scraper as JS

SITE = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
JOBS_GET = SITE + "/wp-json/wp/v2/job-listings"             # reads aren't WAF-blocked
JOBS_WRITE = SITE + "/?rest_route=/wp/v2/job-listings"      # WAF-safe write path
REGIONS_GET = SITE + "/wp-json/wp/v2/job_listing_region"    # reads aren't WAF-blocked

WORKERS = int(os.environ.get("BACKFILL_WORKERS", "6"))

# Badge spans never nest <div> elements, so a non-greedy match up to the next
# </div> always lands on the badges container's own closing tag.
BADGES_RE = re.compile(r'(<div class="tjobs-badges">)(.*?)(</div>)', re.S)
# Only strips a paragraph that is the *immediate* first child of the
# description div — deliberately more conservative than the live soup.find('p')
# check, since this is rewriting already-published content.
FIRST_P_RE = re.compile(r'(<div class="tjobs-description">\s*)<p>(.*?)</p>', re.S)
DESC_DIV_RE = re.compile(r'<div class="tjobs-description">(.*)</div>\s*(?:<div class="tjobs-apply-cta"|$)', re.S)

S = None  # authed session, initialised in main()


def req(method, url, **kw):
    """Request with retry/backoff so one slow response can't kill the run."""
    for attempt in range(5):
        try:
            return S.request(method, url, **kw)
        except Exception as e:
            wait = 2 * (attempt + 1)
            print(f"  {method} retry {attempt+1}/5 after {e.__class__.__name__}; sleep {wait}s", flush=True)
            time.sleep(wait)
    return None


def preload_region_terms():
    """GET every existing job_listing_region term once and return {id: name}.

    Lets process_one() compare a post's *current* region term(s) against the
    freshly computed one without a REST round-trip per post, and seeds
    JS._JOB_REGION_CACHE (keyed by name) so _get_or_create_region_id() never
    re-looks-up a term this preload already found."""
    id_to_name = {}
    page = 1
    while True:
        r = req("GET", REGIONS_GET, params={
            "per_page": 100, "page": page, "hide_empty": "false", "_fields": "id,name",
        }, timeout=60)
        if r is None:
            print("region term preload: giving up after retries", flush=True)
            break
        if r.status_code == 404:
            print("job_listing_region endpoint missing (Regions addon not active?); "
                  "region backfill will be skipped", flush=True)
            JS._JOB_REGION_ENDPOINT_MISSING = True
            break
        if r.status_code == 400 and "invalid_page_number" in r.text:
            break
        if r.status_code != 200:
            print(f"region term preload page {page}: HTTP {r.status_code}", flush=True)
            break
        batch = r.json()
        if not batch:
            break
        for t in batch:
            id_to_name[t["id"]] = t["name"]
            JS._JOB_REGION_CACHE[t["name"]] = t["id"]
        if len(batch) < 100:
            break
        page += 1
    print(f"Pre-loaded {len(id_to_name)} existing job_listing_region terms.\n", flush=True)
    return id_to_name


def _strip_tags(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", value or "")).strip()


def build_badges(location: str, work_type: str, seniority: str, region_name: str) -> str:
    badge_list = []
    if location:
        badge_list.append(f'<span class="tjobs-badge tjobs-loc">&#128205; {location}</span>')
    if work_type == "remote":
        badge_list.append('<span class="tjobs-badge tjobs-remote">Remote</span>')
    elif work_type == "hybrid":
        badge_list.append('<span class="tjobs-badge tjobs-hybrid">Hybrid</span>')
    if seniority:
        badge_list.append(f'<span class="tjobs-badge tjobs-level">{seniority.title()}</span>')
    if region_name and region_name.lower() not in location.lower():
        badge_list.append(f'<span class="tjobs-badge tjobs-region">{region_name}</span>')
    return " ".join(badge_list)


def process_one(post, execute, id_to_name):
    """Returns one of: updated | would-update | unchanged | failed."""
    pid = post["id"]
    content = (post.get("content") or {}).get("raw") or ""
    has_badges = "tjobs-badges" in content  # false for posts that predate the header-card format

    title = _strip_tags((post.get("title") or {}).get("raw") or (post.get("title") or {}).get("rendered") or "")
    meta = post.get("meta") or {}
    company = meta.get("_company_name") or ""
    location = meta.get("_job_location") or ""

    desc_match = DESC_DIV_RE.search(content)
    desc_text = _strip_tags(desc_match.group(1)) if desc_match else _strip_tags(content)

    cls = JS.classify_job(title, desc_text)
    seniority = cls.get("seniority") or ""
    work_type = "remote" if "tjobs-remote" in content else ("hybrid" if "tjobs-hybrid" in content else "")
    region_slug, region_name = JS.classify_region(location, "", work_type == "remote")

    new_content = content
    badges_changed = False
    if has_badges:
        m = BADGES_RE.search(content)
        if m:
            new_badges = build_badges(location, work_type, seniority, region_name)
            if new_badges != m.group(2):
                badges_changed = True
                new_content = BADGES_RE.sub(lambda mm: mm.group(1) + new_badges + mm.group(3), new_content, count=1)

    about_stripped = False
    fp = FIRST_P_RE.search(new_content)
    if fp and JS._about_intro_mismatches_company(_strip_tags(fp.group(2)), company):
        about_stripped = True
        new_content = FIRST_P_RE.sub(lambda mm: mm.group(1), new_content, count=1)

    # Region taxonomy is checked independently of the content rewrite above,
    # against the post's *current* term(s), so every job_listing post gets a
    # correctness check -- not just ones whose badges/about text also changed.
    current_ids = [r for r in (post.get("job_listing_region") or []) if isinstance(r, int)]
    current_names = {id_to_name.get(r) for r in current_ids} - {None}
    region_mismatch = (not JS._JOB_REGION_ENDPOINT_MISSING) and bool(region_name) and current_names != {region_name}

    if not (badges_changed or about_stripped or region_mismatch):
        return "unchanged"

    new_region_ids = []
    if execute and region_mismatch:
        reg_id = JS._get_or_create_region_id(region_name, region_slug)
        if reg_id:
            new_region_ids = [reg_id]

    tag = ("badges" if badges_changed else "") + ("+about" if about_stripped else "") + ("+region" if region_mismatch else "")
    print(f"#{pid} [{tag}] {title!r} @ {company!r} ({location!r}) -> region={region_name!r} "
          f"(was {sorted(n for n in current_names if n) or 'none'}) seniority={seniority!r}", flush=True)

    if not execute:
        return "would-update"

    payload = {}
    if new_content != content:
        payload["content"] = new_content
    if region_mismatch and new_region_ids:
        payload["job_listing_region"] = new_region_ids
    if not payload:
        return "unchanged"
    r = req("POST", f"{JOBS_WRITE}/{pid}", json=payload, timeout=45)
    if r is not None and r.status_code == 200:
        return "updated"
    code = r.status_code if r is not None else "timeout"
    print(f"  id={pid} update failed: HTTP {code}", flush=True)
    return "failed"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true", help="Apply changes (default: dry-run, logs only)")
    ap.add_argument("--limit", type=int, default=0, help="Process at most N posts (0 = all)")
    args = ap.parse_args()

    global S
    S = JS.wp_session()

    print(f"Backfill listing badges on {SITE}  [{'EXECUTE' if args.execute else 'DRY-RUN'}]", flush=True)

    id_to_name = preload_region_terms()

    posts = []
    page = 1
    while True:
        r = req("GET", JOBS_GET, params={
            "context": "edit", "per_page": 50, "page": page, "status": "publish,draft",
            "_fields": "id,title,meta,content,job_listing_region",
        }, timeout=90)
        if r is None:
            print(f"page {page}: giving up after retries", flush=True)
            break
        if r.status_code == 400 and "invalid_page_number" in r.text:
            break
        if r.status_code != 200:
            print(f"page {page}: HTTP {r.status_code} {r.text[:120]}", flush=True)
            time.sleep(5)
            continue
        batch = r.json()
        if not batch:
            break
        posts.extend(batch)
        total_pages = int(r.headers.get("X-WP-TotalPages", page))
        print(f"read page {page}/{total_pages}: collected {len(posts)} posts", flush=True)
        if page >= total_pages or (args.limit and len(posts) >= args.limit):
            break
        page += 1

    if args.limit:
        posts = posts[:args.limit]
    print(f"Evaluating {len(posts)} posts.\n", flush=True)

    updated = would_update = unchanged = failed = done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for res in pool.map(lambda p: process_one(p, args.execute, id_to_name), posts):
            done += 1
            updated += res == "updated"
            would_update += res == "would-update"
            unchanged += res == "unchanged"
            failed += res == "failed"
            if done % 100 == 0:
                print(f"  ...{done}/{len(posts)} updated={updated} would-update={would_update} "
                      f"unchanged={unchanged} failed={failed}", flush=True)

    print(f"\nDONE evaluated={done} updated={updated} would-update={would_update} "
          f"unchanged={unchanged} failed={failed}", flush=True)
    if not args.execute:
        print("(dry-run — nothing written. Re-run with --execute to apply.)", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
