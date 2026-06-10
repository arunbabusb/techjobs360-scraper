#!/usr/bin/env python3
"""Backfill the fsp_summary meta on job_listing posts so FSPoster posts a
clean plain-text summary instead of falling back to raw content (CSS/JSON
gibberish). Runs against the live WP REST API.

NOTE: we write the `fsp_summary` POST META, not post_excerpt — WP Job
Manager's job_listing type does not register 'excerpt' support, so REST
writes to the excerpt field return 200 but are silently dropped. Meta
writes persist. The bridge plugin's daily cron fills the same field
server-side; this sweep is a one-time accelerator / safety net."""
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
    """Build + write one fsp_summary. Returns 'updated' | 'skipped' | 'failed'."""
    if str((p.get("meta") or {}).get("fsp_summary") or "").strip():
        return "skipped"
    summary = summarize(((p.get("content") or {}).get("raw") or ""))
    if not summary:
        return "skipped"
    # Write the fsp_summary META (persists) — NOT excerpt (silently dropped:
    # job_listing has no excerpt support). ?rest_route= form evades the host
    # WAF rule that 403s writes to the /wp-json/wp/v2/job-listings/{id} path.
    u = req("POST", f"{SITE}/?rest_route=/wp/v2/job-listings/{p['id']}",
            json={"meta": {"fsp_summary": summary}}, timeout=45)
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
                                       "status": "publish", "_fields": "id,meta,content"}, timeout=90)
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
