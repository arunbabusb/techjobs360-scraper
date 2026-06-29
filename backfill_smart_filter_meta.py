#!/usr/bin/env python3
"""Backfill: write the smart-filter meta (_tj_work_mode, _tj_seniority) onto
already-published job listings so the TechJobs360 Smart Filters plugin's
Work-mode and Experience facets have data for the existing backlog, not just
for jobs scraped from now on.

Why this exists
----------------
techjobs360-smart-filters.php powers faceted search (Naukri/LinkedIn style)
off a few fast, queryable post-meta keys. job_scraper.py now writes those keys
on every new post, but the thousands of jobs already on the site predate that
change and carry none of them — so without this one-off backfill those facets
would only "fill up" slowly as fresh jobs arrive.

We re-derive each value from data the post already has, reusing the scraper's
own classification helpers so backfilled posts agree with freshly-scraped ones
(single source of truth):

  _tj_work_mode  remote | hybrid | onsite
                 Read from the header-card badges the post already renders
                 ("tjobs-remote" / "tjobs-hybrid" CSS classes, exactly how
                 backfill_listing_badges.py reads them); everything else is
                 treated as onsite.
  _tj_seniority  fresher | junior | mid | senior
                 From JS.classify_job() + JS.seniority_category_terms() on the
                 post's title + description, same precedence as the scraper
                 (fresher wins over junior).

What this does NOT backfill
---------------------------
_tj_salary_* — the annualised salary figures come from JSearch's raw
job_min_salary / job_salary_period fields, which were never persisted on
already-published posts (same limitation as the description backfill). Salary
meta therefore only accrues on jobs scraped after the scraper change; old jobs
simply won't appear under the "Salary disclosed" facet, which is harmless.

IMPORTANT: the _tj_* keys are protected (leading underscore). They only persist
over REST when techjobs360-smart-filters.php is active (it register_post_meta()s
them with show_in_rest). Activate the plugin BEFORE running with --execute,
otherwise WordPress silently drops the writes and every post reports "failed".

Run modes:
  python3 backfill_smart_filter_meta.py             # Dry-run: log what would change
  python3 backfill_smart_filter_meta.py --execute   # Actually update posts
  python3 backfill_smart_filter_meta.py --execute --limit 50
"""
import argparse
import html
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Reuse the scraper's exact classification logic so backfilled posts agree with
# freshly-scraped ones.
import job_scraper as JS

SITE = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
JOBS_GET = SITE + "/wp-json/wp/v2/job-listings"             # reads aren't WAF-blocked
JOBS_WRITE = SITE + "/?rest_route=/wp/v2/job-listings"      # WAF-safe write path

WORKERS = int(os.environ.get("BACKFILL_WORKERS", "6"))

# Pull the human-readable description text out of the rendered card so
# classify_job() scores against the same words the scraper saw.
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


def _strip_tags(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", value or "")).strip()


def derive_meta(title: str, content: str, location: str):
    """Return the {_tj_work_mode, _tj_seniority} this post should carry."""
    desc_match = DESC_DIV_RE.search(content)
    desc_text = _strip_tags(desc_match.group(1)) if desc_match else _strip_tags(content)

    # Work mode — prefer the explicit badge the card already shows; fall back to
    # scanning the text the same way the scraper does.
    txt = f"{title} {desc_text}".lower()
    if "tjobs-hybrid" in content or "hybrid" in txt:
        work_mode = "hybrid"
    elif "tjobs-remote" in content or "remote" in txt or "work from home" in txt:
        work_mode = "remote"
    else:
        work_mode = "onsite"

    cls = JS.classify_job(title, desc_text)
    seniority = cls.get("seniority") or ""
    is_fresher = any(slug == "fresher"
                     for _n, slug in JS.seniority_category_terms(title, desc_text, seniority))
    if is_fresher:
        exp = "fresher"
    elif seniority in ("junior", "mid", "senior"):
        exp = seniority
    else:
        exp = ""

    meta = {"_tj_work_mode": work_mode}
    if exp:
        meta["_tj_seniority"] = exp
    return meta


def process_one(post, execute):
    """Returns one of: updated | would-update | unchanged | failed."""
    pid = post["id"]
    content = (post.get("content") or {}).get("raw") or ""
    title = _strip_tags((post.get("title") or {}).get("raw")
                        or (post.get("title") or {}).get("rendered") or "")
    meta = post.get("meta") or {}
    location = meta.get("_job_location") or ""

    desired = derive_meta(title, content, location)

    # Only write keys that are actually missing or wrong, so a re-run is a no-op.
    changed = {k: v for k, v in desired.items() if str(meta.get(k) or "") != str(v)}
    if not changed:
        return "unchanged"

    print(f"#{pid} {title!r} -> {changed} (was "
          f"{ {k: meta.get(k) for k in desired} })", flush=True)

    if not execute:
        return "would-update"

    r = req("POST", f"{JOBS_WRITE}/{pid}", json={"meta": changed}, timeout=45)
    if r is not None and r.status_code == 200:
        # Confirm the protected meta actually stuck (it silently won't if the
        # plugin that registers these keys isn't active).
        body = r.json() if r.content else {}
        saved = (body.get("meta") or {})
        if all(str(saved.get(k, "")) == str(v) for k, v in changed.items()):
            return "updated"
        print(f"  id={pid} write accepted but meta not persisted — is "
              f"techjobs360-smart-filters.php active? (registers these keys for REST)", flush=True)
        return "failed"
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

    print(f"Backfill smart-filter meta on {SITE}  [{'EXECUTE' if args.execute else 'DRY-RUN'}]", flush=True)

    posts = []
    page = 1
    page_failures = 0          # consecutive non-200s on the SAME page
    MAX_PAGE_FAILURES = 5
    while True:
        r = req("GET", JOBS_GET, params={
            "context": "edit", "per_page": 50, "page": page, "status": "publish,draft",
            "_fields": "id,title,meta,content",
        }, timeout=90)
        if r is None:
            print(f"page {page}: giving up after retries", flush=True)
            break
        if r.status_code == 400 and "invalid_page_number" in r.text:
            break
        if r.status_code != 200:
            # Auth/permission failures will never recover by retrying, so fail
            # fast; transient 5xx/429 get a bounded number of re-attempts on the
            # same page before we abort rather than spinning until GitHub's
            # job timeout kills the workflow.
            print(f"page {page}: HTTP {r.status_code} {r.text[:120]}", flush=True)
            if r.status_code in (401, 403):
                print("  non-retryable auth error — aborting.", flush=True)
                break
            page_failures += 1
            if page_failures >= MAX_PAGE_FAILURES:
                print(f"  page {page} failed {page_failures}x — aborting.", flush=True)
                break
            time.sleep(5)
            continue
        page_failures = 0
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
        for res in pool.map(lambda p: process_one(p, args.execute), posts):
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
