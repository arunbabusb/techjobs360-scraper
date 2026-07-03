#!/usr/bin/env python3
"""Migrate the scraper's "Uncategorized" regular posts into proper WP Job
Manager job_listings — categorized, typed, with WPJM meta and a company logo.

Background
----------
While the host WAF was returning 403 on POSTs to /wp-json/wp/v2/job-listings,
job_scraper.post_to_wp fell back to creating a *regular post* for each job.
Those posts sit under the default "Uncategorized" category, at /slug/
URLs, are absent from the /jobs/ search, and carry none of the WPJM meta.
The regular-post fallback has since been removed entirely from
job_scraper.post_to_wp (a job that can't be created as a job_listing is now
skipped and retried on the next run, never downgraded to a blog post) and a
slug-collision retry was added to the job-listing write path itself — the
most common cause of the 4xx that used to trigger the fallback. This script
now exists purely to clean up any Uncategorized posts that still slip through
from other sources (see .github/workflows/migrate-uncategorized.yml, which
runs this daily so a leak never sits visible for more than a day).

Each affected post still embeds the full job HTML, including the JobPosting
JSON-LD, so we recover company / location / apply URL / expiry from it,
re-create the entry as a job_listing via the WAF-safe ?rest_route= endpoint
(the same path the scraper now uses), assign job-categories + job-type using
the scraper's own classifier, attach a logo, then trash the original post.

Safe to re-run: a post whose job already exists as a job_listing (matched by
slug) is just trashed, never duplicated. Reads are done up front so trashing
can't disturb pagination. Dry-run by default; --execute to write.

Usage
-----
    python migrate_uncategorized_jobs.py                 # dry-run
    python migrate_uncategorized_jobs.py --execute       # migrate + trash
    python migrate_uncategorized_jobs.py --execute --no-logo   # skip logos (faster)

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""
import argparse
import json
import os
import re
import sys
import time
import threading
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor

import requests
from slugify import slugify

# Reuse the scraper's exact classification / category / job-type / logo logic
# so migrated jobs are indistinguishable from freshly-scraped ones. Importing
# is side-effect-free: job_scraper only loads config inside main().
import job_scraper as JS

SITE = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
POSTS_GET = SITE + "/wp-json/wp/v2/posts"           # reads aren't WAF-blocked
JOBS_GET = SITE + "/wp-json/wp/v2/job-listings"
JOBS_CREATE = SITE + "/?rest_route=/wp/v2/job-listings"   # WAF-safe write path
POST_WRITE = SITE + "/?rest_route=/wp/v2/posts"           # WAF-safe trash path
UNCATEGORIZED = 1   # default WP post-category term id

WORKERS = int(os.environ.get("MIGRATE_WORKERS", "6"))
JSONLD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

S = None  # authed session, initialised in main()
SEEN_SLUGS = set()           # existing job_listing slugs + ones created this run
SEEN_LOCK = threading.Lock()


def req(method, url, **kw):
    """Request with retry/backoff so one slow response can't kill the run."""
    for attempt in range(5):
        try:
            return S.request(method, url, **kw)
        except requests.exceptions.RequestException as e:
            wait = 2 * (attempt + 1)
            print(f"  {method} retry {attempt+1}/5 after {e.__class__.__name__}; sleep {wait}s", flush=True)
            time.sleep(wait)
    return None


def parse_job(content):
    """Recover job fields from the post's embedded JobPosting JSON-LD."""
    m = JSONLD.search(content or "")
    if not m:
        return None
    try:
        d = json.loads(m.group(1))
    except Exception:
        return None
    if d.get("@type") != "JobPosting":
        return None
    org = d.get("hiringOrganization") or {}
    addr = (d.get("jobLocation") or {}).get("address") or {}
    return {
        "title": (d.get("title") or "").strip(),
        "company": (org.get("name") or "").strip(),
        "location": (addr.get("addressLocality") or "").strip(),
        "apply_url": d.get("url") or "",
        "valid_through": d.get("validThrough") or "",
        "employment_type": d.get("employmentType") or "FULL_TIME",
        "remote": d.get("jobLocationType") == "TELECOMMUTE",
        "description_text": d.get("description") or "",
    }


