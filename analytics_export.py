"""Weekly Search Console + Analytics (+ AdSense via Analytics) export.

WHY THIS EXISTS
---------------
The Monday growth review needs traffic numbers, and Search Console, Google
Analytics and AdSense all live on the site's Google account, which no
connector reaches. A read-only service account, tj360-reporter in the Google Cloud
project tj360-stats-10180628 (a Restricted user in Search Console and a Viewer
on GA4 property 338943781 ("techjobs360 - GA4", G-9MJ0ER1DPK, account "arun babu")), lets this run in GitHub Actions and commit:

    stats/gsc.json   clicks, impressions, CTR, position: daily for 28 days,
                     top queries and pages, Google for Jobs appearances,
                     sitemap status
    stats/ga.json    users, sessions, page views per day, sessions by channel,
                     and AdSense earnings when AdSense is linked to GA4

GitHub signs in keylessly (Workload Identity Federation, limited to
arunbabusb/techjobs360-scraper) and passes a short-lived token in
GOOGLE_ACCESS_TOKEN; GOOGLE_SA_JSON is only a fallback. Read-only. Without
either it logs "not connected" and writes nothing.

    python analytics_export.py
"""

import json
import os
import sys
import urllib.parse
from datetime import date, timedelta

import requests

GSC_PATH = "stats/gsc.json"
GA_PATH = "stats/ga.json"
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly",
          "https://www.googleapis.com/auth/analytics.readonly"]


def log(msg):
    print(msg, flush=True)


def _token():
    # Preferred: a short-lived token from GitHub's keyless login to Google
    # (google-github-actions/auth with Workload Identity Federation). No key
    # exists anywhere; only this repository can obtain it.
    token = os.getenv("GOOGLE_ACCESS_TOKEN", "").strip()
    if token:
        return token
    raw = os.getenv("GOOGLE_SA_JSON", "").strip()
    if not raw:
        return None
    from google.oauth2 import service_account
    import google.auth.transport.requests
    creds = service_account.Credentials.from_service_account_info(json.loads(raw), scopes=SCOPES)
    creds.refresh(google.auth.transport.requests.Request())
    return creds.token


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}")


# ------------------------------------------------------------ Search Console --


def _sitemap_sample(n):
    """An even sample of n URLs across every sitemap in the Rank Math index (public URLs only)."""
    import re as _re
    base = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
    ua = {"User-Agent": "Mozilla/5.0 (compatible; tj360-reporter)"}
    import time as _t
    t0 = _t.time()
    idx = requests.get(base + "/sitemap_index.xml", headers=ua, timeout=20).text
    groups = {}
    for loc in _re.findall(r"<loc>\s*(.*?)\s*</loc>", idx):
        if _t.time() - t0 > 180:   # never let sitemap fetching eat the run
            break
        for _ in range(2):
            try:
                body = requests.get(loc, headers=ua, timeout=20)
                if body.status_code == 200:
                    kind = _re.sub(r"\d*\.xml$", "", loc.rsplit("/", 1)[-1])
                    groups.setdefault(kind, []).extend(_re.findall(r"<loc>\s*(.*?)\s*</loc>", body.text))
                    break
            except Exception:
                pass
    # Job pages get most of the sample; every other kind at least a few.
    out, kinds = [], sorted(groups)
    quota = {k: (int(n * 0.6) if k.startswith("job_listing-") else max(5, int(n * 0.4 / max(1, len(kinds) - 1)))) for k in kinds}
    for k in kinds:
        urls = groups[k]
        step = max(1, len(urls) // max(1, quota[k]))
        out += [(k, u) for u in urls[::step][:quota[k]]]
    return out, {k: len(v) for k, v in groups.items()}


def gsc_coverage(h, site, n):
    """Search Console's Pages report, rebuilt from URL Inspection on a sample of n sitemap URLs.
    Saves counts per coverage state, per sitemap kind, and example URLs for each problem state."""
    import time as _t
    t0 = _t.time()
    sample, sizes = _sitemap_sample(n)
    log(f"Coverage sample: {len(sample)} URLs from {sizes} in {int(_t.time() - t0)} s")
    rows = []
    for kind, u in sample:
        if _t.time() - t0 > 600:   # 10-minute cap; report what we have
            log("Coverage sample: time cap reached")
            break
        try:
            r = requests.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", headers=h,
                              json={"inspectionUrl": u, "siteUrl": site}, timeout=20)
        except Exception as e:
            rows.append({"kind": kind, "url": u, "coverage": f"error {type(e).__name__}"})
            continue
        if r.status_code != 200:
            rows.append({"kind": kind, "url": u, "coverage": f"error HTTP {r.status_code}"})
            if r.status_code in (401, 403, 429):
                break
            continue
        ir = r.json().get("inspectionResult", {})
        ix = ir.get("indexStatusResult", {})
        rich = ir.get("richResultsResult", {})
        rows.append({"kind": kind, "url": u, "coverage": ix.get("coverageState"), "verdict": ix.get("verdict"),
                     "fetch": ix.get("pageFetchState"), "robots": ix.get("robotsTxtState"),
                     "last_crawl": ix.get("lastCrawlTime"), "google_canonical": ix.get("googleCanonical"),
                     "user_canonical": ix.get("userCanonical"), "sitemaps": ix.get("sitemap"),
                     "referring": (ix.get("referringUrls") or [])[:3],
                     "rich": rich.get("verdict"),
                     "rich_issues": sorted({i.get("issueMessage") for d in rich.get("detectedItems", []) for it in d.get("items", []) for i in it.get("issues", [])})})
    by_state, by_kind = {}, {}
    for x in rows:
        by_state[x["coverage"]] = by_state.get(x["coverage"], 0) + 1
        by_kind.setdefault(x["kind"], {}).setdefault(x["coverage"], 0)
        by_kind[x["kind"]][x["coverage"]] += 1
    issues = {}
    for x in rows:
        for i in x.get("rich_issues") or []:
            issues[i] = issues.get(i, 0) + 1
    from datetime import datetime, timezone
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "site": site,
           "sitemap_sizes": sizes, "inspected": len(rows), "by_state": by_state, "by_kind": by_kind,
           "rich_result_issues": issues, "pages": rows}
    _write(os.path.join("stats", "gsc_coverage.json"), out)
    log(f"Coverage sample: {len(rows)} URLs: {by_state}")


