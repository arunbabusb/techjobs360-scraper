#!/usr/bin/env python3
"""Replace the placeholder About and Contact pages with real content.

The live pages literally said "Sample content for About page." / "Sample
content for Contact page." (2026-07-18 audit) — a trust problem for visitors
and a risk for AdSense review, and the site's footer/nav points at them.

Safety: a page is only overwritten when its current content still contains
"Sample content" (or is empty), unless --force is passed — so once the owner
writes their own copy, re-running this script never clobbers it.

The contact email is taken from the WP admin email (GET /wp/v2/settings,
readable with the same application password the workflows already use). If
that call fails, the Contact page simply omits the address and points at the
Privacy Policy instead — nothing is ever invented.

Usage:
    python3 update_site_pages.py            # dry-run: show what would change
    python3 update_site_pages.py --execute

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""
import argparse
import logging
import os
import sys

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pages")

WP_URL = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.environ.get("WP_USERNAME") or "", os.environ.get("WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 (TJ360 pages update)"}


ABOUT_HTML = """
<h2>What TechJobs360 is</h2>
<p>TechJobs360 is a tech-job aggregator. We collect live openings — software
engineering, data &amp; AI, DevOps &amp; cloud, QA, product and more — from
established public job APIs and bring them together in one fast, searchable
place: fresher and off-campus roles in India alongside remote and global
positions.</p>

<h2>Where the jobs come from</h2>
<p>Listings are sourced from public job-search APIs and boards, including
Adzuna, Reed, JSearch, Remotive, Remote OK, Arbeitnow, Jobicy, Himalayas and
The Muse. New listings are imported several times a day, every day.</p>

<h2>How listings are kept clean</h2>
<ul>
<li>Every imported listing passes an automated quality filter (duplicate,
spam, non-tech and non-English listings are rejected).</li>
<li>Listings carry an expiry date; expired roles are removed from search and
from the site automatically.</li>
</ul>

<h2>What we are not</h2>
<p>We are not a recruiter and never charge candidates. Every listing links
out to the employer's or source board's own application page — your
application always happens there, not on TechJobs360. If a listing looks
wrong or has expired, <a href="/contact/">tell us</a> and we'll take it
down.</p>
"""

CONTACT_INTRO = """
<p>The fastest way to reach the TechJobs360 team:</p>
<ul>
<li><strong>Report a listing</strong> — expired, misleading, or one you own
and want removed: send the job page link and we'll act on it.</li>
<li><strong>Employers / partnerships</strong> — tell us about your board or
API and how you'd like your roles listed.</li>
<li><strong>Feedback &amp; corrections</strong> — anything that looks broken
or wrong on the site.</li>
</ul>
"""

CONTACT_EMAIL_BLOCK = """
<p>Email us at <a href="mailto:{email}">{email}</a>. We usually reply within
a few days.</p>
"""

CONTACT_NO_EMAIL_BLOCK = """
<p>Contact details are listed in our <a href="/privacy-policy/">Privacy
Policy</a>.</p>
"""

CONTACT_OUTRO = """
<p><strong>Applying for a job?</strong> Applications go directly to the
employer through the "Apply" button on each listing — we can't forward CVs
or answer questions on an employer's behalf.</p>
"""


def get_admin_email(s: requests.Session) -> str:
    try:
        r = s.get(f"{WP_URL}/?rest_route=/wp/v2/settings", timeout=30)
        if r.status_code == 200:
            return (r.json().get("email") or "").strip()
        log.warning("Settings endpoint returned %s", r.status_code)
    except Exception as e:
        log.warning("Could not read admin email: %s", e)
    return ""


def get_page(s: requests.Session, slug: str):
    r = s.get(f"{WP_URL}/?rest_route=/wp/v2/pages",
              params={"slug": slug, "_fields": "id,slug,content"}, timeout=30)
    r.raise_for_status()
    arr = r.json()
    return arr[0] if arr else None


def update_page(s: requests.Session, page_id: int, content: str) -> bool:
    r = s.post(f"{WP_URL}/?rest_route=/wp/v2/pages/{page_id}",
               json={"content": content}, timeout=60)
    if r.status_code == 200:
        return True
    log.error("Update of page %s failed: %s %s", page_id, r.status_code, r.text[:200])
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="Overwrite even if the page no longer contains 'Sample content'")
    args = ap.parse_args()

    if not (AUTH[0] and AUTH[1]):
        log.error("WP_USERNAME / WP_APP_PASSWORD not set")
        return 2

    s = requests.Session()
    s.auth = AUTH
    s.headers.update(UA)

    email = get_admin_email(s)
    contact_html = CONTACT_INTRO + (
        CONTACT_EMAIL_BLOCK.format(email=email) if email else CONTACT_NO_EMAIL_BLOCK
    ) + CONTACT_OUTRO
    log.info("Contact email %s", "found (from WP admin settings)" if email else "NOT found — omitting")

    targets = {"about": ABOUT_HTML, "contact": contact_html}
    failures = 0
    for slug, new_html in targets.items():
        page = get_page(s, slug)
        if not page:
            log.warning("Page /%s/ not found — skipping", slug)
            continue
        current = (page.get("content") or {}).get("rendered") or ""
        placeholder = ("Sample content" in current) or (not current.strip())
        if not placeholder and not args.force:
            log.info("/%s/ already has real content — leaving it alone", slug)
            continue
        if not args.execute:
            log.info("DRY-RUN would replace /%s/ (page id %s, placeholder=%s)",
                     slug, page["id"], placeholder)
            continue
        if update_page(s, page["id"], new_html):
            log.info("Updated /%s/ (page id %s)", slug, page["id"])
        else:
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
