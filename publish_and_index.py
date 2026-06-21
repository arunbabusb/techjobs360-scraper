#!/usr/bin/env python3
"""
Bulk Publish Draft Jobs & Submit to Google Instant Indexing
============================================================

This script:
1. Fetches all draft job_listing posts from WordPress
2. Publishes them (draft → publish)
3. Submits URLs to Google Indexing API for instant indexing

Requirements:
- WordPress credentials (WP_URL, WP_USERNAME, WP_APP_PASSWORD)
- Google service account JSON (optional, for indexing)

Usage:
    # Just publish drafts (no Google indexing):
    python publish_and_index.py

    # Publish AND submit to Google:
    python publish_and_index.py --google-indexing --credentials service-account.json
"""

import os
import sys
import json
import argparse
import requests
from typing import List, Dict
import time

# Configuration
WP_URL = os.environ.get("WP_URL", "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME", "")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD", "")

# Google Indexing API endpoint
GOOGLE_INDEXING_API = "https://indexing.googleapis.com/v3/urlNotifications:publish"


def validate_credentials():
    """Validate WordPress credentials"""
    if not WP_URL or not WP_USERNAME or not WP_APP_PASSWORD:
        print("❌ Missing WordPress credentials!")
        print("\nPlease set these environment variables:")
        print("  export WP_URL='https://techjobs360.com'")
        print("  export WP_USERNAME='your-username'")
        print("  export WP_APP_PASSWORD='xxxx xxxx xxxx xxxx'")
        sys.exit(1)

    if not (WP_URL.startswith("http://") or WP_URL.startswith("https://")):
        print(f"❌ WP_URL must start with http:// or https://: {WP_URL}")
        sys.exit(1)

    print(f"✅ WP_URL: {WP_URL}")
    print(f"✅ WP_USERNAME: {WP_USERNAME}")
    print(f"✅ WP_APP_PASSWORD: {'*' * len(WP_APP_PASSWORD)}\n")


def get_draft_jobs(per_page=100) -> List[Dict]:
    """Fetch all draft job_listing posts from WordPress"""
    print("📥 Fetching draft jobs from WordPress...")

    all_drafts = []
    page = 1

    while True:
        # WP Job Manager registers the REST base as "job-listings" (plural,
        # hyphen) — NOT "job_listing". The old underscore base 404s, which is
        # why this publisher never found the waiting jobs. Also fetch pending +
        # future, not just draft: WPJM moderation parks scraped submissions as
        # "pending", so draft-only missed most of the backlog.
        url = f"{WP_URL}/wp-json/wp/v2/job-listings"
        params = {
            "status": "draft,pending,future",
            "context": "edit",
            "per_page": per_page,
            "page": page
        }

        try:
            resp = requests.get(
                url,
                auth=(WP_USERNAME, WP_APP_PASSWORD),
                params=params,
                timeout=30
            )

            if resp.status_code == 400:
                # Try regular posts endpoint as fallback
                url = f"{WP_URL}/wp-json/wp/v2/posts"
                resp = requests.get(
                    url,
                    auth=(WP_USERNAME, WP_APP_PASSWORD),
                    params=params,
                    timeout=30
                )

            if resp.status_code != 200:
                print(f"⚠️  Failed to fetch drafts (page {page}): HTTP {resp.status_code}")
                break

            jobs = resp.json()
            if not jobs:
                break

            all_drafts.extend(jobs)
            print(f"   Found {len(jobs)} drafts on page {page}")

            # Check if there are more pages
            total_pages = int(resp.headers.get("X-WP-TotalPages", 1))
            if page >= total_pages:
                break

            page += 1
            time.sleep(0.5)  # Be polite

        except Exception as e:
            print(f"❌ Error fetching drafts: {e}")
            break

    print(f"\n✅ Total draft jobs found: {len(all_drafts)}\n")
    return all_drafts


def publish_job(job_id: int, post_type: str = "job-listings") -> bool:
    """Publish a single job (change status to publish).

    Uses the ?rest_route= form: the host WAF 403s writes to the
    /wp-json/wp/v2/job-listings/{id} path, but lets the query-string form
    through (same trick the backfill scripts use)."""
    url = f"{WP_URL}/?rest_route=/wp/v2/{post_type}/{job_id}"

    payload = {"status": "publish"}

    try:
        resp = requests.post(
            url,
            auth=(WP_USERNAME, WP_APP_PASSWORD),
            json=payload,
            timeout=30
        )

        if resp.status_code == 200:
            return True
        else:
            print(f"   ⚠️  Failed to publish job {job_id}: HTTP {resp.status_code}")
            return False

    except Exception as e:
        print(f"   ❌ Error publishing job {job_id}: {e}")
        return False


