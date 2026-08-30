"""
Optional paid job source: Apify's Career Site Job Listing API (fantastic-jobs).

WHAT THIS IS FOR — AND WHAT IT IS NOT FOR
-----------------------------------------
This module exists to cover the gap ats_scraper.py cannot close, not to
duplicate it. Spending here on roles the free scraper already returns is
wasted money, so the defaults below deliberately exclude them.

ats_scraper covers six ATS platforms that expose public JSON: Greenhouse,
Lever, Ashby, Workable, SmartRecruiters, Recruitee. That reaches product
companies and startups — Databricks, GitLab, Twilio, Zscaler, Freshworks.

It structurally cannot reach the large IT employers this site's audience most
wants: TCS, Infosys, Wipro, Cognizant, Accenture, Capgemini. Those post on
Workday, iCIMS, SuccessFactors, Taleo, Oracle Cloud and Phenom, none of which
publish an open endpoint. That is what the paid budget buys, and DEFAULT_ATS
below is restricted to exactly those platforms.

The second thing it buys is AI enrichment. The actor returns
ai_core_responsibilities, ai_requirements_summary and ai_key_skills per job —
genuinely unique per-posting content. That matters because the generated page
template is otherwise near-identical across posts, which is the duplication
problem flagged in generate_rich_seo_job_content().

BUDGET
------
Billing is per job returned (about $0.012 on Apify's free tier), so cost scales
with `limit`, not with runtime. MAX_JOBS_PER_RUN is the spend guard: at the
default of 35 and a daily schedule, a $5 balance lasts roughly ten days of
MNC-only coverage, or several months if run weekly. Set APIFY_MAX_JOBS to
change it. The actor is never called without an explicit limit.

Enabled only when APIFY_TOKEN is set; absent that, callers fall back to the
free sources and nothing here runs.
"""

import json
import os
import time
import urllib.error
import urllib.request

from ats_scraper import (
    classify_domain,
    detect_work_mode,
    guess_experience_level,
    is_india_or_remote,
    log,
)

ACTOR_ID = "fantastic-jobs~career-site-job-listing-api"
APIFY_BASE = "https://api.apify.com/v2"

# Only platforms ats_scraper cannot read. Paying for a platform the free
# scraper already covers buys rows that are deduplicated away downstream —
# billing is per returned job, so that is real cash for nothing.
#
# This previously listed "smartrecruiters", which ats_scraper._fetch_smartrecruiters()
# has always covered for free. Rather than fix the list and let it drift again,
# the free scraper's own adapter registry is the source of truth: anything it
# can read is filtered out here automatically.
_CANDIDATE_ATS = [
    "workday", "icims", "successfactors", "taleo", "oraclecloud",
    "phenompeople", "csod", "eightfold", "jobvite", "smartrecruiters",
]


def _free_platforms():
    """Platform names ats_scraper can already fetch, lowercased."""
    try:
        from ats_scraper import ATS_ADAPTERS
        return {str(k).lower() for k in ATS_ADAPTERS}
    except Exception:
        # If the registry moves, fall back to the known-free list rather than
        # silently paying for everything.
        return {"greenhouse", "lever", "ashby", "workable", "smartrecruiters", "recruitee"}


DEFAULT_ATS = [a for a in _CANDIDATE_ATS if a not in _free_platforms()]

# Hard spend guard. Cost is per returned job, so this is the real budget dial.
MAX_JOBS_PER_RUN = int(os.getenv("APIFY_MAX_JOBS", "35"))

RUN_POLL_SECONDS = 10
RUN_MAX_WAIT_SECONDS = 300


def _token():
    return os.getenv("APIFY_TOKEN", "").strip()


def _auth_headers(token, **extra):
    """Apify accepts the token as a bearer header.

    It must never go in the query string: urllib embeds the full URL in the
    string form of every exception it raises, and those exceptions are logged
    verbatim by fetch_jobs() into public GitHub Actions output. A token in the
    URL is a token in the build log.
    """
    headers = {"Authorization": f"Bearer {token}"}
    headers.update(extra)
    return headers


def _redact(exc, token):
    """Exception text with any leaked token replaced, safe to log."""
    text = str(exc)
    if token and token in text:
        text = text.replace(token, "***")
    return text


def _post(url, payload, token):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=_auth_headers(token, **{"Content-Type": "application/json"}),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read())