def preload_existing_slugs():
    """Load every existing job_listing slug once, so per-post dedup is an O(1)
    local set lookup instead of a REST query per post. On this host a single
    slug-filtered job-listings query takes ~6s server-side, so checking 4,000+
    posts one-by-one would take well over an hour; one bulk sweep is ~minutes."""
    page = 0
    while True:
        r = req("GET", JOBS_GET, params={"per_page": 100, "page": page + 1,
                                         "status": "publish,draft,pending,future",
                                         "orderby": "id", "order": "asc",
                                         "_fields": "slug"}, timeout=90)
        if r is None:
            break
        if r.status_code == 400 and "invalid_page_number" in r.text:
            break
        if r.status_code != 200:
            print(f"slug preload page {page+1}: HTTP {r.status_code}", flush=True)
            time.sleep(3)
            continue
        batch = r.json()
        if not batch:
            break
        for j in batch:
            if j.get("slug"):
                SEEN_SLUGS.add(j["slug"])
        page += 1
        total = int(r.headers.get("X-WP-TotalPages", page))
        if page % 10 == 0 or page >= total:
            print(f"  slug preload page {page}/{total}: {len(SEEN_SLUGS)} slugs", flush=True)
        if page >= total:
            break
    print(f"Pre-loaded {len(SEEN_SLUGS)} existing job-listing slugs.\n", flush=True)


def trash_post(pid):
    r = req("DELETE", f"{POST_WRITE}/{pid}", timeout=30)  # no force => Trash (reversible)
    return r is not None and r.status_code in (200, 410)


def build_logo(company):
    """Fetch (multi-source) + upload a company logo; return the attachment id."""
    domain = re.sub(r"[^a-z0-9]", "", (company or "").lower()) + ".com"
    if domain == ".com":
        return None
    try:
        data = JS.fetch_logo(domain)
        if not data:
            return None
        from PIL import Image
        img = Image.open(BytesIO(data))
        img.thumbnail((600, 600))
        out = BytesIO()
        fmt = img.format or "PNG"
        img.save(out, format=fmt)
        name = (slugify(company or "company") or "company") + "-logo." + fmt.lower()
        return JS.upload_media_to_wp(out.getvalue(), name)
    except Exception:
        return None


def migrate_one(post, execute, want_logo):
    """Returns one of: migrated | dup | nonjob | fail (or *-dry for dry-run)."""
    pid = post["id"]
    content = (post.get("content") or {}).get("raw") \
        or (post.get("content") or {}).get("rendered") or ""
    info = parse_job(content)
    if not info or not info["title"]:
        return "nonjob"

    slug = slugify(f"{info['title']}-{info['company']}")[:180]

    # Dedup against existing job_listings (pre-loaded) + ones created this run.
    # The check-and-reserve is locked so two posts with the same slug can't both
    # create a listing.
    with SEEN_LOCK:
        duplicate = slug in SEEN_SLUGS
        if not duplicate:
            SEEN_SLUGS.add(slug)   # reserve this slug for the post we're about to migrate
    if duplicate:
        # Job already exists (or an earlier duplicate in this backlog) -> just trash the post.
        if not execute:
            return "dup"
        return "dup" if trash_post(pid) else "fail"

    if not execute:
        return "migrated"  # would migrate

    # Classify exactly like the scraper.
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", content)).strip()
    cls = JS.classify_job(info["title"], info["description_text"] or plain)

    cat_ids = []
    role_key = cls.get("role") or "other"
    role_label = JS.ROLE_CATEGORY_LABELS.get(role_key) or JS.DEFAULT_JOB_CATEGORY_NAME
    rid = JS._get_or_create_job_category_id(role_label, JS.ROLE_CATEGORY_SLUGS.get(role_key))
    if rid:
        cat_ids.append(rid)
    for name, sslug in JS.seniority_category_terms(info["title"], info["description_text"], cls.get("seniority")):
        sid = JS._get_or_create_job_category_id(name, sslug)
        if sid and sid not in cat_ids:
            cat_ids.append(sid)

    job_type_id = JS._job_type_id({"title": info["title"], "description": info["description_text"],
                                   "raw": {"employment_type": info["employment_type"]}})

    media_id = build_logo(info["company"]) if want_logo else None

    payload = {
        "title": info["title"],
        "content": content,                       # reuse the styled HTML verbatim
        "excerpt": (post.get("excerpt") or {}).get("raw") or "",
        "slug": slug,
        "status": "publish",
        "job-types": [job_type_id],
        "meta": {
            "_company_name": info["company"],
            "_job_location": info["location"],
            "_application": info["apply_url"],
            "_job_expires": info["valid_through"],
            "_filled": "0",
            "_job_source": "migrated",
            "fsp_employer": info["company"],
            "fsp_location": info["location"] or "Remote",
            "fsp_apply_url": info["apply_url"],
        },
    }
    if cat_ids:
        payload["job-categories"] = cat_ids
    if media_id:
        payload["featured_media"] = media_id
        payload["meta"]["_company_logo"] = media_id
        payload["meta"]["_thumbnail_id"] = media_id

    r = req("POST", JOBS_CREATE, json=payload, timeout=60)
    if r is None or r.status_code != 201:
        with SEEN_LOCK:
            SEEN_SLUGS.discard(slug)   # release the reservation so a re-run can retry it
        code = r.status_code if r is not None else "timeout"
        body = (r.text[:160] if r is not None else "")
        print(f"  post {pid} create HTTP {code}: {body}", flush=True)
        return "fail"

    trash_post(pid)  # created OK; remove the Uncategorized original
    return "migrated"


