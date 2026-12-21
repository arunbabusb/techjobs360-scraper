"""Tell Google about new and closed job pages through the Indexing API.

Google's Indexing API is meant for pages carrying JobPosting markup, which is
every /job/ page on this site. A new listing is announced with URL_UPDATED so
it can reach Google Search and Google for Jobs within hours instead of weeks;
a listing that was drafted or expired is announced with URL_DELETED, which
Google's job-posting guidelines ask for.

Auth is keyless: the workflow exchanges GitHub's OIDC token for a short-lived
token of tj360-reporter (already an Owner of the Search Console property),
scope https://www.googleapis.com/auth/indexing. Nothing secret is stored.

State: stats/indexing_state.json keeps which URLs were sent (so each URL is
sent once per state), and stats/google_indexing.json is the last run's report.
Quota: the API allows 200 publish requests a day (Pacific time) by default.
GitHub often runs only one of the two scheduled runs a day, so a run may send up
to INDEXING_MAX (default 180), and stats/indexing_quota.json keeps the day's
total under DAILY_CAP (190) when both runs do happen (11 Dec 2026). The 45-day window
also backfills older live listings over the first few days.
"""
import json
import time
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from techjobs360_pipeline import WP_URL, wp_headers

API = "https://indexing.googleapis.com/v3/urlNotifications:publish"
STATE = "stats/indexing_state.json"
REPORT = "stats/google_indexing.json"
MAX = int(os.getenv("INDEXING_MAX", "180"))
DAILY_CAP = int(os.getenv("INDEXING_DAILY_CAP", "190"))
QUOTA = "stats/indexing_quota.json"
SITE = "https://www.techjobs360.com"   # the canonical host of every job page
MAX_DELETED = int(os.getenv("INDEXING_MAX_DELETED", "60"))   # a run's share for removals, so new jobs still go out


def pacific_day():
    # Google resets the Indexing API quota at midnight Pacific time; UTC-8 is close enough
    # (in summer the day starts an hour early, which only makes the guard stricter).
    return (datetime.now(timezone.utc) - timedelta(hours=8)).strftime("%Y-%m-%d")


def sent_today():
    try:
        q = json.load(open(QUOTA))
        return int(q.get("sent", 0)) if q.get("day") == pacific_day() else 0
    except (OSError, ValueError):
        return 0
DAYS = int(os.getenv("INDEXING_DAYS", "45"))


def wp(path):
    # Cloudflare sometimes answers 520/525 for a moment (2 Dec run failed on one); retry 5xx.
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"{WP_URL}/wp-json{path}", headers=wp_headers())
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read() or b"[]")
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 3:
                raise
        except urllib.error.URLError:
            if attempt == 3:
                raise
        time.sleep(10 * (attempt + 1))


def listings(status, after):
    out, page = [], 1
    while page <= 10:
        try:
            rows = wp(f"/wp/v2/job-listings?status={status}&per_page=100&page={page}"
                      f"&modified_after={after}&_fields=id,link,slug,status,modified")
        except urllib.error.HTTPError as e:
            if e.code == 400:  # past the last page
                break
            raise
        if not rows:
            break
        out += rows
        if len(rows) < 100:
            break
        page += 1
    return out


def public_url(job):
    """The page's public address. WordPress gives a drafted listing a plain
    ?post_type=job_listing&p=ID link instead of /job/<slug>/, so until 21 Dec 2026
    no closed job was ever announced as deleted (0 URL_DELETED in every run)."""
    link = job.get("link") or ""
    if "/job/" in link or not job.get("slug"):
        return link
    slug = job["slug"].split("__trashed")[0]
    return f"{SITE}/job/{slug}/"


def publish(token, url, kind):
    body = json.dumps({"url": url, "type": kind}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:300].decode("utf-8", "replace")


def main():
    token = os.getenv("GOOGLE_ACCESS_TOKEN", "").strip()
    report = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "updated": 0, "deleted": 0, "errors": [], "skipped_already_sent": 0}
    state = {}
    if os.path.exists(STATE):
        state = json.load(open(STATE))
    try:
        if not token:
            report["result"] = "no Google token (keyless sign-in failed)"
            return
        after = (datetime.now(timezone.utc) - timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M:%S")
        # Closed jobs first: Google's job-posting rules ask for expired postings to be
        # removed promptly, and there are only a few a day once the backlog is cleared.
        gone = []
        for status in ("draft", "expired"):
            try:
                gone += [(public_url(j), "URL_DELETED") for j in listings(status, after)]
            except urllib.error.HTTPError:
                pass
        gone = [g for g in gone if state.get(g[0]) != "URL_DELETED"][:MAX_DELETED]
        todo = gone + [(j["link"], "URL_UPDATED") for j in listings("publish", after)]
        sent = 0
        already = sent_today()
        limit = max(0, min(MAX, DAILY_CAP - already))
        report["sent_earlier_today"] = already
        for url, kind in todo:
            if not url or "/job/" not in url:
                continue
            if state.get(url) == kind:
                report["skipped_already_sent"] += 1
                continue
            if sent >= limit:
                report["result_note"] = f"stopped at {limit} requests (daily quota guard, {already} sent earlier today)"
                break
            code, err = publish(token, url, kind)
            sent += 1
            if code == 200:
                state[url] = kind
                report["updated" if kind == "URL_UPDATED" else "deleted"] += 1
            else:
                report["errors"].append({"url": url, "code": code, "error": err})
                if code in (401, 403):
                    print(f"::error::Indexing API refused ({code}): {err[:200]}")
                    break
                if code == 429:
                    break
        report["result"] = "ok" if not report["errors"] else "errors"
        report["sent_this_run"] = sent
        json.dump({"day": pacific_day(), "sent": already + sent}, open(QUOTA, "w"))
    finally:
        os.makedirs("stats", exist_ok=True)
        # Keep the state file small: only the most recent 3,000 URLs.
        if len(state) > 3000:
            state = dict(list(state.items())[-3000:])
        json.dump(state, open(STATE, "w"), indent=0)
        json.dump(report, open(REPORT, "w"), indent=1, ensure_ascii=False)
        print(f"Indexing API: {report.get('result')} updated={report['updated']} deleted={report['deleted']} "
              f"errors={len(report['errors'])}")


if __name__ == "__main__":
    sys.exit(main())
