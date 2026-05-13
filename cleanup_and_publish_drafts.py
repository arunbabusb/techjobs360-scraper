#!/usr/bin/env python3
"""
Cleanup & Publish Draft Jobs
=============================
Fetches all draft job_listing posts, strips any leading
"[BLOCKED: ...]" lines from the content, and publishes them.

Usage:
    python3 cleanup_and_publish_drafts.py --test   # publish only the first draft
    python3 cleanup_and_publish_drafts.py          # publish all drafts
"""

import os
import re
import sys
import time
import argparse
import requests

WP_URL = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASSWORD = "IxcQ R3em EsWt iYuq 9FYx 7jQB"

BLOCKED_LINE_RE = re.compile(r"^\s*\[BLOCKED:[^\]]*\]\s*\n?", re.MULTILINE)


def strip_blocked(content: str) -> str:
    out = content
    while True:
        new = BLOCKED_LINE_RE.sub("", out, count=1)
        if new == out:
            break
        out = new
    return out.lstrip("\n")


def get_drafts(per_page=50):
    all_drafts = []
    page = 1
    while True:
        r = requests.get(
            f"{WP_URL}/wp-json/wp/v2/job-listings",
            auth=(WP_USERNAME, WP_APP_PASSWORD),
            params={"status": "draft", "per_page": per_page,
                    "page": page, "context": "edit"},
            timeout=60,
        )
        if r.status_code != 200:
            print(f"  ⚠️  Page {page}: HTTP {r.status_code}")
            break
        jobs = r.json()
        if not jobs:
            break
        all_drafts.extend(jobs)
        print(f"  Page {page}: fetched {len(jobs)} (total {len(all_drafts)})")
        total_pages = int(r.headers.get("X-WP-TotalPages", 1))
        if page >= total_pages:
            break
        page += 1
        time.sleep(0.2)
    return all_drafts


def publish_one(job):
    job_id = job["id"]
    title = job.get("title", {}).get("rendered", "")[:60]
    raw_content = job.get("content", {}).get("raw", "")
    cleaned = strip_blocked(raw_content)

    blocked_lines_removed = raw_content.count("[BLOCKED:") - cleaned.count("[BLOCKED:")

    payload = {
        "status": "publish",
        "content": cleaned,
    }
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/job-listings/{job_id}",
        auth=(WP_USERNAME, WP_APP_PASSWORD),
        json=payload,
        timeout=30,
    )
    if r.status_code != 200:
        print(f"  ❌ {job_id} {title}: HTTP {r.status_code}")
        return False, "http_error"

    data = r.json()
    final_status = data.get("status", "?")
    if final_status == "publish":
        print(f"  ✅ {job_id} {title} (stripped {blocked_lines_removed} BLOCKED lines)")
        return True, "published"
    else:
        print(f"  ⚠️  {job_id} {title}: status reverted to '{final_status}'")
        return False, "still_draft"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true",
                        help="Only attempt the first draft (verify before mass run)")
    parser.add_argument("--limit", type=int, default=0,
                        help="Process at most N drafts (0 = all)")
    args = parser.parse_args()

    print("=" * 60)
    print("  CLEANUP & PUBLISH DRAFT JOBS")
    print("=" * 60)
    print(f"Site: {WP_URL}")
    print(f"User: {WP_USERNAME}")
    print()

    print("Fetching drafts...")
    drafts = get_drafts()
    print(f"\nFound {len(drafts)} drafts total.\n")
    if not drafts:
        return

    if args.test:
        drafts = drafts[:1]
        print("TEST MODE: processing just 1 draft\n")
    elif args.limit:
        drafts = drafts[:args.limit]
        print(f"LIMIT: processing {args.limit} drafts\n")

    ok = 0
    fail_still_draft = 0
    fail_http = 0
    for i, job in enumerate(drafts, 1):
        print(f"[{i}/{len(drafts)}]")
        success, reason = publish_one(job)
        if success:
            ok += 1
        elif reason == "still_draft":
            fail_still_draft += 1
        else:
            fail_http += 1
        time.sleep(0.25)

    print()
    print("=" * 60)
    print(f"  Published: {ok}")
    print(f"  Still draft (blocked): {fail_still_draft}")
    print(f"  HTTP errors: {fail_http}")
    print("=" * 60)

    if fail_still_draft > 0:
        print()
        print("⚠️  Some posts reverted to draft.")
        print("    The OLD 'TechJobs360 Automation Pro' plugin is still active.")
        print("    Deactivate it in WP Admin → Plugins, then re-run this script.")


if __name__ == "__main__":
    main()
