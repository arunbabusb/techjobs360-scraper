"""Read-only: which remote-job feeds can GitHub's runners reach, and how many open-worldwide tech roles do they hold?

Prints one ::notice:: annotation per source, because run logs can't be read from the
review session. Nothing is published.
"""
import json
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36",
      "Accept": "application/json"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # noqa: BLE001
        return type(e).__name__, b""


def note(name, msg):
    print(f"::notice title={name}::{msg}")


WORLD = ("worldwide", "anywhere", "global", "india", "asia", "apac")


def open_world(text):
    t = (text or "").lower()
    return any(w in t for w in WORLD)


# micro1 (referral list, blocked from GitHub on 17 Nov)
code = next(p for p in json.load(open("ai_platforms.json")) if p["key"] == "micro1")["referral_code"]
st, body = get(f"https://prod-api.micro1.ai/api/v1/job/portal/referral/{code}/jobs?page=1&limit=100")
if st == 200 and body:
    d = json.loads(body)
    note("micro1", f"reachable: total {d.get('total')} roles")
else:
    note("micro1", f"blocked: {st}")

# Remotive: public API, attribution + link back required, max ~4 calls a day
st, body = get("https://remotive.com/api/remote-jobs?category=software-dev")
if st == 200 and body:
    jobs = json.loads(body).get("jobs") or []
    ok = [j for j in jobs if open_world(j.get("candidate_required_location"))]
    note("Remotive", f"reachable: {len(jobs)} software-dev jobs, {len(ok)} open worldwide/India/APAC; e.g. "
         + "; ".join(f"{j['title']} @ {j['company_name']} ({j['candidate_required_location']})" for j in ok[:3]))
else:
    note("Remotive", f"blocked: {st}")

# Himalayas: public API, attribution required
st, body = get("https://himalayas.app/jobs/api?limit=100")
if st == 200 and body:
    jobs = json.loads(body).get("jobs") or []
    ok = [j for j in jobs if not j.get("locationRestrictions") or
          any(open_world(x) for x in (j.get("locationRestrictions") or []))]
    note("Himalayas", f"reachable: {len(jobs)} jobs in first page, {len(ok)} with no country limit or India/APAC")
else:
    note("Himalayas", f"blocked: {st}")

# Jobicy: public API, attribution required
st, body = get("https://jobicy.com/api/v2/remote-jobs?count=100&industry=dev")
if st == 200 and body:
    jobs = json.loads(body).get("jobs") or []
    ok = [j for j in jobs if open_world(j.get("jobGeo"))]
    note("Jobicy", f"reachable: {len(jobs)} dev jobs, {len(ok)} open worldwide/India/APAC")
else:
    note("Jobicy", f"blocked: {st}")

# RemoteOK: public API, must link back and name RemoteOK as the source
st, body = get("https://remoteok.com/api")
if st == 200 and body:
    jobs = [j for j in json.loads(body) if isinstance(j, dict) and j.get("position")]
    ok = [j for j in jobs if open_world(j.get("location")) or not j.get("location")]
    note("RemoteOK", f"reachable: {len(jobs)} jobs, {len(ok)} worldwide or no location given")
else:
    note("RemoteOK", f"blocked: {st}")

# AI-training platforms on public ATS boards (Ashby / Greenhouse / Lever)
boards = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}
found = []
for slug in ("outlier", "scaleai", "turing", "invisible", "labelbox", "afterquery", "handshake",
             "dataannotation", "toloka", "prolific", "snorkelai", "surgehq", "welocalize", "telusinternational"):
    for ats, url in boards.items():
        st, body = get(url.format(slug))
        if st == 200 and body:
            try:
                d = json.loads(body)
                jobs = d.get("jobs") if isinstance(d, dict) else d
                remote = [j for j in (jobs or []) if "remote" in json.dumps(j).lower()]
                found.append(f"{slug}/{ats}: {len(jobs or [])} jobs, {len(remote)} remote")
            except ValueError:
                pass
note("AI-training ATS boards", "; ".join(found) or "none reachable")