def _inspect_job_urls(h, site, n_new=10, n_old=10):
    """Does Google know our job pages? URL Inspection (read-only) on the newest India listings and on the
    first job pages sent to the Indexing API (mid Nov). Quota is 2,000 a day; this uses 20."""
    urls = []
    try:
        jobs = json.load(open(os.path.join("stats", "new_jobs.json"), encoding="utf-8")).get("jobs", [])
        urls += [j["link"] for j in jobs if "Worldwide Remote Jobs" not in (j.get("categories") or [])][:n_new]
    except Exception:
        pass
    try:
        sent = json.load(open(os.path.join("stats", "indexing_state.json"), encoding="utf-8"))
        urls += [u for u, kind in sent.items() if kind == "URL_UPDATED" and u not in urls][:n_old]
    except Exception:
        pass
    res = []
    for u in urls:
        r = requests.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", headers=h,
                          json={"inspectionUrl": u, "siteUrl": site}, timeout=60)
        if r.status_code != 200:
            res.append({"url": u, "error": f"HTTP {r.status_code}: {r.text[:160]}"})
            if r.status_code in (401, 403, 429):
                break
            continue
        ir = r.json().get("inspectionResult", {})
        ix = ir.get("indexStatusResult", {})
        rich = ir.get("richResultsResult", {})
        res.append({"url": u, "verdict": ix.get("verdict"), "coverage": ix.get("coverageState"),
                    "indexing": ix.get("indexingState"), "robots": ix.get("robotsTxtState"),
                    "fetch": ix.get("pageFetchState"), "last_crawl": ix.get("lastCrawlTime"),
                    "google_canonical": ix.get("googleCanonical"), "user_canonical": ix.get("userCanonical"),
                    "rich_results": rich.get("verdict"),
                    "rich_items": [{"type": d.get("richResultType"),
                                    "issues": [i.get("issueMessage") for it in d.get("items", []) for i in it.get("issues", [])][:5]}
                                   for d in rich.get("detectedItems", [])]})
    summary = {}
    for x in res:
        k = x.get("coverage") or x.get("error", "error")[:40]
        summary[k] = summary.get(k, 0) + 1
    log(f"URL inspection: {len(res)} job pages: {summary}")
    return {"checked": len(res), "summary": summary, "pages": res}



