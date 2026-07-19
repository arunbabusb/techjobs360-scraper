#!/usr/bin/env python3
"""Search Console audit for techjobs360.com.

Uses the SAME service account the scraper already uses for the Google
Indexing API (secret GOOGLE_CREDENTIALS_JSON). The Indexing API only accepts
submissions from a verified property owner, so that service account is an
owner in Search Console — which also grants it Search Console API access.

What it reports (written to gsc_report.md and stdout):
  1. Property discovery (sites.list) — which GSC property the SA can see.
  2. Search analytics: last 28 days by day, last-7 vs previous-7 totals, top
     pages and top queries — puts real numbers on "traffic dropped".
  3. Sitemaps: every submitted sitemap with its errors/warnings counts.
  4. URL Inspection (index status) for key pages (home, /jobs/, about,
     contact) plus the N most recent job listings — coverage state, verdict,
     robots state, last crawl, canonical mismatches.

Exit codes: 0 = report produced (even if it contains findings);
            1 = could not authenticate / no property visible.

Env: GOOGLE_CREDENTIALS_JSON (service account JSON), optionally
     WP_URL (defaults to https://www.techjobs360.com) for sampling recent
     job URLs from the public REST API.

Usage: python3 gsc_audit.py [--inspect-jobs 10] [--out gsc_report.md]
"""
import argparse
import json
import os
import sys
from datetime import date, timedelta

import requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account

WP_URL = (os.environ.get("WP_URL") or "https://www.techjobs360.com").rstrip("/")
SITE_HOST = "techjobs360.com"

WEBMASTERS = "https://www.googleapis.com/webmasters/v3"
SEARCHCONSOLE = "https://searchconsole.googleapis.com/v1"


def load_creds_dict(raw: str) -> dict:
    """Parse the service-account secret however it was stored: raw JSON,
    JSON wrapped in quotes, or base64-encoded JSON (this repo's secret is
    NOT raw JSON — every Indexing API submission since the secret was added
    crashed on json.loads at char 0, silently, behind continue-on-error)."""
    candidates = [raw.strip(), raw.strip().strip("'\"")]
    import base64
    for c in list(candidates):
        try:
            candidates.append(base64.b64decode(c, validate=False).decode("utf-8"))
        except Exception:
            pass
    for c in candidates:
        try:
            d = json.loads(c)
            if isinstance(d, dict) and d.get("client_email"):
                return d
        except Exception:
            continue
    raise ValueError(
        "GOOGLE_CREDENTIALS_JSON is neither JSON nor base64-encoded JSON "
        "with a client_email — re-save the secret with the service account "
        "key file's contents.")


def get_session() -> requests.Session:
    creds_json = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if not creds_json:
        print("GOOGLE_CREDENTIALS_JSON not set", file=sys.stderr)
        sys.exit(1)
    creds_dict = load_creds_dict(creds_json)
    print(f"Service account: {creds_dict.get('client_email')}", file=sys.stderr)
    creds = service_account.Credentials.from_service_account_info(
        creds_dict,
        scopes=["https://www.googleapis.com/auth/webmasters"],
    )
    creds.refresh(Request())
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {creds.token}"
    return s


def pick_property(s: requests.Session):
    r = s.get(f"{WEBMASTERS}/sites/", timeout=30)
    r.raise_for_status()
    entries = r.json().get("siteEntry", [])
    matches = [e for e in entries if SITE_HOST in e.get("siteUrl", "")]
    # Prefer the domain property, then any URL-prefix property we're not
    # locked out of.
    matches.sort(key=lambda e: (not e["siteUrl"].startswith("sc-domain:"),
                                e.get("permissionLevel") == "siteUnverifiedUser"))
    return (matches[0] if matches else None), entries


def search_analytics(s: requests.Session, prop: str):
    end = date.today() - timedelta(days=2)   # GSC data lags ~2 days
    start = end - timedelta(days=27)
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(),
            "dimensions": ["date"], "rowLimit": 1000}
    r = s.post(f"{WEBMASTERS}/sites/{requests.utils.quote(prop, safe='')}/searchAnalytics/query",
               json=body, timeout=60)
    r.raise_for_status()
    days = r.json().get("rows", [])

    def top(dim):
        b = {"startDate": (end - timedelta(days=6)).isoformat(),
             "endDate": end.isoformat(), "dimensions": [dim], "rowLimit": 10}
        rr = s.post(f"{WEBMASTERS}/sites/{requests.utils.quote(prop, safe='')}/searchAnalytics/query",
                    json=b, timeout=60)
        return rr.json().get("rows", []) if rr.status_code == 200 else []

    return days, top("page"), top("query")


def sitemaps(s: requests.Session, prop: str):
    r = s.get(f"{WEBMASTERS}/sites/{requests.utils.quote(prop, safe='')}/sitemaps", timeout=30)
    return r.json().get("sitemap", []) if r.status_code == 200 else []


