#!/usr/bin/env python3
"""TechJobs360 -> Avoltium learning box on job pages.

Core engineering jobs (mechanical, process, civil, electrical, energy...) get a box
linking to Avoltium's Mechanical Engineering Learning Path; software/data/AI/cloud jobs get
the AI for Engineers Learning Path. Remote AI training jobs keep their own box. Plain links.
Undo: deactivate snippet "TJ360 Avoltium learning box". Dry run by default; --execute installs,
then checks the site still loads and switches the snippet off if it does not.
"""
import argparse, os, sys, time
import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-deploy/1.0"}
NAME = "TJ360 Avoltium learning box"
CODE = r"""add_filter('the_content', function ($c) {
    if (!in_the_loop() || !is_main_query() || !is_singular('job_listing')) { return $c; }
    $id = get_the_ID();
    if (has_term('worldwide-remote-jobs', 'job_listing_category', $id) || has_term('worldwide-remote-jobs', 'category', $id)) { return $c; }
    $core = array('core-engineering','mechanical-engineering','process-manufacturing','civil-structural-2','electrical-electronics','energy-renewables','chemical-process','manufacturing-production','mechanical-design-rd','civil-engineering','electrical-engineering','structural-engineering','civil-structural','hvac-building-services','oil-gas-engineering','aerospace-automotive','clean-energy-renewables','power-systems-utilities','electronics-hardware');
    $soft = array('data-science-ai','cloud-devops','backend-development','full-stack-development','software-engineering','qa-automation-testing','frontend-development','android-mobile-developer');
    if (has_term($core, 'job_listing_category', $id) || has_term($core, 'category', $id)) {
        $h = 'Build the skills this job asks for';
        $t = 'Free, step-by-step Mechanical Engineering Learning Path on our sister site Avoltium: thermodynamics, fluids, machine design and simulation, in the right order.';
        $u = 'https://www.avoltium.in/mechanical-engineering-learning-path/';
        $l = 'Open the Mechanical Engineering path';
    } elseif (has_term($soft, 'job_listing_category', $id) || has_term($soft, 'category', $id)) {
        $h = 'Level up with AI';
        $t = 'Free AI for Engineers Learning Path on our sister site Avoltium: Python first, then machine learning and deep learning, chosen for working professionals.';
        $u = 'https://www.avoltium.in/ai-for-engineers-learning-path/';
        $l = 'Open the AI for Engineers path';
    } else { return $c; }
    $box = '<aside class="tj-av-learn" style="margin:24px 0 8px;padding:14px 16px;border:1px solid #d9e2ec;border-left:4px solid #1f6f4a;border-radius:10px;background:#f7faf8;font-size:16px;line-height:1.5">'
         . '<p style="margin:0 0 6px"><strong>' . esc_html($h) . '</strong></p>'
         . '<p style="margin:0">' . esc_html($t) . ' <a href="' . esc_url($u) . '" target="_blank" rel="noopener">' . esc_html($l) . ' &rarr;</a></p></aside>';
    return $c . $box;
}, 26);
"""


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
            "desc": "Learning-path box on job pages linking to Avoltium."}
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
