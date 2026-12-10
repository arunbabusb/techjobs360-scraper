"""
Worldwide Tech Jobs: every location, including on-site and hybrid abroad.

The main pipeline keeps only India and remote roles. This lane reads the public
job boards of the companies in world_companies.json (AI-for-R&D startups to
begin with) and lists their technical roles wherever they are, under the
"Worldwide Tech Jobs" job category. Apply goes straight to the employer; there
are no referral links. Roles a company closes are drafted.

No AI tokens are used. Dry run by default.

    python world_jobs.py                  # what would change
    python world_jobs.py --apply          # do it (default 10 new roles a run)
"""

import argparse
import html
import json
import re
import time
import urllib.error
from datetime import datetime, timedelta, timezone

from ats_scraper import ATS_ADAPTERS
from company_logos import _req
from job_listing_publisher import TAX_CATEGORY
from remote_ai_jobs import clean_html, interleave, md_to_html
from techjobs360_pipeline import attach_featured_card, log, submit_to_indexnow

COMPANIES = "world_companies.json"
LEDGER = "world_jobs_ledger.json"
CATEGORY = ("Worldwide Tech Jobs", "worldwide-tech-jobs")
NON_TECH = re.compile(r"(?i)recruit|talent|sales|marketing|account (?:executive|manager)|business development|"
                      r"customer success|revenue|finance|fp&a|account(?:ant|ing)|counsel|legal|\bhr\b|people|"
                      r"workplace|communications|office manager|general (?:interest|application)")


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jobs_from(company, rows):
    out = []
    for r in rows:
        title = re.sub(r"\s+", " ", r.get("title") or "").strip()
        url = (r.get("apply_url") or "").strip()
        if not title or not url.startswith("http") or NON_TECH.search(title):
            continue
        desc = r.get("description") or ""
        out.append({"key": url, "company": company, "title": title, "url": url,
                    "location": (r.get("location") or "").strip() or "Location on employer's page",
                    "remote": r.get("work_mode") == "Remote" or "remote" in (r.get("location") or "").lower(),
                    "posted": (r.get("posted_date") or "")[:10],
                    "body": clean_html(desc) if "<" in desc else md_to_html(desc)})
    return sorted(out, key=lambda j: j["posted"], reverse=True)


def content(j):
    c, loc = html.escape(j["company"]), html.escape(j["location"])
    return "\n".join([
        f"<p><strong>{c}</strong> is hiring for this role. Location: {loc}. "
        "Check the employer's page for visa and work-authorisation rules before applying.</p>",
        j["body"] or f"<p>The full description is on {c}'s careers page.</p>",
        f'<p><a href="{html.escape(j["url"])}" target="_blank" rel="nofollow noopener">Apply on {c} &rarr;</a></p>',
    ])


def category_id():
    name, slug = CATEGORY
    found = _req("GET", f"/wp/v2/{TAX_CATEGORY}?slug={slug}") or []
    return found[0]["id"] if found else _req("POST", f"/wp/v2/{TAX_CATEGORY}", {"name": name, "slug": slug})["id"]


def publish(j, cat):
    media = attach_featured_card(None, j["company"], j["title"])
    made = _req("POST", "/wp/v2/job-listings", {
        "title": f"{j['title']} at {j['company']}", "content": content(j), "status": "publish",
        "featured_media": media or 0, TAX_CATEGORY: [cat],
        "meta": {"_company_name": j["company"], "_job_location": j["location"], "_application": j["url"],
                 "_remote_position": 1 if j["remote"] else 0, "_filled": 0,
                 "_job_expires": (datetime.now(timezone.utc) + timedelta(days=45)).strftime("%Y-%m-%d")},
    })
    submit_to_indexnow(made.get("link"))
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()

    ledger = load(LEDGER, {})
    queues = []
    for c in load(COMPANIES, []):
        rows = ATS_ADAPTERS[c["ats"]](c["token"])
        if rows is None:
            log(f"{c['name']}: board not read; its pages are left as they are.")
            continue
        jobs = jobs_from(c["name"], rows)
        open_urls = {(r.get("apply_url") or "").strip() for r in rows}
        new = [j for j in jobs if j["key"] not in ledger]
        log(f"{c['name']}: {len(rows)} open, {len(jobs)} technical, {len(new)} new.")
        queues.append(new)
        # An empty board is treated as a bad read: nothing is taken down.
        for url, e in ledger.items():
            if open_urls and e["company"] == c["name"] and e["status"] == "live" and url not in open_urls:
                log(f"  closed: {e['title']}")
                if args.apply:
                    try:
                        _req("POST", f"/wp/v2/job-listings/{e['id']}", {"status": "draft"})
                        e["status"] = "retired"
                    except urllib.error.HTTPError as err:
                        log(f"  [FAIL] HTTP {err.code}")

    batch = interleave(*queues)[:args.limit]
    cat = category_id() if args.apply and batch else None
    for j in batch:
        if not args.apply:
            log(f"[DRY] {j['company']:18} {j['title'][:60]:60} {j['location'][:40]}")
            continue
        try:
            made = publish(j, cat)
        except (urllib.error.URLError, OSError) as e:
            log(f"[FAIL] {j['title']}: {e}")
            continue
        ledger[j["key"]] = {"id": made["id"], "company": j["company"], "title": j["title"], "status": "live"}
        log(f"published {j['company']}: {j['title']} -> {made.get('link')}")
        with open(LEDGER, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=1)
        time.sleep(3)  # shared host: go gently

    if args.apply:
        with open(LEDGER, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=1)
    else:
        log("[DRY RUN] Nothing written. Re-run with --apply.")


if __name__ == "__main__":
    main()