def giapi_metadata(token):
    """Read-only: did Google receive Indexing API notices for pages the site's plugin sent?
    urlNotifications/metadata shows the latest notice Google got for a URL from ANY robot of the property."""
    import re as _re
    urls = []
    try:
        rec = json.load(open(os.path.join("stats", "indexing_check.json"), encoding="utf-8"))
        txt = ((rec.get("instant_indexing") or {}).get("recent") or {}).get("giapi_auto_submissions") or ""
        urls += [u.replace("\\/", "/") for u in _re.findall(r'"url":"(.*?)"', txt)]
    except Exception:
        pass
    try:
        jobs = json.load(open(os.path.join("stats", "new_jobs.json"), encoding="utf-8")).get("jobs", [])
        urls += [j["link"] for j in jobs[:6]]
    except Exception:
        pass
    try:
        sent = json.load(open(os.path.join("stats", "indexing_state.json"), encoding="utf-8"))
        items = [u for u, k in sent.items() if k == "URL_UPDATED"]
        # oldest 6 and newest 10: the newest were sent hours ago, so a missing notice there is real
        urls += items[:6] + items[-10:]
    except Exception:
        pass
    h = {"Authorization": f"Bearer {token}"}
    res = []
    for u in dict.fromkeys(urls):
        r = requests.get("https://indexing.googleapis.com/v3/urlNotifications/metadata", headers=h,
                         params={"url": u}, timeout=30)
        body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        res.append({"url": u, "status": r.status_code,
                    "latest_update": (body.get("latestUpdate") or {}).get("notifyTime"),
                    "latest_remove": (body.get("latestRemove") or {}).get("notifyTime"),
                    "error": (body.get("error") or {}).get("message")})
    _write(os.path.join("stats", "giapi_metadata.json"), res)
    log(f"Indexing API metadata: {[(x['status'], x['latest_update']) for x in res]}")

def export_gsc(token):
    h = {"Authorization": f"Bearer {token}"}
    sites = requests.get("https://www.googleapis.com/webmasters/v3/sites", headers=h, timeout=30).json()
    # Every property this robot can see (e.g. avoltium.in too), so a missing grant is visible.
    _write(os.path.join("stats", "gsc_sites.json"), sites.get("siteEntry", []))
    entries = [s for s in sites.get("siteEntry", []) if "techjobs360" in s.get("siteUrl", "")]
    if not entries:
        log("Search Console: the service account has no techjobs360 property yet (add it as a user).")
        return
    # Prefer the domain property, which covers www and non-www.
    site = sorted(entries, key=lambda s: (not s["siteUrl"].startswith("sc-domain:"), s["siteUrl"]))[0]["siteUrl"]
    base = f"https://www.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(site, safe='')}"
    end = date.today() - timedelta(days=3)          # Search Console data lags ~2-3 days
    start = end - timedelta(days=27)

    def query(dims, limit=1000, **extra):
        body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": dims, "rowLimit": limit}
        body.update(extra)
        r = requests.post(f"{base}/searchAnalytics/query", headers=h, json=body, timeout=60)
        r.raise_for_status()
        return r.json().get("rows", [])

    def rows(raw, key):
        return [{key: r["keys"][0], "clicks": r["clicks"], "impressions": r["impressions"],
                 "ctr": round(r["ctr"], 4), "position": round(r["position"], 1)} for r in raw]

    daily = rows(query(["date"]), "date")
    total_clicks = sum(r["clicks"] for r in daily)
    total_impr = sum(r["impressions"] for r in daily)
    out = {
        "site": site, "start": start.isoformat(), "end": end.isoformat(),
        # siteOwner is needed for the Indexing API; siteRestrictedUser/siteFullUser are not enough.
        "permissions": {e["siteUrl"]: e.get("permissionLevel") for e in entries},
        "totals": {"clicks": total_clicks, "impressions": total_impr,
                   "ctr": round(total_clicks / total_impr, 4) if total_impr else 0},
        "daily": daily,
        "top_queries": rows(query(["query"], 15), "query"),
        "top_pages": rows(query(["page"], 15), "page"),
    }
    try:  # Google for Jobs shows up as JOB_LISTING / JOB_DETAILS search appearances
        out["search_appearance"] = rows(query(["searchAppearance"], 50), "appearance")
    except requests.HTTPError as e:
        out["search_appearance"] = f"unavailable ({e.response.status_code})"
    try:
        sm = requests.get(f"{base}/sitemaps", headers=h, timeout=30).json().get("sitemap", [])
        out["sitemaps"] = [{"path": s.get("path"), "last_downloaded": s.get("lastDownloaded"),
                            "errors": s.get("errors"), "warnings": s.get("warnings"),
                            "submitted": sum(int(c.get("submitted", 0)) for c in s.get("contents", [])),
                            "indexed": sum(int(c.get("indexed", 0)) for c in s.get("contents", []))} for s in sm]
    except Exception as e:  # report, don't fail the export
        out["sitemaps"] = f"unavailable ({str(e)[:80]})"
    n_cov = int(os.getenv("GSC_INSPECT_N") or 0)
    if n_cov:
        try:
            gsc_coverage(h, site, n_cov)
        except Exception as e:  # report, don't fail the export
            log(f"Coverage sample failed: {e}")
    try:
        out["url_inspection"] = _inspect_job_urls(h, site)
    except Exception as e:  # report, don't fail the export
        out["url_inspection"] = f"unavailable ({str(e)[:120]})"
    _write(GSC_PATH, out)
    log(f"Search Console {site}: {total_clicks} clicks, {total_impr} impressions, {start}..{end}")