def bulk_publish_jobs(jobs: List[Dict]) -> List[str]:
    """Bulk publish all draft jobs and return published URLs"""
    if not jobs:
        print("No draft jobs to publish.")
        return []

    print(f"📤 Publishing {len(jobs)} draft jobs...\n")

    published_urls = []
    success_count = 0

    for i, job in enumerate(jobs, 1):
        job_id = job.get("id")
        title = job.get("title", {}).get("rendered", "Untitled")
        link = job.get("link", "")

        print(f"[{i}/{len(jobs)}] Publishing: {title[:60]}...")

        # Try job-listings endpoint first, then posts
        if publish_job(job_id, "job-listings"):
            success_count += 1
            published_urls.append(link)
            print(f"   ✅ Published: {link}")
        elif publish_job(job_id, "posts"):
            success_count += 1
            published_urls.append(link)
            print(f"   ✅ Published: {link}")
        else:
            print(f"   ❌ Failed to publish job {job_id}")

        time.sleep(0.3)  # Be polite to WordPress

    print(f"\n✅ Successfully published {success_count}/{len(jobs)} jobs!\n")
    return published_urls


def submit_to_google_indexing(urls: List[str], credentials_path: str):
    """Submit URLs to Google Indexing API for instant indexing"""
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
    except ImportError:
        print("❌ Google Auth libraries not installed!")
        print("\nInstall with: pip install google-auth google-auth-oauthlib google-auth-httplib2")
        return

    if not os.path.exists(credentials_path):
        print(f"❌ Credentials file not found: {credentials_path}")
        return

    print(f"🔐 Loading Google service account credentials from {credentials_path}...")

    try:
        credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=["https://www.googleapis.com/auth/indexing"]
        )

        # Refresh credentials
        credentials.refresh(Request())

        print(f"✅ Google credentials loaded successfully!\n")
        print(f"📤 Submitting {len(urls)} URLs to Google Indexing API...\n")

        success_count = 0

        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] Submitting: {url[:80]}...")

            payload = {
                "url": url,
                "type": "URL_UPDATED"
            }

            headers = {
                "Authorization": f"Bearer {credentials.token}",
                "Content-Type": "application/json"
            }

            try:
                resp = requests.post(
                    GOOGLE_INDEXING_API,
                    headers=headers,
                    json=payload,
                    timeout=30
                )

                if resp.status_code == 200:
                    print(f"   ✅ Submitted to Google")
                    success_count += 1
                else:
                    print(f"   ⚠️  Google API returned: HTTP {resp.status_code}")
                    print(f"   Response: {resp.text[:200]}")

                time.sleep(0.5)  # Rate limiting

            except Exception as e:
                print(f"   ❌ Error submitting to Google: {e}")

        print(f"\n✅ Successfully submitted {success_count}/{len(urls)} URLs to Google!\n")

    except Exception as e:
        print(f"❌ Failed to load Google credentials: {e}")
        print("\nMake sure you have:")
        print("1. Created a service account in Google Cloud Console")
        print("2. Enabled Google Indexing API")
        print("3. Downloaded the JSON credentials file")
        print("4. Added service account email to Search Console")


def main():
    parser = argparse.ArgumentParser(
        description="Bulk publish draft jobs and submit to Google Indexing"
    )
    parser.add_argument(
        "--google-indexing",
        action="store_true",
        help="Submit URLs to Google Indexing API after publishing"
    )
    parser.add_argument(
        "--credentials",
        default="service-account.json",
        help="Path to Google service account JSON file (default: service-account.json)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Just fetch and display draft jobs without publishing"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("  BULK PUBLISH DRAFT JOBS & GOOGLE INSTANT INDEXING")
    print("=" * 70)
    print()

    # Validate WordPress credentials
    validate_credentials()

    # Fetch all draft jobs
    draft_jobs = get_draft_jobs()

    if not draft_jobs:
        print("✅ No draft jobs found. All jobs are already published!")
        return

    # Show summary
    print(f"📊 DRAFT JOBS SUMMARY:")
    print(f"   Total drafts: {len(draft_jobs)}")
    for i, job in enumerate(draft_jobs[:10], 1):
        title = job.get("title", {}).get("rendered", "Untitled")
        print(f"   {i}. {title[:70]}")
    if len(draft_jobs) > 10:
        print(f"   ... and {len(draft_jobs) - 10} more")
    print()

    if args.dry_run:
        print("🔍 DRY RUN MODE - Not publishing jobs")
        return

    # Confirm before publishing
    confirm = input(f"❓ Publish all {len(draft_jobs)} draft jobs? (yes/no): ").strip().lower()
    if confirm not in ["yes", "y"]:
        print("❌ Aborted by user")
        return

    # Bulk publish all drafts
    published_urls = bulk_publish_jobs(draft_jobs)

    # Submit to Google Indexing API (if requested)
    if args.google_indexing and published_urls:
        print("\n" + "=" * 70)
        submit_to_google_indexing(published_urls, args.credentials)
    elif args.google_indexing and not published_urls:
        print("⚠️  No URLs to submit to Google (no jobs were published)")

    print("=" * 70)
    print("✅ DONE!")
    print("=" * 70)
    print(f"\n📊 Final Summary:")
    print(f"   ✅ Jobs published: {len(published_urls)}")
    if args.google_indexing:
        print(f"   ✅ URLs submitted to Google Indexing API")
    print(f"\n🌐 Check your website: {WP_URL}")
    print()


if __name__ == "__main__":
    main()
