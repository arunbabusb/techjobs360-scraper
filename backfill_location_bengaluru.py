#!/usr/bin/env python3
"""
Backfill: normalise legacy "Bangalore" job locations to "Bengaluru".

Why this exists
---------------
Job sources still emit the old city name "Bangalore", but the site — and the
homepage city chip, which deep-links to ?search_keywords=Bengaluru — standardise
on the current official spelling "Bengaluru". job_scraper.py now normalises this
for every NEW job (normalize_city_name); this script applies the same fix to the
existing backlog so the Bengaluru chip returns those jobs immediately instead of
waiting for them to expire and be re-scraped.

It only rewrites the _job_location meta. WP Job Manager's keyword search includes
that meta, so updating it is enough for ?search_keywords=Bengaluru to match,
while keeping the change minimal and safe. Re-running is idempotent.

Run modes:
  python3 backfill_location_bengaluru.py             # Dry-run: log what would change
  python3 backfill_location_bengaluru.py --execute   # Actually update _job_location
  python3 backfill_location_bengaluru.py --execute --max-pages 50
"""

import argparse
import logging
import os
import sys
import time

import requests

# Reuse the scraper's normalisation so backfilled jobs match freshly scraped
# ones (single source of truth).
import job_scraper as js

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("backfill-bengaluru")

PER_PAGE = 50
SLEEP_BETWEEN_WRITES = 0.3


def resolve_wp():
    """Read WP creds from env and follow any non-www -> www redirect (the auth
    header is dropped on cross-host redirects otherwise), mirroring apply_css.py."""
    url = (os.environ.get("WP_URL") or "").rstrip("/")
    user = os.environ.get("WP_USERNAME")
    pw = os.environ.get("WP_APP_PASSWORD")
    if not all([url, user, pw]):
        logger.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
        sys.exit(1)
    try:
        probe = requests.head(url + "/wp-json/", timeout=10, allow_redirects=True)
        canonical = probe.url.split("/wp-json")[0].rstrip("/")
        if canonical != url:
            logger.info("WP_URL resolved: %s -> %s", url, canonical)
            url = canonical
    except Exception:
        pass
    return url, (user, pw)


def fetch_page(endpoint, auth, page):
    return requests.get(
        endpoint,
        params={"per_page": PER_PAGE, "page": page, "context": "edit",
                "status": "publish,draft"},
        auth=auth, timeout=45,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true",
                    help="Apply changes (default: dry-run, logs only)")
    ap.add_argument("--max-pages", type=int, default=0,
                    help="Limit pages scanned (0 = all)")
    args = ap.parse_args()

    wp_url, auth = resolve_wp()
    endpoint = f"{wp_url}/wp-json/wp/v2/job-listings"

    r0 = fetch_page(endpoint, auth, 1)
    r0.raise_for_status()
    total_pages = int(r0.headers.get("X-WP-TotalPages", 1))
    if args.max_pages:
        total_pages = min(total_pages, args.max_pages)
    logger.info("Scanning up to %d page(s) of job-listings (mode: %s)…",
                total_pages, "EXECUTE" if args.execute else "dry-run")

    scanned = changed = errors = 0
    for page in range(1, total_pages + 1):
        resp = r0 if page == 1 else fetch_page(endpoint, auth, page)
        if resp.status_code != 200:
            logger.warning("Page %d fetch failed: %s", page, resp.status_code)
            continue
        for p in resp.json():
            scanned += 1
            loc = (p.get("meta") or {}).get("_job_location") or ""
            new_loc = js.normalize_city_name(loc)
            if new_loc == loc:
                continue
            logger.info("#%s: %r -> %r", p.get("id"), loc, new_loc)
            changed += 1
            if not args.execute:
                continue
            try:
                rr = requests.post(f"{endpoint}/{p['id']}",
                                   json={"meta": {"_job_location": new_loc}},
                                   auth=auth, timeout=45)
                if rr.status_code != 200:
                    logger.warning("  update failed: %s", rr.status_code)
                    errors += 1
                time.sleep(SLEEP_BETWEEN_WRITES)
            except requests.RequestException as e:
                logger.warning("  update error: %s", e)
                errors += 1

    verb = "Updated" if args.execute else "Would update (dry-run)"
    logger.info("Done — scanned %d, %s %d, errors %d", scanned, verb, changed, errors)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
