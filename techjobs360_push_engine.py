"""Webpushr broadcast for freshly published jobs.

Rules (these exist because alerts used to open /jobs/ with no jobs on it):
  * Push only when at least one NEW job listing has been published since the
    last push (state in push_state.json). No new jobs -> no notification.
  * target_url is always a specific job page that was just fetched and returned
    HTTP 200, never the bare /jobs/ archive.
  * One push per run: a single job links to that job; several jobs link to the
    newest one and the message says how many more are live.

Usage: python techjobs360_push_engine.py --check [--dry-run]
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

WP_URL = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").strip().rstrip("/")
WEBPUSHR_KEY = (os.getenv("WEBPUSHR_KEY") or "").strip()
WEBPUSHR_AUTH_TOKEN = (os.getenv("WEBPUSHR_AUTH_TOKEN") or "").strip()
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "push_state.json")
FIRST_RUN_WINDOW_HOURS = 12
UA = "Mozilla/5.0 (compatible; TechJobs360-PushEngine/1.0)"


def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def http_json(url, data=None, headers=None, timeout=25):
    h = {"User-Agent": UA}
    h.update(headers or {})
    body = json.dumps(data).encode("utf-8") if data is not None else None
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read() or b"{}")


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def fetch_new_listings(since_iso):
    """Published WP Job Manager listings newer than `since_iso` (UTC), newest first."""
    url = (f"{WP_URL}/?rest_route=/wp/v2/job-listings&per_page=50&orderby=date&order=desc"
           f"&after={since_iso}&_fields=id,date_gmt,link,title")
    items = http_json(url)
    return items if isinstance(items, list) else []


def page_is_live(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as res:
            return res.status == 200
    except (urllib.error.URLError, OSError):
        return False


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(text or "")).strip()


def send_push(title, message, target_url):
    payload = {"title": title, "message": message, "target_url": target_url, "expire_push": "2d"}
    return http_json(
        "https://api.webpushr.com/v1/notification/send/all",
        data=payload,
        headers={"webpushrKey": WEBPUSHR_KEY, "webpushrAuthToken": WEBPUSHR_AUTH_TOKEN},
    )


def check(dry_run=False):
    state = load_state()
    now = datetime.now(timezone.utc)
    since = state.get("last_job_date_gmt") or (now - timedelta(hours=FIRST_RUN_WINDOW_HOURS)).strftime("%Y-%m-%dT%H:%M:%S")

    try:
        listings = fetch_new_listings(since)
    except Exception as e:
        log(f"Could not read job listings ({e}); skipping push rather than risk a dead link.")
        return 0

    pushed_ids = set(state.get("pushed_ids", []))
    listings = [j for j in listings if j.get("id") not in pushed_ids and j.get("link")]
    if not listings:
        log("No new job listings since last push -> no notification sent.")
        return 0

    live = [j for j in listings if page_is_live(j["link"])]
    if not live:
        log("New listings exist but none of their pages returned HTTP 200 -> skipping push.")
        return 0

    newest = live[0]
    n = len(live)
    title = clean(newest["title"].get("rendered") if isinstance(newest.get("title"), dict) else newest.get("title"))
    if n == 1:
        head, body = "New tech job on TechJobs360", title
    else:
        head, body = f"{n} new tech jobs on TechJobs360", f"{title} + {n - 1} more just added"
    target = newest["link"]

    log(f"Push: '{head}' -> {target}")
    if dry_run:
        log("Dry run: not sending.")
        return 0
    if not (WEBPUSHR_KEY and WEBPUSHR_AUTH_TOKEN):
        log("WEBPUSHR_KEY / WEBPUSHR_AUTH_TOKEN missing; cannot send.")
        return 1
    try:
        log(f"Webpushr response: {send_push(head, body, target)}")
    except Exception as e:
        log(f"Webpushr send failed: {e}")
        return 1

    state["last_job_date_gmt"] = max(j["date_gmt"] for j in listings)
    state["pushed_ids"] = sorted(pushed_ids | {j["id"] for j in listings})[-500:]
    save_state(state)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="push if new jobs were published")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.check:
        ap.error("use --check")
    sys.exit(check(dry_run=args.dry_run))
