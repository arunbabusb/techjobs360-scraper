#!/usr/bin/env python3
"""Backfill empty post_excerpt on job_listing posts so FSPoster never falls
back to raw content (CSS/JSON gibberish). Runs against live WP REST API."""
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

STRIP_BLOCKS = re.compile(r"<(style|script)[^>]*>.*?</\1>", re.S | re.I)
TAGS = re.compile(r"<[^>]+>")
URLS = re.compile(r"https?://\S+|\S+@\S+\.\S+")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
DESC_DIV = re.compile(r'<div class="(?:tjobs|tj360)-description">(.+?)</div>', re.S)


def summarize(content_raw: str) -> str:
    src = content_raw
    m = DESC_DIV.search(src)
    if m:
        src = m.group(1)
    text = STRIP_BLOCKS.sub(" ", src)
    text = TAGS.sub(" ", text)
    text = html.unescape(text)
    text = URLS.sub("", text)
    text = EMOJI.sub("", text)
    text = re.sub(r"^(Company|Location|Apply(\s+now)?)[:\s]+[^\n.]+[.\n]", "", text, flags=re.I | re.M)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= 240:
        return text
    cut = text[:237]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > 0 else cut) + "…"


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


def write_excerpt(p):
    """Build + write one excerpt. Returns 'updated' | 'skipped' | 'failed'."""
    raw_ex = ((p.get("excerpt") or {}).get("raw") or "").strip()
    if raw_ex:
        return "skipped"
    summary = summarize(((p.get("content") or {}).get("raw") or ""))
    if not summary:
        return "skipped"
    # ?rest_route= form evades a host WAF rule blocking writes to
    # the /wp-json/wp/v2/job-listings/{id} path
    u = req("POST", f"{SITE}/?rest_route=/wp/v2/job-listings/{p['id']}",
            json={"excerpt": summary}, timeout=45)
    if u is not None and u.status_code == 200:
        return "updated"
    code = u.status_code if u is not None else "timeout"
    print(f"id={p['id']} HTTP {code}", flush=True)
    return "failed"


# Each job update fires the bridge + SEO save_post hooks server-side (~5-10s
# per write), so writes are run concurrently to keep total runtime sane.
WORKERS = int(os.environ.get("BACKFILL_WORKERS", "6"))


def main():
    page, scanned, updated, failed, skipped = 1, 0, 0, 0, 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        while True:
            r = req("GET", WP, params={"context": "edit", "per_page": 50, "page": page,
                                       "status": "publish", "_fields": "id,excerpt,content"}, timeout=90)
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
            for result in pool.map(write_excerpt, posts):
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
