"""Rebuild job pages that still carry the pre-18-Oct "masterclass" template.

The old template (replaced in PR #267) printed "Official 2026 Recruitment
Notice", a "4-Stage Interview Preparation Blueprint for <company>" and other
unchecked claims, and cut the employer's description to 800 characters. New
pages already use the honest layout in deep_job_masterclass_engine.py; this
script moves old pages onto it in small batches (Arun approved, 20 Oct 2026).

What a rebuilt page keeps: title, company, location, apply link, the employer's
description excerpt the old page showed, and a disclosed salary if one exists.
Everything else comes from the current template.

Safety:
  * Dry run by default; --apply writes.
  * --limit caps pages per run (default 100), oldest-changed first.
  * Only pages whose content contains an old-template marker are touched.
  * stats/rebuild_report.json lists every page changed (id, title) so a batch
    can be checked or reverted from WordPress revisions.

    python rebuild_old_job_pages.py                  # dry run
    python rebuild_old_job_pages.py --apply --limit 100
"""

import argparse
import html
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone

from deep_job_masterclass_engine import generate_3000_word_job_guide
from techjobs360_pipeline import NOT_DISCLOSED, WP_URL, log, wp_headers

MARKERS = ("Official 2026 Recruitment Notice", "4-Stage Interview Preparation Blueprint",
           "Verified Job Specifications")
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats", "rebuild_report.json")


def _req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{WP_URL}/wp-json{path}", data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read() or b"null")


def _pages(route):
    page = 1
    while True:
        try:
            items = _req("GET", f"/wp/v2/{route}?status=publish&per_page=50&page={page}&context=edit"
                                "&orderby=modified&order=asc&_fields=id,title,content,meta,link")
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return
            raise
        if not items:
            return
        yield from items
        if len(items) < 50:
            return
        page += 1


def _text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def extract(item):
    content = (item.get("content") or {}).get("raw") or ""
    meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
    title = html.unescape((item.get("title") or {}).get("raw") or "").strip()

    company = str(meta.get("_company_name") or "").strip()
    if not company and " at " in title:
        company = title.rsplit(" at ", 1)[1].strip()

    location = str(meta.get("_job_location") or "").strip()
    if not location:
        m = re.search(r"Primary Location:</span><br>\s*<strong[^>]*>(.*?)</strong>", content, re.S)
        location = _text(m.group(1)) if m else "India"

    apply_url = str(meta.get("_application") or "").strip()
    if not apply_url.startswith("http"):
        m = re.search(r'href="(https?://[^"]+)"[^>]*>\s*Apply on', content)
        apply_url = html.unescape(m.group(1)) if m else ""

    m = re.search(r"Primary Job Scope Snapshot:</h4>\s*<p[^>]*>(.*?)</p>", content, re.S)
    description = _text(m.group(1)) if m else ""
    if len(description) >= 780:
        # The old template cut the employer's text at 800 characters, often
        # mid-word. Close the excerpt cleanly and point to the full posting.
        description = description.rsplit(" ", 1)[0].rstrip(" ,;:") + " … (excerpt — the full description is on the employer's posting)"

    salary = str(meta.get("_job_salary") or "").strip()
    if not re.search(r"\d", salary):
        salary = NOT_DISCLOSED

    return {"title": title, "company": company, "location": location, "apply_url": apply_url,
            "description": description, "salary": salary}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=100)
    args = ap.parse_args()

    report = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "applied": args.apply, "limit": args.limit, "old_template_found": 0,
              "rebuilt": [], "skipped_no_apply_link": []}
    done = 0
    for route in ("job-listings", "posts"):
        for item in _pages(route):
            raw = (item.get("content") or {}).get("raw") or ""
            if not any(mk in raw for mk in MARKERS):
                continue
            report["old_template_found"] += 1
            if done >= args.limit:
                continue
            job = extract(item)
            if not job["apply_url"]:
                report["skipped_no_apply_link"].append({"id": item["id"], "route": route, "title": job["title"]})
                continue
            body = generate_3000_word_job_guide(job["title"], job["company"], job["location"],
                                                job["salary"], job["description"], job["apply_url"])
            if args.apply:
                _req("POST", f"/wp/v2/{route}/{item['id']}", {"content": body})
            report["rebuilt"].append({"id": item["id"], "route": route, "title": job["title"],
                                      "words": len(_text(body).split())})
            done += 1

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    log(f"Old-template pages: {report['old_template_found']}. "
        f"{'Rebuilt' if args.apply else 'Would rebuild'} {len(report['rebuilt'])} this run; "
        f"{len(report['skipped_no_apply_link'])} skipped (no apply link).")


if __name__ == "__main__":
    main()
