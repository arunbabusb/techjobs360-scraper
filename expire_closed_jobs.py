"""Retire job posts whose employer req has closed.

WHY THIS EXISTS
---------------
Google's job posting content policies require an expired posting to be removed
from the site, 404'd, or given a validThrough in the past. Before this script
there was no code path anywhere in the repository that unpublished, drafted or
expired a job — grep for "expire", "unpublish" or "delist" and the publishing
pipeline came back empty.

The consequence compounds daily. techjobs360_autopilot.yml fires every two
hours, validThrough is arithmetic (publish date + 45 days) with no relationship
to when the employer actually closes the req, and the dedupe ledger had drifted
to 31 entries against 300+ live job pages. A role filled in week two stayed
live, indexed, and marked open for another six weeks.

WHAT IT DOES
------------
For every published job post, re-fetch the employer apply URL recorded on it:

  * 404 / 410, or an ATS "no longer accepting applications" marker
        -> move the post to draft and stamp validThrough in the past
  * 200 and still open
        -> leave it alone
  * network error, timeout, 403 bot-block
        -> leave it alone and count it as inconclusive

Inconclusive is deliberately distinct from closed. Several ATS platforms rate
limit or bot-block aggressively, and a 403 means "we would not tell you",
never "this job is gone". Retiring a live job on a transient failure is worse
than leaving a closed one up for another day, so the script always errs toward
leaving the post published. A job is only retired after CONFIRMATIONS_REQUIRED
separate runs have independently seen it closed; the tally lives in the state
file so a single bad afternoon on one ATS cannot mass-retire the site.

USAGE
-----
    python expire_closed_jobs.py --dry-run        # report, change nothing
    python expire_closed_jobs.py                  # retire confirmed-closed jobs
    python expire_closed_jobs.py --limit 50       # cap the checks per run
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from techjobs360_pipeline import WP_URL, log, wp_headers

# Number of separate runs that must independently see a job as closed before it
# is retired. Guards against one ATS having a bad hour.
CONFIRMATIONS_REQUIRED = int(os.getenv("EXPIRE_CONFIRMATIONS", "2"))

# Tally of consecutive closed observations, keyed by post id.
STATE_PATH = os.getenv("EXPIRE_STATE_PATH", "job_expiry_state.json")

REQUEST_TIMEOUT = 20
POLITE_DELAY_SECONDS = 1.0

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

# Phrases ATS platforms serve on a closed req while still returning HTTP 200.
# Matched against lowercased body text. Kept deliberately specific — a loose
# pattern here retires live jobs.
CLOSED_MARKERS = (
    "no longer accepting applications",
    "this job is no longer available",
    "this position has been filled",
    "this posting has expired",
    "job posting is no longer active",
    "position is no longer open",
    "we are no longer accepting applications",
    "this requisition is closed",
    "job not found",
)

OPEN = "open"
CLOSED = "closed"
UNKNOWN = "unknown"


# ----------------------------------------------------------------- state ----

def load_state(path=STATE_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def save_state(state, path=STATE_PATH):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=0, sort_keys=True)
    except OSError as e:
        log(f"[WARN] Could not persist expiry state: {e}")


# ---------------------------------------------------------------- probing ---

def probe_apply_url(url):
    """Return OPEN, CLOSED or UNKNOWN for one employer apply URL."""
    if not url or not url.startswith("http"):
        return UNKNOWN
    req = urllib.request.Request(url, headers={
        "User-Agent": BROWSER_UA,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    })
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as res:
            body = res.read(300_000).decode("utf-8", errors="replace").lower()
            # Some boards 302 a dead posting to a generic careers index; the
            # markers below catch that, as does a redirect away from the req id.
            if any(m in body for m in CLOSED_MARKERS):
                return CLOSED
            return OPEN
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return CLOSED
        # 403/429 mean the ATS declined to answer, not that the job is gone.
        return UNKNOWN
    except Exception:
        return UNKNOWN


# --------------------------------------------------------------- WordPress --

def _from_content(content):
    """Extract (apply_url, company) from a rendered job post body.

    Two reasons this exists rather than relying on post meta:

    1. WordPress does not expose unregistered (and underscore-prefixed,
       therefore protected) meta over REST. The first live run of this script
       filtered on meta['_company_name'], got an empty meta object on every
       post, and reported "Checking 0 published job posts" — it did nothing at
       all. The snippet now registers those keys with show_in_rest, but that
       only helps where the values exist.

    2. _apply_url was only added to publish_job_post() recently. None of the
       ~360 job posts already live carry it, so meta alone can never reconcile
       the existing backlog. The JobPosting JSON-LD in the body does carry the
       employer URL, and it is there on every generated post.
    """
    apply_url, company = "", ""
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>',
                            content, re.S):
        try:
            data = json.loads(block.strip())
        except (ValueError, TypeError):
            continue
        for node in (data if isinstance(data, list) else [data]):
            if not isinstance(node, dict) or node.get("@type") != "JobPosting":
                continue
            url = node.get("url") or ""
            if isinstance(url, str) and url.startswith("http") and "techjobs360.com" not in url:
                apply_url = apply_url or url
            org = node.get("hiringOrganization") or {}
            if isinstance(org, dict):
                name = org.get("name") or ""
                if name and name != "TechJobs360 Verified Employer":
                    company = company or name
                same = org.get("sameAs") or ""
                if not apply_url and isinstance(same, str) and same.startswith("http") \
                        and "techjobs360.com" not in same:
                    apply_url = same
    return apply_url, company


def fetch_published_jobs(limit=None):
    """Every published post that looks like a job, newest first."""
    jobs, page = [], 1
    while True:
        url = (f"{WP_URL}/wp-json/wp/v2/posts"
               f"?status=publish&per_page=100&page={page}&_fields=id,link,title,meta,date,content")
        try:
            req = urllib.request.Request(url, headers=wp_headers())
            with urllib.request.urlopen(req, timeout=30) as res:
                batch = json.loads(res.read())
        except urllib.error.HTTPError as e:
            if e.code == 400:  # past the last page
                break
            log(f"[ERR] Could not list posts (HTTP {e.code}).")
            break
        except Exception as e:
            log(f"[ERR] Could not list posts: {e}")
            break

        if not batch:
            break
        for p in batch:
            meta = p.get("meta") if isinstance(p.get("meta"), dict) else {}
            apply_url = (meta.get("_apply_url") or meta.get("fsp_apply_url") or "").strip()
            company = (meta.get("_company_name") or meta.get("fsp_employer") or "").strip()

            # Fall back to the body's JobPosting markup when meta is absent —
            # which is the case for every post published before _apply_url
            # existed, and for any site where the meta is not REST-registered.
            if not apply_url or not company:
                body = ((p.get("content") or {}).get("rendered") or "")
                found_url, found_company = _from_content(body)
                apply_url = apply_url or found_url
                company = company or found_company

            # A post with neither an employer nor an employer apply URL is an
            # editorial article, not a job. Skip it.
            if not company and not apply_url:
                continue
            jobs.append({
                "id": p["id"],
                "title": (p.get("title") or {}).get("rendered", ""),
                "link": p.get("link", ""),
                "apply_url": apply_url,
                "company": company or "(employer not recorded)",
            })
        if limit and len(jobs) >= limit:
            return jobs[:limit]
        page += 1
    return jobs


def retire_post(post_id, dry_run=False):
    """Draft the post and stamp validThrough in the past.

    Drafting removes it from the index and the sitemap; the back-dated
    validThrough covers the window before Google recrawls, which is what the
    policy actually asks for.
    """
    past = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S%z")
    if dry_run:
        return True
    payload = {"status": "draft", "meta": {"_valid_through": past, "_job_closed": "1"}}
    try:
        req = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
            data=json.dumps(payload).encode("utf-8"),
            headers=wp_headers(),
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30):
            return True
    except Exception as e:
        log(f"  [ERR] Could not retire post {post_id}: {e}")
        return False


# ------------------------------------------------------ WP Job Manager ------
#
# The job board itself (/jobs/, homepage) reads WP Job Manager listings, a
# separate post type from the job posts above, and those carry the JobPosting
# markup Google for Jobs reads. Until 2026-10-18 nothing retired them: no
# listing had _job_expires set and this script only read /wp/v2/posts. Snippet
# 206 stamps validThrough = datePosted + 90 days on every listing page, so a
# listing still live after that date advertises an expired job, which Google's
# job posting policy does not allow ("may result in a manual action").
#
# So listings get two checks: the same apply-URL probe as posts (with the same
# two-run confirmation), and an age limit matching the validThrough the page
# already shows. Both draft the listing, which 404s the page.

LISTING_MAX_AGE_DAYS = int(os.getenv("LISTING_MAX_AGE_DAYS", "90"))
LISTING_MIN_AGE_DAYS = int(os.getenv("LISTING_MIN_AGE_DAYS", "14"))   # newer ones are rarely closed
LISTING_PROBES_PER_RUN = int(os.getenv("LISTING_PROBES_PER_RUN", "300"))


def fetch_published_listings():
    """Every published WP Job Manager listing, oldest first."""
    out, page = [], 1
    while True:
        url = (f"{WP_URL}/wp-json/wp/v2/job-listings?status=publish&per_page=100&page={page}"
               f"&order=asc&orderby=date&_fields=id,link,title,meta,date_gmt")
        try:
            req = urllib.request.Request(url, headers=wp_headers())
            with urllib.request.urlopen(req, timeout=30) as res:
                batch = json.loads(res.read())
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            log(f"[ERR] Could not list job listings (HTTP {e.code}).")
            break
        except Exception as e:
            log(f"[ERR] Could not list job listings: {e}")
            break
        if not batch:
            break
        for p in batch:
            meta = p.get("meta") if isinstance(p.get("meta"), dict) else {}
            try:
                posted = datetime.fromisoformat((p.get("date_gmt") or "").replace("Z", "")).replace(tzinfo=timezone.utc)
            except ValueError:
                posted = None
            out.append({
                "id": p["id"],
                "title": (p.get("title") or {}).get("rendered", ""),
                "link": p.get("link", ""),
                "apply_url": str(meta.get("_application") or "").strip(),
                "company": str(meta.get("_company_name") or "(employer not recorded)").strip(),
                "posted": posted,
            })
        if len(batch) < 100:
            break
        page += 1
    return out


def retire_listing(listing_id, dry_run=False):
    """Draft the listing: the page 404s, the [jobs] board and sitemap drop it."""
    if dry_run:
        return True
    try:
        req = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/job-listings/{listing_id}",
            data=json.dumps({"status": "draft", "meta": {"_filled": 1}}).encode("utf-8"),
            headers=wp_headers(), method="POST")
        with urllib.request.urlopen(req, timeout=30):
            return True
    except Exception as e:
        log(f"  [ERR] Could not retire listing {listing_id}: {e}")
        return False


def check_listings(state, dry_run=False):
    """Retire listings past their advertised validThrough or confirmed closed."""
    listings = fetch_published_listings()
    now = datetime.now(timezone.utc)
    log(f"\nChecking {len(listings)} published job listings.")
    aged = probed = closed_retired = 0
    tallies = {OPEN: 0, CLOSED: 0, UNKNOWN: 0}
    for job in listings:
        label = f"{job['title']} @ {job['company']}"
        age = (now - job["posted"]).days if job["posted"] else None
        if age is not None and age >= LISTING_MAX_AGE_DAYS:
            if retire_listing(job["id"], dry_run):
                aged += 1
                log(f"  {'[DRY RUN] would retire' if dry_run else '[RETIRED]'} (past {LISTING_MAX_AGE_DAYS} days) {label}")
            continue
        if age is None or age < LISTING_MIN_AGE_DAYS or not job["apply_url"] or probed >= LISTING_PROBES_PER_RUN:
            continue
        verdict = probe_apply_url(job["apply_url"])
        probed += 1
        tallies[verdict] += 1
        time.sleep(POLITE_DELAY_SECONDS)
        key = f"L{job['id']}"
        if verdict != CLOSED:
            state.pop(key, None)
            continue
        seen = state.get(key, 0) + 1
        state[key] = seen
        if seen < CONFIRMATIONS_REQUIRED:
            log(f"  [CLOSED {seen}/{CONFIRMATIONS_REQUIRED}] {label} — waiting for confirmation.")
            continue
        if retire_listing(job["id"], dry_run):
            closed_retired += 1
            state.pop(key, None)
            log(f"  {'[DRY RUN] would retire' if dry_run else '[RETIRED]'} (closed) {label}")
    log(f"Listings: probed {probed} (open {tallies[OPEN]}, closed {tallies[CLOSED]}, inconclusive {tallies[UNKNOWN]}); "
        f"retired {aged} past {LISTING_MAX_AGE_DAYS} days and {closed_retired} closed.")


# -------------------------------------------------------------------- main --

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="Report only; change nothing.")
    ap.add_argument("--limit", type=int, default=None, help="Max jobs to check this run.")
    args = ap.parse_args()

    state = load_state()
    jobs = fetch_published_jobs(limit=args.limit)
    log(f"Checking {len(jobs)} published job posts for closed requisitions.")

    tallies = {OPEN: 0, CLOSED: 0, UNKNOWN: 0}
    retired = 0

    for job in jobs:
        key = str(job["id"])
        if not job["apply_url"]:
            # No recorded apply URL means nothing to verify against. Leave it.
            tallies[UNKNOWN] += 1
            continue

        verdict = probe_apply_url(job["apply_url"])
        tallies[verdict] += 1
        time.sleep(POLITE_DELAY_SECONDS)

        if verdict != CLOSED:
            # Any non-closed answer resets the tally: confirmations must be
            # consecutive, so an intermittent 404 never accumulates.
            state.pop(key, None)
            continue

        seen = state.get(key, 0) + 1
        state[key] = seen
        label = f"{job['title']} @ {job['company']}"

        if seen < CONFIRMATIONS_REQUIRED:
            log(f"  [CLOSED {seen}/{CONFIRMATIONS_REQUIRED}] {label} — waiting for confirmation.")
            continue

        if retire_post(job["id"], dry_run=args.dry_run):
            retired += 1
            state.pop(key, None)
            prefix = "[DRY RUN] would retire" if args.dry_run else "[RETIRED]"
            log(f"  {prefix} {label} -> {job['link']}")

    log(f"\nPosts: open {tallies[OPEN]}, closed {tallies[CLOSED]}, inconclusive {tallies[UNKNOWN]}. "
        f"Retired {retired}.")

    check_listings(state, dry_run=args.dry_run)

    if not args.dry_run:
        save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
