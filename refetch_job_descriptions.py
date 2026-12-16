#!/usr/bin/env python3
"""Put the employer's own description back on job pages that lost it.

Arun, 15 Dec 2026: a Dover job page showed every generated section -- skills,
interview preparation, take-home pay, FAQs -- but the employer's own words were
missing, so the page said "The employer's posting has the full description" and
nothing else. A sample of 400 live listings found 34 (8%) in the same state,
almost all from Workday and SmartRecruiters boards at big engineering employers
(KBR, Baker Hughes, Aptiv, Thermo Fisher, Dover, Carrier).

This is deliberately NOT backfill_thin_job_content.py. That script pads a short
page with more generated text to reach an SEO word count, which is what hid this
problem: the pages were already ~4,400 characters of scaffolding. The fix is to
fetch what the employer actually wrote.

How: the apply link points at the public job page on the employer's ATS. Each
ATS also serves the same posting as JSON at a predictable address. The page is
then rebuilt with the live template, so a repaired page is identical to a
freshly scraped one.

    python refetch_job_descriptions.py                 # dry run: what it found
    python refetch_job_descriptions.py --apply --limit 40
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from deep_job_masterclass_engine import generate_3000_word_job_guide
from techjobs360_pipeline import NOT_DISCLOSED, WP_URL, log, wp_headers

PLACEHOLDER = "posting has the full description"
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats", "refetch_descriptions.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; TechJobs360/1.0; +https://www.techjobs360.com)",
      "Accept": "application/json,text/html;q=0.9"}


def _req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{WP_URL}/wp-json{path}", data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read() or b"null")


def _listings():
    page = 1
    while True:
        try:
            items = _req("GET", "/wp/v2/job-listings?status=publish&per_page=50&page="
                                f"{page}&context=edit&orderby=date&order=desc"
                                "&_fields=id,title,content,meta,link")
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return
            raise
        if not items:
            return
        yield from items
        page += 1


# Workday answers HTTP 429 ("too many requests") when a host is asked quickly in
# a row; the first run sent ~200 requests back to back and got 429 for nearly all
# of them. Space requests to each host, honour Retry-After, and stop asking a host
# for the rest of the run once it keeps saying 429. Unfinished pages wait for the
# next run.
HOST_GAP = 8          # seconds between two requests to the same host
MAX_429 = 2           # 429s in a row before a host is left for the next run
_last_hit = {}
_strikes = {}
LAST_STATUS = {}


def _get(url, as_json=True):
    host = urllib.parse.urlparse(url).netloc
    if _strikes.get(host, 0) >= MAX_429:
        LAST_STATUS[url] = "host_paused"
        return None
    for attempt in range(2):
        wait = HOST_GAP - (time.time() - _last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last_hit[host] = time.time()
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read().decode("utf-8", "replace")
            _strikes[host] = 0
            LAST_STATUS[url] = 200
            return json.loads(raw) if as_json else raw
        except urllib.error.HTTPError as e:
            LAST_STATUS[url] = e.code
            if e.code != 429:
                return None
            _strikes[host] = _strikes.get(host, 0) + 1
            if _strikes[host] >= MAX_429:
                return None
            try:
                ra = int(e.headers.get("Retry-After") or 0)
            except ValueError:
                ra = 0
            time.sleep(min(max(ra, 60), 180))
        except Exception:
            LAST_STATUS[url] = 0
            return None
    return None


def _text(html_s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_s or "")).strip()


def detail_endpoints(apply_url):
    """Public JSON addresses for the same posting, best guess first."""
    out = []
    try:
        u = urllib.parse.urlparse(apply_url)
    except Exception:
        return out
    host, path = u.netloc.lower(), u.path

    # Workday: https://<tenant>.wdNN.myworkdayjobs.com[/<lang>]/<site>/job/<rest>
    m = re.match(r"^([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com$", host)
    if m and "/job/" in path:
        tenant = m.group(1)
        before, rest = path.split("/job/", 1)
        site = [p for p in before.split("/") if p]
        if site:
            out.append(f"https://{host}/wday/cxs/{tenant}/{site[-1]}/job/{rest}")
    # SmartRecruiters: https://jobs.smartrecruiters.com/<company>/<id>
    if "smartrecruiters.com" in host:
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 2:
            out.append(f"https://api.smartrecruiters.com/v1/companies/{parts[0]}/postings/{parts[1]}")
    # Greenhouse: .../<company>/jobs/<id>
    if "greenhouse.io" in host:
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 3 and parts[1] == "jobs":
            out.append(f"https://boards-api.greenhouse.io/v1/boards/{parts[0]}/jobs/{parts[2]}?content=true")
    # Lever: https://jobs.lever.co/<company>/<id>
    if "lever.co" in host:
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 2:
            out.append(f"https://api.lever.co/v0/postings/{parts[0]}/{parts[1]}")
    return out


def description_from(url):
    data = _get(url)
    if not isinstance(data, dict):
        return ""
    info = data.get("jobPostingInfo")
    if isinstance(info, dict):                                   # Workday
        return (info.get("jobDescription") or "").strip()
    ad = data.get("jobAd")
    if isinstance(ad, dict):                                     # SmartRecruiters
        sections = (ad.get("sections") or {})
        parts = []
        for key in ("jobDescription", "qualifications", "additionalInformation"):
            sec = sections.get(key) or {}
            txt = (sec.get("text") or "").strip()
            if txt:
                parts.append(txt)
        return "\n".join(parts).strip()
    if "content" in data and isinstance(data["content"], str):    # Greenhouse
        return urllib.parse.unquote(data["content"]).strip()
    for key in ("descriptionPlain", "description"):               # Lever
        if isinstance(data.get(key), str) and data[key].strip():
            return data[key].strip()
    lists = data.get("lists")
    if isinstance(lists, list) and lists:
        return "\n".join(x.get("content", "") for x in lists if isinstance(x, dict)).strip()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=40)
    args = ap.parse_args()

    report = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "applied": args.apply, "missing_description": 0, "repaired": [],
              "no_endpoint": [], "fetch_failed": [], "closed": [], "rate_limited": [], "hosts": {}}
    done = 0
    tried = 0
    for item in _listings():
        raw = (item.get("content") or {}).get("raw") or ""
        if PLACEHOLDER not in raw:
            continue
        report["missing_description"] += 1
        meta = item.get("meta") or {}
        apply_url = str(meta.get("_application") or "").strip()
        title = _text((item.get("title") or {}).get("raw") or "")
        host = urllib.parse.urlparse(apply_url).netloc.lower() if apply_url.startswith("http") else "(none)"
        report["hosts"][host] = report["hosts"].get(host, 0) + 1
        if done >= args.limit or tried >= args.limit * 2:
            continue
        tried += 1
        eps = detail_endpoints(apply_url)
        if not eps:
            report["no_endpoint"].append({"id": item["id"], "title": title[:70], "host": host})
            continue
        desc = ""
        for ep in eps:
            desc = description_from(ep)
            if desc and len(_text(desc)) > 200:
                break
        if not desc or len(_text(desc)) <= 200:
            codes = [LAST_STATUS.get(ep) for ep in eps]
            row = {"id": item["id"], "title": title[:70], "host": host, "status": codes}
            if any(c in (404, 410) for c in codes):
                report["closed"].append(row)          # the employer has taken the job down
            elif any(c in (429, "host_paused") for c in codes):
                report["rate_limited"].append(row)    # try again next run
            else:
                report["fetch_failed"].append(row)
            continue
        company = str(meta.get("_company_name") or "").strip()
        location = str(meta.get("_job_location") or "").strip() or "India"
        salary = str(meta.get("_job_salary") or "").strip()
        if not re.search(r"\d", salary):
            salary = NOT_DISCLOSED
        body = generate_3000_word_job_guide(title, company, location, salary, desc, apply_url)
        if args.apply:
            _req("POST", f"/wp/v2/job-listings/{item['id']}", {"content": body})
        report["repaired"].append({"id": item["id"], "title": title[:70],
                                   "description_chars": len(_text(desc))})
        done += 1

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    log(f"Pages missing the employer description: {report['missing_description']}. "
        f"{'Repaired' if args.apply else 'Would repair'} {len(report['repaired'])}; "
        f"{len(report['closed'])} closed by the employer; "
        f"{len(report['rate_limited'])} left for the next run (site asked us to slow down); "
        f"{len(report['fetch_failed'])} could not be fetched; "
        f"{len(report['no_endpoint'])} have no known JSON source.")
    log(f"Apply-link hosts: {report['hosts']}")


if __name__ == "__main__":
    main()