# ---------------------------------------------------------------- Analytics --

def export_ga(token):
    prop = os.getenv("GA4_PROPERTY_ID", "").strip()
    if not prop:
        log("Analytics: GA4_PROPERTY_ID variable not set.")
        return
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport"
    h = {"Authorization": f"Bearer {token}"}
    rng = [{"startDate": "28daysAgo", "endDate": "yesterday"}]

    def report(dims, metrics, limit=100):
        r = requests.post(url, headers=h, timeout=60, json={
            "dateRanges": rng, "dimensions": [{"name": d} for d in dims],
            "metrics": [{"name": m} for m in metrics], "limit": limit})
        r.raise_for_status()
        data = r.json()
        names = [d["name"] for d in data.get("dimensionHeaders", [])] + [m["name"] for m in data.get("metricHeaders", [])]
        return [dict(zip(names, [v["value"] for v in row.get("dimensionValues", [])] +
                         [float(v["value"]) for v in row.get("metricValues", [])])) for row in data.get("rows", [])]

    out = {"property": prop,
           "daily": sorted(report(["date"], ["activeUsers", "sessions", "screenPageViews"]), key=lambda r: r["date"]),
           "channels": report(["sessionDefaultChannelGroup"], ["sessions"], 20)}
    # Last 7 days by where and how visits arrive: tells real readers from bot traffic
    # (bots: one country/city, one browser, ~0 engagement, 1 page a visit).
    try:
        rng7 = [{"startDate": "7daysAgo", "endDate": "yesterday"}]

        def report7(dims, limit=15):
            r = requests.post(url, headers=h, timeout=60, json={
                "dateRanges": rng7, "dimensions": [{"name": d} for d in dims],
                "metrics": [{"name": m} for m in ("sessions", "engagedSessions", "averageSessionDuration", "screenPageViews")],
                "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}], "limit": limit})
            r.raise_for_status()
            data = r.json()
            names = [d["name"] for d in data.get("dimensionHeaders", [])] + [m["name"] for m in data.get("metricHeaders", [])]
            return [dict(zip(names, [v["value"] for v in row.get("dimensionValues", [])] +
                             [round(float(v["value"]), 1) for v in row.get("metricValues", [])])) for row in data.get("rows", [])]

        out["breakdown_7d"] = {
            "country": report7(["country"]),
            "city": report7(["country", "city"]),
            "device": report7(["deviceCategory", "operatingSystem", "browser"]),
            "source": report7(["sessionSource", "sessionMedium"]),
            "landing": report7(["landingPagePlusQueryString"], 20),
            "by_day_country": report7(["date", "country"], 40),
        }
    except Exception as e:
        out["breakdown_7d"] = f"unavailable: {str(e)[:200]}"
    try:
        out["adsense_daily"] = sorted(report(["date"], ["totalAdRevenue", "publisherAdImpressions", "publisherAdClicks"]),
                                      key=lambda r: r["date"])
        out["adsense_total_revenue"] = round(sum(r["totalAdRevenue"] for r in out["adsense_daily"]), 2)
    except requests.HTTPError as e:
        out["adsense_daily"] = f"unavailable ({e.response.status_code}): link AdSense in GA4 Admin > Product links"
    _write(GA_PATH, out)
    log(f"Analytics {prop}: {sum(r['sessions'] for r in out['daily']):.0f} sessions in 28 days")


def main():
    token = _token()
    if not token:
        log("GOOGLE_SA_JSON not set: Search Console / Analytics not connected yet.")
        return 0
    failed = False
    if os.getenv("GIAPI_METADATA"):
        try:
            giapi_metadata(token)
        except Exception as e:
            log(f"Indexing API metadata: {e}")
    for name, fn in (("Search Console", export_gsc), ("Analytics", export_ga)):
        try:
            fn(token)
        except requests.HTTPError as e:
            failed = True
            log(f"{name}: HTTP {e.response.status_code}: {e.response.text[:300]}")
        except Exception as e:
            failed = True
            log(f"{name}: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
