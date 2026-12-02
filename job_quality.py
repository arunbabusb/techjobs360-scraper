#!/usr/bin/env python3
"""Job quality on TechJobs360: one rulebook for which jobs belong on the site and
in which category, and real company logos on the job cards.

Arun, 2 Dec 2026: job cards showed dark tiles with a tiny logo, and a "Manager HR,
Manufacturing & Operations" role sat among the engineering jobs. Jobs arrive from
several sources (server job engine, GitHub pipeline, Apify, remote AI platforms),
each with its own filter, so the rulebook here (job_rules.json) is applied on the
site itself to every new job, whatever its source, and once to the whole database.

    python job_quality.py report    # read-only: off-topic jobs, wrong categories, logo coverage, card markup
Env: TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD.
"""
import html
import json
import os
import re
import sys
import time
from collections import Counter

import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) TechJobs360-check/1.0"}
RULES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "job_rules.json")))


def api(method, path, body=None, params=None):
    for attempt in range(3):
        try:
            r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, params=params, headers=UA, timeout=120)
        except requests.RequestException as e:
            if attempt == 2:
                raise
            print(f"  {method} {path}: {type(e).__name__}, retrying")
            time.sleep(20)
            continue
        if r.status_code < 500 or attempt == 2:
            break
        print(f"  {method} {path}: HTTP {r.status_code}, retrying")
        time.sleep(20)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:200]}")
    return r


def all_pages(path, params):
    out, page = [], 1
    while True:
        r = api("GET", path, params=dict(params, per_page=100, page=page))
        out += r.json()
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            return out
        page += 1
        time.sleep(1.5)   # the host is small; go gently


def norm(title):
    t = html.unescape(title or "").lower()
    return " " + re.sub(r"[^a-z0-9+#]+", " ", t).strip() + " "


def has(t, words):
    return next((w for w in words if f" {w} " in t), None)


def verdict(title, company=""):
    """('keep'|'off', reason, core discipline slug or None)."""
    t = norm(title)
    if company and norm(company).strip() in RULES["platform_companies"]:
        return "keep", "ai platform", None
    role = has(t, RULES["role_nouns"])
    bad = has(t, RULES["off_topic"])
    if bad and not role:
        return "off", bad, None
    if has(t, RULES["software"]):
        return "keep", "", None
    for term_id, words in RULES["core"]:
        if has(t, words):
            return "keep", "", term_id
    return "keep", "", None


def report():
    cats = all_pages("/wp/v2/job-categories", {"_fields": "id,name,slug,parent,count"})
    by_id = {c["id"]: c for c in cats}
    print("Job categories (id slug parent count):")
    for c in sorted(cats, key=lambda c: -c["count"]):
        if c["count"]:
            print(f"  {c['id']:>5} {c['slug']:<34} parent={c['parent']:<5} {c['count']}")
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish", "_fields": "id,date,title,job-categories,featured_media,meta"})
    print(f"\n{len(jobs)} published job listings.")
    off, wrong, companies = [], [], Counter()
    for j in jobs:
        title = html.unescape(j["title"]["rendered"])
        co = ((j.get("meta") or {}).get("_company_name") or "")
        if isinstance(co, list):
            co = co[0] if co else ""
        companies[co] += 1
        v, why, core = verdict(title, co)
        ids = j.get("job-categories", [])
        cs = [by_id.get(i, {}).get("slug", str(i)) for i in ids]
        if v == "off":
            off.append((j["id"], j["date"][:10], title, co, why, cs))
        elif core and core not in ids and "worldwide-remote-jobs" not in cs:
            wrong.append((j["id"], title, cs, by_id.get(core, {}).get("slug", core)))
    print(f"\nOff-topic by the rulebook: {len(off)}  (reason counts: {Counter(x[4] for x in off).most_common(12)})")
    for x in off[:40]:
        print(f"  {x[0]} {x[1]} | {x[2][:70]} | {x[3][:25]} | {x[4]} | {x[5]}")
    print(f"\nCore roles not in their discipline category: {len(wrong)}  (by target: {Counter(x[3] for x in wrong).most_common()})")
    for x in wrong[:25]:
        print(f"  {x[0]} | {x[1][:70]} | now {x[2]} -> {x[3]}")
    logos = all_pages("/wp/v2/media", {"search": "tj360-logo", "_fields": "slug"})
    have = {m["slug"].replace("tj360-logo-", "") for m in logos if m["slug"].startswith("tj360-logo-")}
    key = lambda c: re.sub(r"[^a-z0-9]+", "", html.unescape(c).lower())
    missing = [(c, n) for c, n in companies.most_common() if c and key(c) not in have]
    covered = sum(n for c, n in companies.items() if c and key(c) in have)
    print(f"\nReal logos: {len(have)} companies have one; jobs covered {covered}/{len(jobs)}.")
    print("Companies without a real logo, most jobs first:")
    print("  " + "; ".join(f"{c} ({n})" for c, n in missing[:60]))
    for path in ("/jobs/", "/"):
        h = requests.get(f"{WP}{path}?v={int(time.time())}", headers=UA, timeout=90).text
        i = h.find("company_logo")
        print(f"\nCard markup on {path} (first company_logo at {i}):")
        print(re.sub(r"\s+", " ", h[max(i - 700, 0):i + 500]) if i > 0 else "(none)")
    os.makedirs("stats", exist_ok=True)
    json.dump({"off_topic": off, "wrong_category": wrong, "missing_logos": missing[:300]},
              open("stats/job_quality.json", "w"), indent=1)


if __name__ == "__main__":
    {"report": report}[sys.argv[1] if len(sys.argv) > 1 else "report"]()
