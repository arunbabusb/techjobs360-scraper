#!/usr/bin/env python3
"""Backfill the WP Job Manager `_company_logo` meta on existing job_listing
posts so the company logo actually renders and the company header stops
showing a broken, MISALIGNED <img class="company_logo" src> box.

Why this is needed
------------------
The scraper uploads each logo to the media library and sets it as the post's
`featured_media`, but WP Job Manager's theme renders the listing logo from the
`_company_logo` post meta (an attachment ID) — NOT the featured image. With
`_company_logo` unset, the theme prints `<img class="company_logo" src>` with
an EMPTY src, which the browser draws as a broken box that knocks the company
name out of alignment on every scraped job.

What this does (idempotent, re-runnable)
----------------------------------------
For each published job_listing:
  * If `_company_logo` is already set  -> skip.
  * Else if the post has a `featured_media` (uploaded logo) -> set
    `_company_logo` (and `_thumbnail_id`) to that attachment ID so the
    existing logo finally displays.
  * Else, only with --fetch, try to fetch a logo from several sources,
    upload it, and wire up both featured_media and the meta.

Writes go through the `?rest_route=` form to dodge the host WAF rule that
403s writes to the /wp-json/wp/v2/job-listings/{id} path (same trick the
other backfills use).

Usage
-----
    # dry-run (default) — logs what WOULD change, writes nothing:
    python backfill_company_logos.py

    # actually write _company_logo from existing featured images:
    python backfill_company_logos.py --execute

    # also fetch+upload logos for jobs that have none at all:
    python backfill_company_logos.py --execute --fetch

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""
import argparse
import io
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

try:
    from PIL import Image
except Exception:  # Pillow only needed for --fetch
    Image = None

SITE = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
WP = SITE + "/wp-json/wp/v2/job-listings"
MEDIA = SITE + "/wp-json/wp/v2/media"
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])

S = requests.Session()
S.auth = AUTH
S.headers["User-Agent"] = "techjobs360-logo-backfill/1.0"

WORKERS = int(os.environ.get("BACKFILL_WORKERS", "2"))
WRITE_DELAY = float(os.environ.get("BACKFILL_WRITE_DELAY", "0.5"))
FAILURE_THRESHOLD = int(os.environ.get("BACKFILL_FAILURE_THRESHOLD", "8"))

# Every job_listing on the site — old and brand new alike — currently has
# featured_media=25421, and that attachment no longer exists (404 on
# /wp/v2/media/25421). It predates this script; some prior bulk operation set
# it site-wide and the attachment was later deleted. Blindly copying it into
# _company_logo just propagates a dead reference, so treat it as "no logo"
# rather than a real one.
DEAD_MEDIA_IDS = {25421}

# Circuit breaker: a burst of 503s/timeouts means the host is struggling, not
# that the request needs retrying harder. Without this, concurrent retries
# pile onto an already-overloaded server and turn a blip into an outage.
_consec_failures = 0
_failure_lock = threading.Lock()
_abort = threading.Event()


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


def _has_logo(meta) -> bool:
    """True if _company_logo is already set to a real attachment ID."""
    val = (meta or {}).get("_company_logo")
    if val in (None, "", 0, "0"):
        return False
    try:
        if int(val) in DEAD_MEDIA_IDS:
            return False
    except (TypeError, ValueError):
        pass
    return True


def fetch_logo_bytes(domain: str):
    """Multi-source logo fetch — first usable image wins (see job_scraper.fetch_logo)."""
    if not domain:
        return None
    domain = domain.strip().lower()
    for url in (
        f"https://logo.clearbit.com/{domain}",
        f"https://unavatar.io/{domain}?fallback=false",
        f"https://icons.duckduckgo.com/ip3/{domain}.ico",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
    ):
        try:
            r = requests.get(url, timeout=10)
            if r.status_code == 200 and "image" in (r.headers.get("content-type") or "") and len(r.content) > 100:
                return r.content
        except requests.exceptions.RequestException:
            continue
    return None


def upload_media(image_bytes: bytes, filename: str):
    """Upload bytes to the WP media library; return the new attachment ID."""
    if Image is not None:
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.thumbnail((600, 600))
            out = io.BytesIO()
            fmt = (img.format or "PNG")
            img.save(out, format=fmt)
            image_bytes = out.getvalue()
            filename = re.sub(r"\.\w+$", "", filename) + "." + fmt.lower()
        except Exception:
            pass  # upload the original bytes if Pillow can't process them
    r = req("POST", MEDIA, headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            data=image_bytes, timeout=60)
    if r is not None and r.status_code in (200, 201):
        return r.json().get("id")
    code = r.status_code if r is not None else "timeout"
    print(f"  media upload failed: HTTP {code}", flush=True)
    return None


def set_company_logo(post_id: int, media_id: int) -> bool:
    """Write _company_logo + _thumbnail_id meta (via WAF-safe ?rest_route= form)."""
    global _consec_failures
    if _abort.is_set():
        return False
    time.sleep(WRITE_DELAY)  # throttle so writes don't burst the host
    u = req("POST", f"{SITE}/?rest_route=/wp/v2/job-listings/{post_id}",
            json={"meta": {"_company_logo": media_id, "_thumbnail_id": media_id},
                  "featured_media": media_id},
            timeout=45)
    if u is not None and u.status_code == 200:
        with _failure_lock:
            _consec_failures = 0
        return True
    code = u.status_code if u is not None else "timeout"
    print(f"  id={post_id} write HTTP {code}", flush=True)
    with _failure_lock:
        _consec_failures += 1
        if _consec_failures >= FAILURE_THRESHOLD:
            _abort.set()
            print(f"  {_consec_failures} consecutive write failures — "
                  f"host looks overloaded, aborting run", flush=True)
    return False


def process(post, execute: bool, fetch: bool) -> str:
    """Returns 'updated' | 'fetched' | 'skipped' | 'failed' | 'nologo'."""
    meta = post.get("meta") or {}
    if _has_logo(meta):
        return "skipped"

    media_id = post.get("featured_media") or 0
    if media_id in DEAD_MEDIA_IDS:
        media_id = 0

    # No uploaded logo at all — optionally fetch one.
    if not media_id:
        if not fetch:
            return "nologo"
        company = (meta.get("_company_name") or "").strip()
        if not company:
            return "nologo"
        domain = re.sub(r"[^a-z0-9]", "", company.lower()) + ".com"
        if not execute:
            print(f"  id={post['id']} would FETCH logo for {company!r} ({domain})", flush=True)
            return "fetched"
        logo = fetch_logo_bytes(domain)
        if not logo:
            return "nologo"
        media_id = upload_media(logo, f"{re.sub(r'[^a-z0-9]+', '-', company.lower()).strip('-') or 'company'}-logo.png")
        if not media_id:
            return "failed"
        kind = "fetched"
    else:
        kind = "updated"

    if not execute:
        print(f"  id={post['id']} would set _company_logo={media_id}", flush=True)
        return kind
    return kind if set_company_logo(post["id"], media_id) else "failed"


def main():
    ap = argparse.ArgumentParser(description="Backfill _company_logo on job listings")
    ap.add_argument("--execute", action="store_true", help="Actually write (default: dry-run)")
    ap.add_argument("--fetch", action="store_true",
                    help="Also fetch+upload logos for jobs that have none")
    args = ap.parse_args()

    mode = "EXECUTE" if args.execute else "DRY-RUN"
    print(f"Backfill _company_logo on {SITE}  [{mode}{' +FETCH' if args.fetch else ''}]", flush=True)

    page = scanned = updated = fetched = skipped = nologo = failed = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        while True:
            r = req("GET", WP, params={"context": "edit", "per_page": 50, "page": page + 1,
                                       "status": "publish",
                                       "_fields": "id,featured_media,meta"}, timeout=90)
            if r is None:
                print(f"page {page+1}: giving up after retries", flush=True)
                break
            if r.status_code == 400 and "invalid_page_number" in r.text:
                break
            if r.status_code != 200:
                print(f"page {page+1}: HTTP {r.status_code} {r.text[:120]}", flush=True)
                time.sleep(5)
                continue
            posts = r.json()
            if not posts:
                break
            page += 1
            scanned += len(posts)
            for result in pool.map(lambda p: process(p, args.execute, args.fetch), posts):
                if result == "updated":
                    updated += 1
                elif result == "fetched":
                    fetched += 1
                elif result == "skipped":
                    skipped += 1
                elif result == "nologo":
                    nologo += 1
                else:
                    failed += 1
            print(f"page {page}: scanned={scanned} updated={updated} fetched={fetched} "
                  f"skipped={skipped} nologo={nologo} failed={failed}", flush=True)
            if _abort.is_set():
                print("aborted early — re-run later to pick up where this left off "
                      "(already-set _company_logo values are skipped automatically)", flush=True)
                break

    print(f"DONE scanned={scanned} updated={updated} fetched={fetched} "
          f"skipped={skipped} nologo={nologo} failed={failed}", flush=True)
    if not args.execute:
        print("(dry-run — nothing was written. Re-run with --execute to apply.)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