def inspect_url(s: requests.Session, prop: str, url: str):
    r = s.post(f"{SEARCHCONSOLE}/urlInspection/index:inspect",
               json={"inspectionUrl": url, "siteUrl": prop}, timeout=60)
    if r.status_code != 200:
        return {"url": url, "error": f"HTTP {r.status_code}: {r.text[:150]}"}
    res = (r.json().get("inspectionResult") or {}).get("indexStatusResult") or {}
    return {
        "url": url,
        "verdict": res.get("verdict"),
        "coverageState": res.get("coverageState"),
        "robotsTxtState": res.get("robotsTxtState"),
        "indexingState": res.get("indexingState"),
        "lastCrawlTime": res.get("lastCrawlTime"),
        "userCanonical": res.get("userCanonical"),
        "googleCanonical": res.get("googleCanonical"),
    }


def recent_job_urls(n: int):
    try:
        r = requests.get(f"{WP_URL}/wp-json/wp/v2/job-listings",
                         params={"per_page": n, "_fields": "link"},
                         headers={"User-Agent": "Mozilla/5.0 (TJ360 GSC audit)"},
                         timeout=45)
        if r.status_code == 200:
            return [j["link"] for j in r.json() if j.get("link")]
    except Exception as e:
        print(f"Could not sample recent jobs: {e}", file=sys.stderr)
    return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect-jobs", type=int, default=10)
    ap.add_argument("--out", default="gsc_report.md")
    args = ap.parse_args()

    s = get_session()
    prop_entry, all_entries = pick_property(s)
    if not prop_entry:
        print("Service account sees no property for "
              f"{SITE_HOST}. Visible properties: "
              f"{[e.get('siteUrl') for e in all_entries]}", file=sys.stderr)
        print("Fix: Search Console → Settings → Users and permissions → add "
              "the service account email as a user (Full), or verify the "
              "property for it.", file=sys.stderr)
        return 1
    prop = prop_entry["siteUrl"]

    lines = [f"# Search Console audit — {prop}", ""]
    lines.append(f"_Permission: {prop_entry.get('permissionLevel')}_\n")

    # 1. Traffic
    days, top_pages, top_queries = search_analytics(s, prop)
    if days:
        by_date = [(d["keys"][0], d.get("clicks", 0), d.get("impressions", 0)) for d in days]
        last7 = by_date[-7:]
        prev7 = by_date[-14:-7]
        c7, i7 = sum(x[1] for x in last7), sum(x[2] for x in last7)
        cp, ip = sum(x[1] for x in prev7), sum(x[2] for x in prev7)
        lines.append("## Traffic (Google Search)")
        lines.append(f"- Last 7 days: **{c7} clicks / {i7} impressions**")
        lines.append(f"- Previous 7 days: {cp} clicks / {ip} impressions")
        if cp:
            lines.append(f"- Week-over-week clicks: **{(c7 - cp) / cp * 100:+.0f}%**")
        lines.append("\n| date | clicks | impressions |\n|---|---|---|")
        lines += [f"| {d} | {c} | {i} |" for d, c, i in by_date[-14:]]
        lines.append("\n### Top pages (7d)")
        lines += [f"- {r['keys'][0]} — {r.get('clicks',0)} clicks / {r.get('impressions',0)} impr"
                  for r in top_pages]
        lines.append("\n### Top queries (7d)")
        lines += [f"- {r['keys'][0]} — {r.get('clicks',0)} clicks / {r.get('impressions',0)} impr"
                  for r in top_queries]
    else:
        lines.append("## Traffic\nNo search analytics rows returned.")

    # 2. Sitemaps
    lines.append("\n## Sitemaps")
    for sm in sitemaps(s, prop) or []:
        errs = sm.get("errors", 0)
        warns = sm.get("warnings", 0)
        flag = " ⚠️" if (int(errs) or int(warns)) else ""
        lines.append(f"- {sm.get('path')} — errors: {errs}, warnings: {warns}, "
                     f"last downloaded: {sm.get('lastDownloaded', '?')}{flag}")

    # 3. URL inspection
    key_urls = [f"{WP_URL}/", f"{WP_URL}/jobs/", f"{WP_URL}/about/", f"{WP_URL}/contact/"]
    urls = key_urls + recent_job_urls(args.inspect_jobs)
    lines.append("\n## URL inspection")
    problems = 0
    for u in urls:
        info = inspect_url(s, prop, u)
        if info.get("error"):
            lines.append(f"- ❓ {u} — {info['error']}")
            continue
        ok = info.get("verdict") == "PASS"
        canon_mismatch = (info.get("googleCanonical") and info.get("userCanonical")
                          and info["googleCanonical"] != info["userCanonical"])
        mark = "✅" if ok and not canon_mismatch else "❌"
        if mark == "❌":
            problems += 1
        lines.append(f"- {mark} {u}")
        lines.append(f"  - verdict: {info.get('verdict')} | coverage: {info.get('coverageState')} "
                     f"| robots: {info.get('robotsTxtState')} | last crawl: {info.get('lastCrawlTime')}")
        if canon_mismatch:
            lines.append(f"  - ⚠️ canonical mismatch: google={info['googleCanonical']} "
                         f"vs declared={info['userCanonical']}")
    lines.append(f"\n**URLs with problems: {problems}/{len(urls)}**")

    report = "\n".join(lines)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