def _get(url, token):
    req = urllib.request.Request(url, headers=_auth_headers(token, Accept="application/json"))
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read())


def build_input(limit, time_range="7d", ats=None, locations=None):
    """Actor input. Kept narrow on purpose: every extra job returned is billed."""
    return {
        "timeRange": time_range,
        "limit": min(int(limit), MAX_JOBS_PER_RUN),
        "locationSearch": locations or ["India"],
        "ats": ats or DEFAULT_ATS,
        "aiTaxonomiesPrimaryFilter": ["Software", "Technology", "Data & Analytics", "Engineering"],
        "descriptionType": "text",
        "includeCompanyDetails": True,
        # Staffing agencies repost the same role across many employers, which
        # would fill the site with duplicates the reader cannot act on.
        "removeAgency": True,
    }


def _salary_from(item):
    """Format stated pay only. Returns '' when the employer published none.

    Never synthesise a range: an invented figure reaches JobPosting baseSalary
    and misrepresents the employer in every rich result (see the salary handling
    in techjobs360_pipeline.generate_rich_seo_job_content).
    """
    lo = item.get("ai_salary_min_value")
    hi = item.get("ai_salary_max_value")
    cur = item.get("ai_salary_currency") or ""
    unit = (item.get("ai_salary_unit_text") or "YEAR").lower()
    if lo and hi:
        return f"{cur} {int(lo):,} – {int(hi):,} per {unit}".strip()
    if lo:
        return f"{cur} {int(lo):,} per {unit}".strip()
    return ""


def _description_from(item):
    """Prefer the AI-structured summary; it is unique per posting.

    The raw description_text is often boilerplate the employer repeats across
    every req. The AI fields are what make each generated page differ from the
    next, which is the whole reason this source is worth paying for.
    """
    parts = []
    if item.get("ai_core_responsibilities"):
        parts.append(str(item["ai_core_responsibilities"]))
    if item.get("ai_requirements_summary"):
        parts.append(str(item["ai_requirements_summary"]))
    if parts:
        return "\n\n".join(parts)
    return item.get("description_text") or ""


def normalise(item):
    """Map one actor row to the shape publish_job_post() expects, or None."""
    title = (item.get("title") or "").strip()
    apply_url = (item.get("url") or "").strip()
    if not title or not apply_url.startswith("http"):
        return None

    locations = item.get("locations_derived") or []
    location = ", ".join(locations[:2]) if locations else (item.get("location_type") or "")
    if not is_india_or_remote(location):
        return None

    domain = classify_domain(title)
    if not domain:
        return None

    return {
        "title": title,
        "company": (item.get("organization") or "").strip() or "Employer",
        "location": location,
        "salary": _salary_from(item),
        "description": _description_from(item),
        "apply_url": apply_url,
        "skills": item.get("ai_key_skills") or [],
        "posted_date": (item.get("date_posted") or "")[:10],
        "valid_through": (item.get("date_valid_through") or "")[:10],
        "work_mode": item.get("ai_work_arrangement") or detect_work_mode(location),
        "experience_level": item.get("ai_experience_level") or guess_experience_level(title),
        "source_ats": item.get("source") or "apify",
        "domain": domain,
    }


# A run whose results we never collected is money already spent. The run id is
# persisted here so the next invocation can claim the dataset instead of
# starting a second billed run for the same jobs.
PENDING_RUN_PATH = os.getenv("APIFY_PENDING_RUN_PATH", ".apify_pending_run.json")


