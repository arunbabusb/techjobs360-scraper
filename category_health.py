"""Category freshness check for TechJobs360 (read-only on the site).

For every job category it finds the newest published listing and how many were
added in the last 14 days. A category whose newest job is older than STALE_DAYS
is "stale". The result is written to data/category_health.json; the job engine
reads it and gives stale categories priority on its next run, and the workflow
runs the engine straight away so they get filled.

Usage: python category_health.py        (needs TECHJOBS_WP_URL / USERNAME / APP_PASSWORD)
"""
import base64
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

WP = (os.getenv("TECHJOBS_WP_URL") or "https://techjobs360.com").rstrip("/")
USER = os.getenv("TECHJOBS_WP_USERNAME") or "admin"
PWD = os.getenv("TECHJOBS_WP_APP_PASSWORD") or ""
STALE_DAYS = int(os.getenv("TJ360_STALE_DAYS", "4"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "category_health.json")
# Core Engineering parent + its disciplines (see techjobs360_pipeline.CORE_ENGINEERING_CATEGORIES)
CORE_IDS = {403, 810, 779, 812, 791, 263}
# public pages whose newest job is checked too (same list as category_patch.py)
PAGES = ["software-engineering", "backend-developer", "frontend-developer", "full-stack-developer",
         "qa-automation-testing", "data-science-ai", "cloud-devops", "android-mobile-developer",
         "product-tech-operations", "mnc-tech-jobs", "bangalore-tech-jobs", "hyderabad-tech-jobs",
         "pune-tech-jobs", "delhi-ncr-tech-jobs", "mumbai-tech-jobs", "remote-tech-jobs",
         "off-campus-drives-2026", "tcs-jobs", "infosys-jobs", "cognizant-jobs", "cisco-jobs"]
SOFTWARE_DOMAINS = {"data-science-ai", "cloud-devops", "qa-automation-testing", "android-mobile-developer",
                    "frontend-developer", "backend-developer", "full-stack-developer", "software-engineering"}


def get(path):
    h = {"User-Agent": "TechJobs360-category-health/1.0",
         "Authorization": "Basic " + base64.b64encode(f"{USER}:{PWD}".encode()).decode()}
    req = urllib.request.Request(f"{WP}/wp-json{path}", headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read()), r.headers.get("X-WP-Total")


def check_pages():
    """The public /category/<slug>/ pages can go stale while the job categories look fresh, so read them too."""
    stale = []
    for slug in PAGES:
        try:
            req = urllib.request.Request(f"{WP}/category/{slug}/?v={int(datetime.now().timestamp())}",
                                         headers={"User-Agent": "TechJobs360-category-health/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                m = re.search(r"(\d+) (m|h|d|w) ago", r.read().decode("utf-8", "replace"))
            days = {"m": 0, "h": 0, "d": 1, "w": 7}[m.group(2)] * int(m.group(1)) if m else None
        except Exception as e:  # one page failing must not stop the report
            days = None
            print(f"page {slug}: {type(e).__name__}")
        if days is None or days >= STALE_DAYS:
            stale.append({"page": f"/category/{slug}/", "newest_days": days})
            print(f"::warning::Public page /category/{slug}/ is stale (newest: {days if days is not None else 'not found'} days)")
        time.sleep(2)
    return stale


def main():
    now = datetime.now(timezone.utc)
    cats, _ = get("/wp/v2/job-categories?per_page=100&_fields=id,name,slug,parent,count")
    since = (now - timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%S")
    rows, stale_domains = [], set()
    for c in cats:
        c["name"] = html.unescape(c["name"])
        known = c["id"] in CORE_IDS or c["slug"] in SOFTWARE_DOMAINS
        if not c.get("count"):
            # Old, never-used categories are not a problem; only the ones the engine feeds are.
            status, newest, age, recent = ("empty" if known else "unused"), None, None, 0
        else:
            try:
                latest, _ = get(f"/wp/v2/job-listings?job-categories={c['id']}&per_page=1&orderby=date&order=desc&_fields=date_gmt")
                newest = latest[0]["date_gmt"] if latest else None
                _, recent = get(f"/wp/v2/job-listings?job-categories={c['id']}&after={since}&per_page=1&_fields=id")
            except Exception as e:  # one category failing must not stop the report
                rows.append({"id": c["id"], "slug": c["slug"], "name": c["name"], "status": f"error: {e}"})
                continue
            recent = int(recent or 0)
            d = datetime.fromisoformat(newest).replace(tzinfo=timezone.utc) if newest else None
            age = (now - d).days if d else None
            status = "stale" if age is None or age >= STALE_DAYS else "fresh"
        rows.append({"id": c["id"], "slug": c["slug"], "name": c["name"], "total": c["count"],
                     "newest": newest, "age_days": age, "added_14d": recent, "status": status})
        if status in ("stale", "empty"):
            if c["id"] in CORE_IDS:
                stale_domains.add("core-engineering")
            elif c["slug"] in SOFTWARE_DOMAINS:
                stale_domains.add(c["slug"])
    rows = [r for r in rows if r["status"] != "unused"]
    rows.sort(key=lambda r: (r["status"] == "fresh", -(r.get("age_days") or 0)))
    report = {"checked": now.isoformat(timespec="seconds"), "stale_after_days": STALE_DAYS,
              "stale_domains": sorted(stale_domains), "categories": rows}
    report["stale_pages"] = check_pages()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, "w"), indent=1)
    print(f"{'category':38} {'total':>6} {'newest(d)':>9} {'14d':>5}  status")
    for r in rows:
        print(f"{r['name'][:38]:38} {r.get('total', ''):>6} {str(r.get('age_days', '')):>9} {r.get('added_14d', ''):>5}  {r['status']}")
    print("\nStale domains the engine will prioritise:", ", ".join(sorted(stale_domains)) or "none")


if __name__ == "__main__":
    main()
