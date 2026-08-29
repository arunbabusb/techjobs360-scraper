#!/usr/bin/env python3
"""
Test script to verify Apify integration is working correctly.

Usage:
    python test_apify_integration.py
    APIFY_TOKEN=your_token python test_apify_integration.py --verbose
"""

import json
import os
import sys


def log(msg, level="INFO"):
    print(f"[{level}] {msg}")


def test_token_present():
    """Check if APIFY_TOKEN is set."""
    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        log("APIFY_TOKEN is not set", "ERROR")
        return False
    log(f"✓ APIFY_TOKEN is set (length: {len(token)})", "OK")
    return True


def test_token_format():
    """Check if token has valid format."""
    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token.startswith("apify_"):
        log("Warning: token should start with 'apify_' (may still work)", "WARN")
        return False
    log("✓ Token format looks valid (starts with 'apify_')", "OK")
    return True


def test_apify_module():
    """Check if apify_source module can be imported."""
    try:
        import apify_source
        log("✓ apify_source module imported successfully", "OK")
        return True
    except ImportError as e:
        log(f"Cannot import apify_source: {e}", "ERROR")
        return False
    except Exception as e:
        log(f"Error importing apify_source: {e}", "ERROR")
        return False


def test_build_input():
    """Test building Apify actor input."""
    try:
        import apify_source

        input_data = apify_source.build_input(limit=10)

        required_fields = [
            "timeRange", "limit", "locationSearch", "ats",
            "aiTaxonomiesPrimaryFilter", "descriptionType",
            "includeCompanyDetails", "removeAgency"
        ]

        missing = [f for f in required_fields if f not in input_data]
        if missing:
            log(f"Missing fields in input: {missing}", "ERROR")
            return False

        log(f"✓ build_input() creates valid actor input", "OK")
        if "--verbose" in sys.argv:
            log(f"  Input: {json.dumps(input_data, indent=2)}", "DEBUG")
        return True
    except Exception as e:
        log(f"Error building input: {e}", "ERROR")
        return False


def test_token_validation():
    """Test connecting to Apify API with token."""
    import urllib.request
    import urllib.error

    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        log("Skipping token validation (APIFY_TOKEN not set)", "SKIP")
        return None

    try:
        url = f"https://api.apify.com/v2/users/me?token={token}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read())

        if data.get("data", {}).get("id"):
            log("✓ Apify API token is valid and authenticated", "OK")
            if "--verbose" in sys.argv:
                user_email = data.get("data", {}).get("email", "unknown")
                log(f"  Authenticated as: {user_email}", "DEBUG")
            return True
        else:
            log("Apify API response unexpected format", "ERROR")
            return False
    except urllib.error.HTTPError as e:
        if e.code == 401:
            log("Apify API: Invalid token (401 Unauthorized)", "ERROR")
        else:
            log(f"Apify API error: HTTP {e.code}", "ERROR")
        return False
    except urllib.error.URLError as e:
        log(f"Network error connecting to Apify API: {e}", "ERROR")
        return False
    except Exception as e:
        log(f"Error validating token: {e}", "ERROR")
        return False


def test_check_credit_balance():
    """Check Apify account credit balance."""
    import urllib.request
    import urllib.error

    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        log("Skipping credit check (APIFY_TOKEN not set)", "SKIP")
        return None

    try:
        url = f"https://api.apify.com/v2/users/me?token={token}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read())

        limit_usd = data.get("data", {}).get("limitedCreditMonthlyUsdLimit", 0)
        used_usd = data.get("data", {}).get("limitedCreditMonthlyUsdUsage", 0)
        remaining = limit_usd - used_usd

        if limit_usd > 0:
            status = "✓" if remaining > 0 else "!"
            log(f"{status} Credit balance: ${remaining:.2f} / ${limit_usd:.2f} (used: ${used_usd:.2f})", "OK")

            # Warn if running low
            if remaining < 2:
                log(f"⚠ Low credit warning: Only ${remaining:.2f} remaining", "WARN")

            return remaining > 0
        else:
            log("No monthly credit limit set (on-demand billing)", "OK")
            return True
    except Exception as e:
        log(f"Could not check credit balance: {e}", "WARN")
        return None


