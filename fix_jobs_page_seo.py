#!/usr/bin/env python3
"""
Fix the Rank Math SEO meta on the /jobs/ page.

Found in the July 2026 audit: the "Jobs" page (the site's most important
page) renders with

    <title>Job Dashboard - TechJobs360</title>
    <link rel="canonical" href="https://www.techjobs360.com/job-dashboard/">

on a LiteSpeed cache MISS — i.e. it's real post meta, not a cache artifact.
The page was almost certainly cloned from the Job Dashboard page at some
point and inherited its rank_math_title / rank_math_canonical_url meta, so
the jobs hub has been telling Google "I'm a duplicate of the user dashboard"
— suppressing its indexing entirely.

This script clears the stale canonical override and sets a proper title and
description via the core REST API (Rank Math registers its meta with
show_in_rest for the block editor). Idempotent and safe to re-run.
"""

import os
import sys
import logging

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("fix_jobs_page_seo")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)

NEW_META = {
    "rank_math_title": "Browse 20,000+ Tech Jobs — Software, Data, AI, DevOps & Remote | TechJobs360",
    "rank_math_description": ("Search and filter thousands of live tech jobs updated daily: "
                              "software engineering, data & AI, DevOps, cloud and remote roles "
                              "across India and worldwide. Apply directly."),
    # Empty string clears the stale /job-dashboard/ canonical override so
    # Rank Math falls back to the page's own permalink.
    "rank_math_canonical_url": "",
}


def main() -> int:
    # Locate the page that lives at /jobs/
    r = requests.get(f"{WP_URL}/wp-json/wp/v2/pages", auth=AUTH,
                     params={"slug": "jobs", "_fields": "id,slug,link,title"}, timeout=30)
    r.raise_for_status()
    pages = r.json()
    if not pages:
        log.error("No page with slug 'jobs' found.")
        return 1
    page = pages[0]
    pid = page["id"]
    log.info("Jobs page: id=%s title=%r link=%s", pid, page["title"]["rendered"], page["link"])

    # Show current meta for the record
    cur = requests.get(f"{WP_URL}/wp-json/wp/v2/pages/{pid}", auth=AUTH,
                       params={"context": "edit", "_fields": "meta"}, timeout=30)
    cur.raise_for_status()
    cur_meta = cur.json().get("meta", {})
    for k in NEW_META:
        log.info("before: %s = %r", k, cur_meta.get(k, "<not exposed in REST>"))

    upd = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{pid}", auth=AUTH,
                        json={"meta": NEW_META}, timeout=60)
    if upd.status_code not in (200, 201):
        log.error("Update failed (%s): %s", upd.status_code, upd.text[:400])
        log.error("If Rank Math meta isn't REST-exposed on this install, fix it "
                  "manually: wp-admin > Pages > edit 'Jobs' > Rank Math box > "
                  "set the title and delete the canonical URL override.")
        return 1

    new_meta = upd.json().get("meta", {})
    changed = all(new_meta.get(k) == v for k, v in NEW_META.items())
    for k in NEW_META:
        log.info("after:  %s = %r", k, new_meta.get(k))
    if not changed:
        log.warning("Some meta fields did not persist — verify in wp-admin.")

    # Verify the live page after the update (post save purges its cache entry)
    try:
        live = requests.get(f"{WP_URL}/jobs/", timeout=45,
                            headers={"User-Agent": "Mozilla/5.0 (TJ360 SEO fix verify)"},
                            params={"nocache": "1"})
        head = live.text[:6000]
        ok_title = "Job Dashboard" not in head
        ok_canon = "/job-dashboard/" not in head
        log.info("Live verify: title fixed=%s, canonical fixed=%s", ok_title, ok_canon)
        if not (ok_title and ok_canon):
            log.warning("Live page still shows old values — the LiteSpeed cache may "
                        "need a manual purge (wp-admin > LiteSpeed Cache > Purge All).")
    except Exception as e:
        log.warning("Live verification fetch failed: %s", e)

    return 0


if __name__ == "__main__":
    sys.exit(main())
