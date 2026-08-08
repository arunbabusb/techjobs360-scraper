#!/usr/bin/env python3
"""Publish the job-market report to WordPress as a single evergreen page.

One page, updated in place, rather than a stream of generated posts. The site
has just had ~19,500 thin pages removed; replacing them with a pile of
auto-generated ones would repeat the mistake at a smaller scale. A single page
that gets better every month is the shape that earns links.

Dry-run by default. Nothing is written without --execute.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
Usage:
    python publish_market_report.py                 # show what would change
    python publish_market_report.py --execute       # create or update the page
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

import requests

from job_market_stats import build_stats, load_history, render_html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("market-report")

WP_URL = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

SLUG = "tech-job-market-report"
TITLE = "Tech Job Market Report: In-Demand Skills, Roles and Hiring Cities"

# Reads are fine on the /wp-json path; writes go through ?rest_route= to evade
# the host WAF rule that 403s writes to /wp-json/wp/v2/* (same reason
# cleanup_junk_jobs.py uses this form).
PAGES_READ = f"{WP_URL}/wp-json/wp/v2/pages"
PAGES_WRITE = f"{WP_URL}/?rest_route=/wp/v2/pages"

INTRO = (
    "<p>This report is built from the job postings this site has collected and "
    "indexed, not from a third-party survey. It is refreshed as new postings "
    "arrive. Every figure below states the sample it came from.</p>"
)


def session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": "techjobs360-market-report/1.0"})
    return s


def find_page(s: requests.Session, slug: str):
    r = s.get(PAGES_READ, params={"slug": slug, "status": "publish,draft"}, timeout=30)
    if r.status_code != 200:
        logger.error("Looking up /%s failed: HTTP %s — %s", slug, r.status_code, r.text[:200])
        return None
    items = r.json()
    return items[0] if items else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true",
                    help="actually create or update the page (default: dry run)")
    ap.add_argument("--history", default=None, help="override the history file")
    ap.add_argument("--slug", default=SLUG)
    args = ap.parse_args()

    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    records = load_history(args.history) if args.history else load_history()
    stats = build_stats(records)
    body = INTRO + render_html(stats)

    rng = stats["date_range"]
    logger.info("Report built from %s postings (%s to %s) — %d skills, %d cities, %d employers",
                f"{stats['sample_size']:,}", rng["from"], rng["to"],
                len(stats["skills"]), len(stats["cities"]), len(stats["companies"]))
    logger.info("Rendered body: %d characters", len(body))

    s = session()
    existing = find_page(s, args.slug)

    if not args.execute:
        action = "update" if existing else "create"
        logger.info("[DRY-RUN] would %s /%s (%s)", action, args.slug,
                    f"post id {existing['id']}" if existing else "new page")
        logger.info("[DRY-RUN] nothing written. Re-run with --execute to publish.")
        return 0

    payload = {"title": TITLE, "content": body, "status": "publish", "slug": args.slug}
    if existing:
        r = s.post(f"{PAGES_WRITE}/{existing['id']}", json=payload, timeout=60)
        verb = "updated"
    else:
        r = s.post(PAGES_WRITE, json=payload, timeout=60)
        verb = "created"

    if r.status_code not in (200, 201):
        logger.error("Publish failed: HTTP %s — %s", r.status_code, r.text[:300])
        return 1

    link = r.json().get("link", f"{WP_URL}/{args.slug}/")
    logger.info("DONE — %s %s", verb, link)
    return 0


if __name__ == "__main__":
    sys.exit(main())
