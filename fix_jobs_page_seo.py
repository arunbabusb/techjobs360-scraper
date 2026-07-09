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

Investigation update (2026-07-09): neither core REST meta writes nor
rankmath/v1/updateMeta (HTTP 200) change the served head, and the page also
emits rel=next pointing at /job-dashboard/page/2/ — i.e. an active live-only
plugin (prime suspect: tj360-automation-pro v9) computes the whole SEO head
from the Job Dashboard page instead of the queried page. That needs the
one-time wp-admin fix described in GitHub issue #121. This script remains
the VERIFIER: after the manual fix + LiteSpeed purge, re-run the workflow —
it exits 0 only when /jobs/ serves its own title and canonical.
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

    # Rank Math does NOT register its meta with show_in_rest on this install
    # (verified: core pages endpoint silently drops rank_math_* writes), so use
    # Rank Math's own updateMeta route — the same one its block-editor sidebar
    # calls. Application-password auth satisfies its permission callback.
    upd = requests.post(f"{WP_URL}/wp-json/rankmath/v1/updateMeta", auth=AUTH,
                        json={"objectType": "post", "objectID": pid,
                              "meta": NEW_META}, timeout=60)
    log.info("rankmath/v1/updateMeta -> HTTP %s: %s", upd.status_code, upd.text[:300])
    if upd.status_code not in (200, 201):
        log.error("Update failed. Fix manually: wp-admin > Pages > edit 'Jobs' > "
                  "Rank Math box > set the title and delete the canonical URL "
                  "override (currently /job-dashboard/).")
        return 1

    # A post-meta change doesn't touch post_modified, so LiteSpeed may keep the
    # old cache entry. Nudge the page with a no-op core update (bumps modified
    # time and fires the purge hooks JBP listens to).
    requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{pid}", auth=AUTH,
                  json={}, timeout=60)

    # Verify the live page end-to-end (full HTML, uncacheable query string).
    import time
    ok_title = ok_canon = False
    for attempt in range(3):
        try:
            live = requests.get(f"{WP_URL}/jobs/", timeout=45,
                                headers={"User-Agent": "Mozilla/5.0 (TJ360 SEO fix verify)"},
                                params={"tjverify": str(int(time.time()))})
            html = live.text
            ok_title = "<title>Job Dashboard" not in html
            ok_canon = 'rel="canonical" href="' + WP_URL + '/job-dashboard/"' not in html
            log.info("Live verify (attempt %d): title fixed=%s, canonical fixed=%s",
                     attempt + 1, ok_title, ok_canon)
            if ok_title and ok_canon:
                break
        except Exception as e:
            log.warning("Live verification fetch failed: %s", e)
        time.sleep(10)

    if not (ok_title and ok_canon):
        log.error("Live page still shows the stale Job Dashboard meta. Purge the "
                  "LiteSpeed cache (wp-admin > LiteSpeed Cache > Purge All) and "
                  "re-run this workflow; if it persists, edit the page's Rank "
                  "Math box manually.")
        return 1

    log.info("SUCCESS: /jobs/ now serves its own title and canonical.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
