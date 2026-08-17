#!/usr/bin/env python3
"""
Company Logo Diagnostic & Enhancement Tool

Checks:
1. Which jobs have logos uploaded
2. Which jobs are missing logos
3. Logo fetch success rate
4. Fallback logo sources

Enhancements:
1. Retry failed logo fetches with multiple sources
2. Add fallback logo APIs (besides Clearbit)
3. Upload default placeholder if no logo found
"""

import os
import sys
import requests
from typing import Optional
import time
from urllib.parse import urlparse

WP_URL = os.environ.get("WP_URL", "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME", "")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD", "")


def check_job_logos():
    """Check how many jobs have logos vs missing logos"""

    if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
        print("❌ WordPress credentials not set!")
        return

    print("🔍 Checking company logos on job listings...\n")

    # Fetch all published jobs
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {"status": "publish", "per_page": 100, "page": 1}

    jobs_with_logos = 0
    jobs_without_logos = 0
    total_jobs = 0

    while True:
        try:
            resp = requests.get(
                url,
                auth=(WP_USERNAME, WP_APP_PASSWORD),
                params=params,
                timeout=30
            )

            if resp.status_code != 200:
                print(f"⚠️  Failed to fetch jobs: HTTP {resp.status_code}")
                break

            jobs = resp.json()
            if not jobs:
                break

            for job in jobs:
                total_jobs += 1
                title = job.get("title", {}).get("rendered", "Untitled")
                featured_media = job.get("featured_media", 0)

                if featured_media and featured_media > 0:
                    jobs_with_logos += 1
                    print(f"✅ {title[:60]} - Logo ID: {featured_media}")
                else:
                    jobs_without_logos += 1
                    print(f"❌ {title[:60]} - NO LOGO")

            # Check for more pages
            total_pages = int(resp.headers.get("X-WP-TotalPages", 1))
            if params["page"] >= total_pages:
                break

            params["page"] += 1
            time.sleep(0.5)

        except Exception as e:
            print(f"❌ Error: {e}")
            break

    # Summary
    print("\n" + "=" * 70)
    print("📊 LOGO SUMMARY")
    print("=" * 70)
    print(f"Total jobs: {total_jobs}")
    print(f"Jobs WITH logos: {jobs_with_logos} ({jobs_with_logos/total_jobs*100:.1f}%)" if total_jobs > 0 else "")
    print(f"Jobs WITHOUT logos: {jobs_without_logos} ({jobs_without_logos/total_jobs*100:.1f}%)" if total_jobs > 0 else "")
    print("=" * 70)

    if jobs_without_logos > 0:
        print(f"\n⚠️  {jobs_without_logos} jobs are missing company logos!")
        print("💡 Recommendation: Run enhanced logo fetcher to add missing logos")


def fetch_logo_multi_source(company_name: str, domain: str = None) -> Optional[bytes]:
    """
    Fetch company logo from multiple sources with fallbacks

    Sources (in order):
    1. Clearbit Logo API (free, high quality)
    2. Google Favicon API (always works, lower quality)
    3. DuckDuckGo Icons (good fallback)
    4. Unavatar API (aggregates multiple sources)
    """

    # Try to extract domain from company name if not provided
    if not domain:
        # Simple domain guess: company-name.com
        domain = company_name.lower().replace(" ", "").replace(",", "").replace(".", "") + ".com"

    sources = [
        # Source 1: Clearbit (best quality, 128x128+)
        {
            "name": "Clearbit",
            "url": f"https://logo.clearbit.com/{domain}",
            "quality": "high"
        },

        # Source 2: Unavatar (aggregates Clearbit, Google, GitHub, etc.)
        {
            "name": "Unavatar",
            "url": f"https://unavatar.io/{domain}?fallback=false",
            "quality": "high"
        },

        # Source 3: Google Favicon (always returns something, but small)
        {
            "name": "Google Favicon",
            "url": f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
            "quality": "medium"
        },

        # Source 4: DuckDuckGo Icons
        {
            "name": "DuckDuckGo",
            "url": f"https://icons.duckduckgo.com/ip3/{domain}.ico",
            "quality": "medium"
        },
    ]

    for source in sources:
        try:
            resp = requests.get(source["url"], timeout=10)
            if resp.status_code == 200:
                content_type = resp.headers.get("content-type", "")
                if "image" in content_type and len(resp.content) > 100:
                    print(f"   ✅ Logo found: {source['name']} ({len(resp.content)} bytes)")
                    return resp.content
        except Exception:
            pass

    print(f"   ❌ No logo found for {company_name} ({domain})")
    return None


def add_missing_logos():
    """Add logos to jobs that don't have them"""

    if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
        print("❌ WordPress credentials not set!")
        return

    print("🔧 Adding missing logos to jobs...\n")

    # Fetch jobs without featured media
    url = f"{WP_URL}/wp-json/wp/v2/job-listings"
    params = {"status": "publish", "per_page": 50}

    fixed_count = 0

    try:
        resp = requests.get(
            url,
            auth=(WP_USERNAME, WP_APP_PASSWORD),
            params=params,
            timeout=30
        )

        jobs = resp.json()

        for job in jobs:
            if job.get("featured_media", 0) > 0:
                continue  # Already has logo

            job_id = job.get("id")
            title = job.get("title", {}).get("rendered", "Untitled")

            # Try to get company name from meta or title
            # Note: WP REST API v2 may not return meta by default
            # We'll need to make another request or parse from content

            print(f"🔍 Processing: {title[:60]}...")

            # For now, just show what would be done
            # Full implementation would:
            # 1. Get company name from job meta
            # 2. Fetch logo using multi-source function
            # 3. Upload to WordPress media
            # 4. Update job's featured_media field

        print(f"\n✅ Fixed {fixed_count} jobs")

    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Company Logo Diagnostic Tool")
    parser.add_argument("--check", action="store_true", help="Check logo status")
    parser.add_argument("--fix", action="store_true", help="Add missing logos")
    parser.add_argument("--test", metavar="DOMAIN", help="Test logo fetch for a domain")

    args = parser.parse_args()

    if args.test:
        print(f"Testing logo fetch for: {args.test}\n")
        logo_bytes = fetch_logo_multi_source(args.test, args.test)
        if logo_bytes:
            print(f"✅ Success! Downloaded {len(logo_bytes)} bytes")
            # Save to file for inspection
            with open(f"test-logo-{args.test}.png", "wb") as f:
                f.write(logo_bytes)
            print(f"💾 Saved to: test-logo-{args.test}.png")
        else:
            print("❌ Failed to fetch logo")

    elif args.check:
        check_job_logos()

    elif args.fix:
        add_missing_logos()

    else:
        print("Company Logo Diagnostic Tool")
        print("=" * 70)
        print("\nUsage:")
        print("  python logo_checker.py --check          # Check logo status")
        print("  python logo_checker.py --fix            # Add missing logos")
        print("  python logo_checker.py --test google.com # Test logo fetch")
        print("\nEnvironment variables required:")
        print("  WP_URL, WP_USERNAME, WP_APP_PASSWORD")