def collect_posts():
    """Phase 1: read every Uncategorized post up front (so trashing in phase 2
    can't disturb pagination)."""
    out, page = [], 1
    while True:
        r = req("GET", POSTS_GET, params={"categories": UNCATEGORIZED, "per_page": 50,
                                          "page": page, "status": "publish", "context": "edit",
                                          "_fields": "id,title,slug,content,excerpt"}, timeout=90)
        if r is None:
            break
        if r.status_code == 400 and "invalid_page_number" in r.text:
            break
        if r.status_code != 200:
            print(f"read page {page}: HTTP {r.status_code} {r.text[:120]}", flush=True)
            time.sleep(5)
            continue
        batch = r.json()
        if not batch:
            break
        out.extend(batch)
        total_pages = int(r.headers.get("X-WP-TotalPages", page))
        print(f"read page {page}/{total_pages}: collected {len(out)} posts", flush=True)
        if page >= total_pages:
            break
        page += 1
    return out


def main():
    ap = argparse.ArgumentParser(description="Migrate Uncategorized job posts -> job_listings")
    ap.add_argument("--execute", action="store_true", help="Actually migrate (default: dry-run)")
    ap.add_argument("--no-logo", action="store_true", help="Skip logo fetch/upload (faster)")
    ap.add_argument("--limit", type=int, default=0, help="Process at most N posts (0 = all)")
    args = ap.parse_args()

    global S
    S = JS.wp_session()
    want_logo = not args.no_logo

    print(f"Migrate Uncategorized posts on {SITE}  "
          f"[{'EXECUTE' if args.execute else 'DRY-RUN'}{'' if want_logo else ' no-logo'}]", flush=True)

    preload_existing_slugs()
    posts = collect_posts()
    if args.limit:
        posts = posts[:args.limit]
    print(f"Collected {len(posts)} Uncategorized posts to evaluate.\n", flush=True)

    migrated = dup = nonjob = fail = done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for res in pool.map(lambda p: migrate_one(p, args.execute, want_logo), posts):
            done += 1
            migrated += res == "migrated"
            dup += res == "dup"
            nonjob += res == "nonjob"
            fail += res == "fail"
            if done % 50 == 0:
                print(f"  ...{done}/{len(posts)}  migrated={migrated} dup={dup} "
                      f"nonjob={nonjob} fail={fail}", flush=True)

    print(f"\nDONE evaluated={done} migrated={migrated} dup={dup} nonjob={nonjob} fail={fail}", flush=True)
    if not args.execute:
        print("(dry-run — nothing written. Re-run with --execute to apply.)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
