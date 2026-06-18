#!/usr/bin/env python3
"""Backfill job-listing titles that still contain HTML entities (e.g. "&amp;"
instead of "&") from before job_scraper.py started decoding titles at scrape
time. Runs against the live WP REST API."""
import html
import os
import re
import sys
import time

import requests
from concurrent.futures import ThreadPoolExecutor

SITE = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
WP = SITE + "/wp-json/wp/v2/job-listings"
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
S = requests.Session()
S.auth = AUTH
S.headers["User-Agent"] = "techjobs360-backfill/1.0"

ENTITY_RE = re.compile(r"&(?:[a-zA-Z][a-zA-Z0-9]*|#[0-9]+|#x[0-9a-fA-F]+);")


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


def fix_title(p):
    """Decode HTML entities in one post's title. Returns 'updated' | 'skipped' | 'failed'."""
    raw_title = ((p.get("title") or {}).get("raw") or "")
    if not ENTITY_RE.search(raw_title):
        return "skipped"
    decoded = html.unescape(raw_title)
    if decoded == raw_title:
        return "skipped"
    u = req("POST", f"{SITE}/?rest_route=/wp/v2/job-listings/{p['id']}",
            json={"title": decoded}, timeout=45)
    if u is not None and u.status_code == 200:
        return "updated"
    code = u.status_code if u is not None else "timeout"
    print(f"id={p['id']} HTTP {code}", flush=True)
    return "failed"


WORKERS = int(os.environ.get("BACKFILL_WORKERS", "6"))


def main():
    page, scanned, updated, failed, skipped = 1, 0, 0, 0, 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        while True:
            r = req("GET", WP, params={"context": "edit", "per_page": 50, "page": page,
                                       "status": "publish,draft,pending", "_fields": "id,title"}, timeout=90)
            if r is None:
                print(f"page {page}: giving up after retries", flush=True)
                break
            if r.status_code == 400 and "invalid_page_number" in r.text:
                break
            if r.status_code != 200:
                print(f"page {page}: HTTP {r.status_code} {r.text[:120]}", flush=True)
                time.sleep(5)
                continue
            posts = r.json()
            if not posts:
                break
            scanned += len(posts)
            for result in pool.map(fix_title, posts):
                if result == "updated":
                    updated += 1
                elif result == "failed":
                    failed += 1
                else:
                    skipped += 1
            print(f"page {page}: scanned={scanned} updated={updated} "
                  f"skipped={skipped} failed={failed}", flush=True)
            page += 1
    print(f"DONE scanned={scanned} updated={updated} skipped={skipped} failed={failed}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