def _load_pending_run():
    try:
        with open(PENDING_RUN_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("run_id") and data.get("dataset_id"):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return None


def _save_pending_run(run_id, dataset_id):
    try:
        with open(PENDING_RUN_PATH, "w", encoding="utf-8") as f:
            json.dump({"run_id": run_id, "dataset_id": dataset_id, "saved_at": time.time()}, f)
    except OSError as e:
        log(f"Apify: could not record pending run ({e}); its rows may be paid for but unused.")


def _clear_pending_run():
    try:
        os.remove(PENDING_RUN_PATH)
    except OSError:
        pass


def _claim_run(pending, token):
    """Return dataset items for a finished pending run, or None if not ready.

    None means 'leave the record in place and try again next time'. An empty
    list is a real answer: the run finished and produced nothing.
    """
    run_id = pending["run_id"]
    try:
        info = _get(f"{APIFY_BASE}/actor-runs/{run_id}", token)
        status = (info.get("data") or {}).get("status", "")
    except Exception as e:
        log(f"Apify: could not check pending run ({_redact(e, token)}).")
        return None

    if status in ("READY", "RUNNING"):
        log(f"Apify: pending run {run_id} is still {status}; leaving it for next time.")
        return None
    if status != "SUCCEEDED":
        log(f"Apify: pending run {run_id} ended as {status}; discarding it.")
        _clear_pending_run()
        return None

    try:
        return _get(f"{APIFY_BASE}/datasets/{pending['dataset_id']}/items?clean=true", token)
    except Exception as e:
        log(f"Apify: could not read pending dataset ({_redact(e, token)}).")
        return None


def fetch_jobs(limit=None, time_range="7d", ats=None, locations=None):
    """Run the actor and return normalised jobs. Returns [] rather than raising."""
    token = _token()
    if not token:
        log("APIFY_TOKEN not set — skipping paid source.")
        return []

    limit = min(int(limit or MAX_JOBS_PER_RUN), MAX_JOBS_PER_RUN)
    payload = build_input(limit, time_range=time_range, ats=ats, locations=locations)
    log(f"Apify: requesting up to {limit} jobs from {len(payload['ats'])} MNC ATS platforms "
        f"(~${limit * 0.012:.2f} at free-tier rates).")

    # A run left unclaimed by a previous timeout has already been paid for.
    # Collect it before starting (and being billed for) a new one.
    pending = _load_pending_run()
    if pending:
        items = _claim_run(pending, token)
        if items is not None:
            _clear_pending_run()
            jobs = [n for n in (normalise(i) for i in items) if n]
            log(f"Apify: claimed {len(items)} rows from previously timed-out run "
                f"{pending['run_id']}, {len(jobs)} usable. Not starting a new run.")
            return jobs

    try:
        run = _post(f"{APIFY_BASE}/acts/{ACTOR_ID}/runs", payload, token)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        if e.code == 402 or "usage hard limit" in body.lower():
            log("Apify: account usage limit reached — no credit available. Skipping.")
        else:
            log(f"Apify: run failed (HTTP {e.code}): {body}")
        return []
    except Exception as e:
        log(f"Apify: could not start run ({_redact(e, token)}). Skipping.")
        return []

    data = run.get("data") or {}
    run_id = data.get("id")
    dataset_id = data.get("defaultDatasetId")
    # Both ids are required. Without this guard a malformed response produced a
    # request to /datasets/None/items and failed with a confusing 404.
    if not run_id or not dataset_id:
        log("Apify: response carried no run id / dataset id. Skipping.")
        return []

    waited = 0
    status = ""
    while waited < RUN_MAX_WAIT_SECONDS:
        try:
            info = _get(f"{APIFY_BASE}/actor-runs/{run_id}", token)
            status = (info.get("data") or {}).get("status", "")
            if status in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                break
        except Exception as e:
            log(f"Apify: status poll failed ({_redact(e, token)}); retrying.")
        time.sleep(RUN_POLL_SECONDS)
        waited += RUN_POLL_SECONDS

    if status != "SUCCEEDED":
        if status in ("", "RUNNING", "READY"):
            # Still running. Billing is per returned row, so those rows are
            # already owed for whether or not we wait — record the run and
            # collect it next invocation instead of paying twice.
            _save_pending_run(run_id, dataset_id)
            log(f"Apify: run {run_id} still {status or 'in progress'} after {waited}s. "
                f"Saved for collection on the next run rather than abandoning paid rows.")
        else:
            log(f"Apify: run ended as {status} after {waited}s. Skipping.")
        return []

    try:
        items = _get(f"{APIFY_BASE}/datasets/{dataset_id}/items?clean=true", token)
    except Exception as e:
        _save_pending_run(run_id, dataset_id)
        log(f"Apify: could not read dataset ({_redact(e, token)}). Saved for retry.")
        return []

    jobs = [n for n in (normalise(i) for i in items) if n]
    log(f"Apify: {len(items)} rows returned, {len(jobs)} usable after India/tech filtering.")
    return jobs


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for j in fetch_jobs(limit=n):
        print(f"[{j['domain']}] {j['title']} @ {j['company']} — {j['location']}")
        print(f"    {j['apply_url']}")
