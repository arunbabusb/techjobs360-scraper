#!/usr/bin/env python3
"""TechJobs360 -> Avoltium link, ONLY on remote AI training jobs.

Adds one short box under remote AI training job posts/listings (category
worldwide-remote-jobs) pointing to Avoltium's "AI Training Work for Engineers"
guide. Plain link, nothing else on the site changes. The mirror box already
exists on Avoltium. Undo: deactivate snippet "TJ360 Avoltium AI-work link".
Dry run by default; --execute installs, then checks home and /jobs/ still load.
"""
import argparse, os, sys, time
import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-deploy/1.0"}
NAME = "TJ360 Avoltium AI-work link"
URL = "https://www.avoltium.in/ai-work-for-engineers/"
CODE = r"""add_filter('the_content', function ($c) {
    if (!in_the_loop() || !is_main_query() || !is_singular(array('post', 'job_listing'))) { return $c; }
    $id = get_the_ID();
    $in = has_term('worldwide-remote-jobs', 'category', $id) || has_term('worldwide-remote-jobs', 'job_listing_category', $id);
    if (!$in) { return $c; }
    $box = '<aside class="tj-av-link" style="margin:24px 0 8px;padding:14px 16px;border:1px solid #d9e2ec;border-left:4px solid #1f6f4a;border-radius:10px;background:#f7faf8;font-size:16px;line-height:1.55">'
         . '<p style="margin:0 0 6px"><strong>New to AI training work?</strong></p>'
         . '<p style="margin:0">Our sister site Avoltium explains how engineers get started, what the work pays and how to prepare. '
         . '<a href="__URL__" target="_blank" rel="noopener">Read the guide for engineers &rarr;</a></p></aside>';
    return $c . $box;
}, 25);
""".replace("__URL__", URL)


def api(method, path, body=None):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def site_ok():
    for p in ("/", "/jobs/", "/job-category/worldwide-remote-jobs/"):
        ok = False
        for _ in range(2):
            try:
                r = requests.get(WP + p, headers=UA, timeout=90)
                ok = r.status_code == 200 and "</html>" in r.text.lower() and "critical error" not in r.text.lower()
                print(f"  {p}: HTTP {r.status_code} {r.elapsed.total_seconds():.1f}s {'OK' if ok else 'PROBLEM'}")
            except requests.RequestException as e:
                print(f"  {p}: no answer {type(e).__name__}")
            if ok:
                break
            time.sleep(15)
        if not ok:
            return False
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--execute", action="store_true"); a = ap.parse_args()
    if not a.execute:
        print(CODE); print("Dry run: nothing changed."); return 0
    if not site_ok():
        print("Site has a problem already; not installing."); return 1
    ex = next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)
    body = {"name": NAME, "code": CODE, "scope": "front-end", "active": True,
            "desc": "Link from remote AI training jobs to Avoltium guide."}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:200]}")
    time.sleep(5)
    if not site_ok():
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
        print("Site problem after install: snippet switched OFF again."); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
