"""Read-only: can we reach micro1's referral job list, and do AI-training platforms have public job boards?"""
import json, urllib.request, urllib.error
import remote_ai_jobs as r

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return type(e).__name__, b""

code = next(p for p in json.load(open("ai_platforms.json")) if p["key"] == "micro1")["referral_code"]
try:
    rows = r.fetch_micro1(code)
    print("micro1 feed OK:", len(rows), "roles; e.g.", [x.get("job_name") or x.get("title") for x in rows[:3]])
except Exception as e:
    print("micro1 feed blocked:", type(e).__name__, str(e)[:120])
boards = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}
for slug in ("alignerr", "labelbox", "outlier", "scaleai", "handshake", "joinhandshake", "turing", "invisible",
             "afterquery", "terac", "dataannotation", "prolific", "toloka", "appen", "micro1", "ethos"):
    for ats, url in boards.items():
        st, body = get(url.format(slug))
        if st == 200 and body:
            try:
                d = json.loads(body)
                jobs = d.get("jobs") if isinstance(d, dict) else d
                remote = [j.get("title") or j.get("text") for j in (jobs or []) if "remote" in json.dumps(j).lower()]
                print(f"{slug:14} {ats:10} {len(jobs or [])} jobs, {len(remote)} mention remote; e.g. {remote[:3]}")
            except Exception as e:
                print(slug, ats, "parse", e)