def test_fetch_jobs_dry_run():
    """Test fetching jobs without actually running the actor."""
    try:
        import apify_source

        token = os.getenv("APIFY_TOKEN", "").strip()
        if not token:
            log("Skipping job fetch test (APIFY_TOKEN not set)", "SKIP")
            return None

        log("Testing fetch_jobs() with limit=1 (dry-run mode)...", "INFO")
        jobs = apify_source.fetch_jobs(limit=1)

        if isinstance(jobs, list):
            log(f"✓ fetch_jobs() returned {len(jobs)} job(s)", "OK")
            if jobs and "--verbose" in sys.argv:
                log(f"  Sample job: {json.dumps(jobs[0], indent=2)[:200]}...", "DEBUG")
            return len(jobs) > 0
        else:
            log(f"fetch_jobs() returned unexpected type: {type(jobs)}", "ERROR")
            return False
    except Exception as e:
        log(f"Error fetching jobs: {e}", "ERROR")
        return False


def test_cost_estimation():
    """Estimate cost for different job volumes."""
    try:
        jobs_per_run = 35
        cost_per_job = 0.012
        estimated_cost = jobs_per_run * cost_per_job

        log(f"✓ Cost estimation for {jobs_per_run} jobs:", "OK")
        log(f"  Per run: ${estimated_cost:.2f}", "INFO")
        log(f"  Daily (30 runs/month): ${estimated_cost * 30:.2f}/month", "INFO")
        log(f"  Weekly (4 runs/month): ${estimated_cost * 4:.2f}/month", "INFO")

        return True
    except Exception as e:
        log(f"Error estimating cost: {e}", "ERROR")
        return False


def test_environment():
    """Check WordPress environment variables."""
    required_vars = [
        "TECHJOBS_WP_URL",
        "TECHJOBS_WP_USERNAME",
        "TECHJOBS_WP_APP_PASSWORD"
    ]

    missing = [v for v in required_vars if not os.getenv(v)]
    if missing:
        log(f"WordPress secrets not set: {', '.join(missing)} (required for publishing)", "WARN")
        return False
    else:
        log("✓ All WordPress secrets are set", "OK")
        return True


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("TechJobs360 — Apify Integration Test")
    print("=" * 60 + "\n")

    results = {}

    # Core tests
    print("📋 Core Tests")
    print("-" * 60)
    results["Token Present"] = test_token_present()
    results["Token Format"] = test_token_format()
    results["Module Import"] = test_apify_module()
    results["Build Input"] = test_build_input()

    # API tests
    print("\n🔌 API Tests")
    print("-" * 60)
    token_valid = test_token_validation()
    if token_valid is not None:
        results["Token Validation"] = token_valid

    balance = test_check_credit_balance()
    if balance is not None:
        results["Credit Balance"] = balance

    # Feature tests
    print("\n⚙️  Feature Tests")
    print("-" * 60)
    jobs = test_fetch_jobs_dry_run()
    if jobs is not None:
        results["Fetch Jobs"] = jobs

    results["Cost Estimation"] = test_cost_estimation()

    # Environment tests
    print("\n🌍 Environment Tests")
    print("-" * 60)
    results["WordPress Config"] = test_environment()

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)
    total = len(results)

    for test_name, result in results.items():
        status = "✓ PASS" if result is True else "✗ FAIL" if result is False else "⊘ SKIP"
        print(f"{status:8} {test_name}")

    print("-" * 60)
    print(f"Results: {passed} passed, {failed} failed, {skipped} skipped (total: {total})")

    if failed == 0:
        print("\n✅ All tests passed! Apify integration is ready.")
        return 0
    elif failed > 0 and "--verbose" not in sys.argv:
        print("\n⚠️  Some tests failed. Run with --verbose for details.")
        return 1
    else:
        print("\n❌ Some tests failed. See details above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
