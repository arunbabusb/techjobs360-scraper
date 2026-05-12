#!/usr/bin/env python3
"""
Submit recently-published job URLs to Google Indexing API.

Usage:
    python submit_new_jobs.py --hours 7 --credentials service-account.json
"""

import os
import sys
import json
import time
import argparse
import requests
from datetime import datetime, timezone, timedelta

WP_URL          = os.environ.get("WP_URL", "").rstrip("/")
WP_USERNAME     = os.environ.get("WP_USERNAME", "")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD", "")

GOOGLE_INDEXING_API = "https://indexing.googleapis.com/v3/urlNotifications:publish"
GOOGLE_TOKEN_URL    = "https://oauth2.googleapis.com/token"

DAILY_QUOTA = 200   # Google's free-tier limit


def get_google_token(credentials_path: str) -> str:
    """Obtain a short-lived OAuth2 access token via JWT service-account flow."""
    import base64, json, time
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.backends import default_backend

    with open(credentials_path) as f:
        sa = json.load(f)

    # Build JWT
    header  = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()).rstrip(b"=")
    now     = int(time.time())
    claims  = {
        "iss":   sa["client_email"],
        "scope": "https://www.googleapis.com/auth/indexing",
        "aud":   GOOGLE_TOKEN_URL,
        "iat":   now,
        "exp":   now + 3600,
    }
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=")
    signing_input = header + b"." + payload

    private_key = serialization.load_pem_private_key(
        sa["private_key"].encode(), password=None, backend=default_backend()
    )
    sig = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    jwt = signing_input + b"." + base64.urlsafe_b64encode(sig).rstrip(b"=")

    resp = requests.post(GOOGLE_TOKEN_URL, data={
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion":  jwt.decode(),
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()["access_token"]


def get_google_token_fallback(credentials_path: str) -> str:
    """Fallback: use google-auth library if cryptography is not available."""
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GoogleRequest

    creds = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=["https://www.googleapis.com/auth/indexing"],
    )
    creds.refresh(GoogleRequest())
    return creds.token


def obtain_token(credentials_path: str) -> str:
    try:
        return get_google_token(credentials_path)
    except Exception:
        return get_google_token_fallback(credentials_path)


def fetch_recent_jobs(hours: int) -> list[dict]:
    """Fetch job_listing posts published in the last N hours."""
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        print("⚠️  WordPress credentials not set — cannot fetch recent jobs.")
        return []

    after = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    jobs  = []
    page  = 1

    while True:
        try:
            resp = requests.get(
                f"{WP_URL}/wp-json/wp/v2/job_listing",
                auth=(WP_USERNAME, WP_APP_PASSWORD),
                params={
                    "status":   "publish",
                    "per_page": 100,
                    "page":     page,
                    "after":    after,
                    "orderby":  "date",
                    "order":    "desc",
                },
                timeout=30,
            )
            if resp.status_code == 400:
                # WP Job Manager may register the CPT differently
                resp = requests.get(
                    f"{WP_URL}/wp-json/wp/v2/posts",
                    auth=(WP_USERNAME, WP_APP_PASSWORD),
                    params={"status": "publish", "per_page": 100, "page": page,
                            "after": after, "orderby": "date", "order": "desc"},
                    timeout=30,
                )
            if resp.status_code != 200:
                print(f"⚠️  WP API returned HTTP {resp.status_code} on page {page}")
                break

            batch = resp.json()
            if not batch:
                break
            jobs.extend(batch)

            total_pages = int(resp.headers.get("X-WP-TotalPages", 1))
            if page >= total_pages:
                break
            page += 1
            time.sleep(0.3)

        except Exception as e:
            print(f"❌ Error fetching jobs: {e}")
            break

    return jobs


def submit_urls(urls: list[str], token: str) -> tuple[int, int]:
    ok = ko = 0
    for i, url in enumerate(urls[:DAILY_QUOTA], 1):
        try:
            resp = requests.post(
                GOOGLE_INDEXING_API,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type":  "application/json",
                },
                json={"url": url, "type": "URL_UPDATED"},
                timeout=15,
            )
            if resp.status_code == 200:
                print(f"  [{i}] ✅ {url}")
                ok += 1
            else:
                print(f"  [{i}] ⚠️  HTTP {resp.status_code}: {resp.text[:120]}")
                ko += 1
        except Exception as e:
            print(f"  [{i}] ❌ {e}")
            ko += 1

        time.sleep(0.4)  # stay well within rate limits

    if len(urls) > DAILY_QUOTA:
        print(f"\n⚠️  Only {DAILY_QUOTA}/{len(urls)} URLs submitted (daily quota). Remainder will be picked up in the next run.")

    return ok, ko


def main():
    parser = argparse.ArgumentParser(description="Submit recent job URLs to Google Indexing API")
    parser.add_argument("--hours",       type=int, default=7,                    help="Look back N hours for new jobs (default: 7)")
    parser.add_argument("--credentials", default="service-account.json",         help="Path to Google service account JSON")
    parser.add_argument("--dry-run",     action="store_true",                    help="Show URLs without submitting")
    args = parser.parse_args()

    print("=" * 60)
    print("  GOOGLE INDEXING API — submit recent jobs")
    print("=" * 60)

    if not os.path.exists(args.credentials):
        print(f"ℹ️  Credentials file '{args.credentials}' not found — skipping.")
        sys.exit(0)

    print(f"\n📥 Fetching jobs published in the last {args.hours} hours...")
    jobs = fetch_recent_jobs(args.hours)
    print(f"   Found {len(jobs)} recent jobs\n")

    if not jobs:
        print("✅ Nothing to submit.")
        sys.exit(0)

    urls = [j.get("link") or j.get("guid", {}).get("rendered", "") for j in jobs]
    urls = [u for u in urls if u.startswith("http")]

    if args.dry_run:
        print("🔍 DRY RUN — URLs that would be submitted:")
        for u in urls:
            print(f"  {u}")
        sys.exit(0)

    print(f"🔐 Loading Google credentials from {args.credentials}...")
    try:
        token = obtain_token(args.credentials)
        print("✅ Token obtained\n")
    except Exception as e:
        print(f"❌ Could not obtain Google token: {e}")
        print("\nMake sure:\n"
              "1. The Indexing API is enabled in Google Cloud Console\n"
              "2. The service account email is added to Search Console (Owner)\n"
              "3. The JSON file is valid")
        sys.exit(1)

    print(f"📤 Submitting {min(len(urls), DAILY_QUOTA)} URLs to Google...\n")
    ok, ko = submit_urls(urls, token)

    print(f"\n{'=' * 60}")
    print(f"✅ Success: {ok}  |  ❌ Failed: {ko}")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()
