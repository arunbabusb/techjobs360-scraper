#!/usr/bin/env python3
"""
PageSpeed Insights checker for TechJobs360.

Runs Google's PageSpeed Insights (the same engine as https://pagespeed.web.dev/)
against the live site for BOTH mobile and desktop and prints the Performance
score plus the Core Web Vitals and the biggest opportunities. Use it to measure
before vs after the speed optimization.

Why this script exists: the site sits behind QUIC.cloud, which blocks automated
requests from data-center IPs, so you usually can't curl it from CI. PageSpeed
Insights runs from Google's own servers, so it can always reach the site.

USAGE
    # One-off, no key (works from a normal IP but is heavily rate-limited):
    python pagespeed_check.py

    # Recommended — get a free key at:
    #   https://developers.google.com/speed/docs/insights/v5/get-started
    PAGESPEED_API_KEY=xxxx python pagespeed_check.py

    # Custom URLs and a pass/fail threshold (exit 1 if any score is below it):
    python pagespeed_check.py --url https://www.techjobs360.com/ \
        --url https://www.techjobs360.com/jobs/ --min-score 90

Exit code is 0 unless --min-score is set and some run scored below it.
"""

import argparse
import os
import sys
import time
import json
import urllib.parse
import urllib.request
import urllib.error

API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
DEFAULT_URLS = ["https://www.techjobs360.com/"]
STRATEGIES = ["mobile", "desktop"]


def run_psi(url: str, strategy: str, api_key: str, retries: int = 3) -> dict:
    """Call the PageSpeed Insights API and return the parsed JSON (or {})."""
    params = {
        "url": url,
        "strategy": strategy,
        "category": "performance",
    }
    if api_key:
        params["key"] = api_key
    query = urllib.parse.urlencode(params)
    full = f"{API}?{query}"

    backoff = 4
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(full, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            # 429 = rate limited (no key / shared IP). Back off and retry.
            if e.code == 429 and attempt < retries:
                print(f"   ! rate limited (429), retrying in {backoff}s ...")
                time.sleep(backoff)
                backoff *= 2
                continue
            print(f"   ! HTTP {e.code}: {body}")
            return {}
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries:
                print(f"   ! network error ({e}), retrying in {backoff}s ...")
                time.sleep(backoff)
                backoff *= 2
                continue
            print(f"   ! gave up: {e}")
            return {}
    return {}


def summarize(data: dict) -> dict:
    """Pull the score, Core Web Vitals and top opportunities out of the response."""
    lh = data.get("lighthouseResult", {})
    cats = lh.get("categories", {})
    audits = lh.get("audits", {})

    score = cats.get("performance", {}).get("score")
    score = round(score * 100) if isinstance(score, (int, float)) else None

    def metric(key: str) -> str:
        return (audits.get(key, {}) or {}).get("displayValue", "—")

    # Opportunities/diagnostics with real savings, biggest first.
    opportunities = []
    for key, audit in audits.items():
        details = audit.get("details", {}) or {}
        saving = details.get("overallSavingsMs")
        a_score = audit.get("score")
        if saving and saving >= 100 and a_score is not None and a_score < 0.9:
            opportunities.append((saving, audit.get("title", key)))
    opportunities.sort(reverse=True)

    return {
        "score": score,
        "lcp": metric("largest-contentful-paint"),
        "cls": metric("cumulative-layout-shift"),
        "tbt": metric("total-blocking-time"),
        "fcp": metric("first-contentful-paint"),
        "si": metric("speed-index"),
        "opportunities": opportunities[:6],
    }


def badge(score) -> str:
    if score is None:
        return "  ? "
    if score >= 90:
        return " ✅ "
    if score >= 50:
        return " ⚠️ "
    return " ❌ "


def main() -> int:
    ap = argparse.ArgumentParser(description="PageSpeed Insights checker for TechJobs360.")
    ap.add_argument("--url", action="append", dest="urls",
                    help="URL to test (repeatable). Default: the homepage.")
    ap.add_argument("--min-score", type=int, default=0,
                    help="If set, exit 1 when any score is below this (e.g. 90).")
    args = ap.parse_args()

    urls = args.urls or DEFAULT_URLS
    api_key = os.environ.get("PAGESPEED_API_KEY", "").strip()
    if not api_key:
        print("NOTE: no PAGESPEED_API_KEY set — using the anonymous quota, which is "
              "tiny and often returns 429. Get a free key for reliable runs:\n"
              "      https://developers.google.com/speed/docs/insights/v5/get-started\n")

    worst = 101
    any_data = False

    for url in urls:
        print(f"\n=== {url} ===")
        for strategy in STRATEGIES:
            print(f"-> {strategy} ...")
            data = run_psi(url, strategy, api_key)
            if not data:
                continue
            any_data = True
            s = summarize(data)
            if s["score"] is not None:
                worst = min(worst, s["score"])
            print(f"{badge(s['score'])}{strategy.upper():7} performance: "
                  f"{s['score'] if s['score'] is not None else '?'}/100")
            print(f"        LCP {s['lcp']:>8} | CLS {s['cls']:>5} | TBT {s['tbt']:>8} "
                  f"| FCP {s['fcp']:>8} | SI {s['si']:>8}")
            if s["opportunities"]:
                print("        Top opportunities:")
                for saving, title in s["opportunities"]:
                    print(f"          • {title}  (~{int(saving)} ms)")

    if not any_data:
        print("\nNo results returned (rate limited or unreachable). "
              "Set PAGESPEED_API_KEY and try again.")
        return 2

    if args.min_score:
        if worst < args.min_score:
            print(f"\n❌ Lowest score {worst} is below the target {args.min_score}.")
            return 1
        print(f"\n✅ All scores meet the target ({args.min_score}+). Lowest was {worst}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
