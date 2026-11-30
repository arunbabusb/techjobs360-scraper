"""Install the TJ360 Free Job Feeds engine on the live site, safely.

Steps: check the site loads -> save the snippet -> check the site still loads
(switch the snippet off again if not) -> dry-run every source -> switch the
4-hourly schedule on and run the direct company boards once -> final check.

Needs TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD.
Usage: python deploy_free_feeds.py [--no-enable] [--build-only out.php]
"""
import json
import os
import re
import sys
import time

import requests

import ats_scraper

NAME = "TJ360 Free Job Feeds"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_engine", "tj360_free_feeds.php")
CORE = ["mechanical", "civil engineer", "structural", "electrical engineer", "electrical design",
        "process engineer", "manufacturing engineer", "piping", "hvac", "instrumentation",
        "chemical engineer", "mechatronics", "production engineer"]


def build():
    php = re.sub(r"^<\?php\s*", "", open(SRC, encoding="utf-8").read())
    rules = {"exclude": list(ats_scraper.EXCLUDE_TITLE_TOKENS), "core": CORE,
             "rules": [[slug, list(toks)] for slug, toks in ats_scraper.DOMAIN_RULES]}
    companies = [{"ats": c["ats"], "token": c["token"], "name": c.get("name") or c["token"]}
                 for c in json.load(open("ats_companies.json"))
                 if c.get("ats") in ("greenhouse", "lever", "ashby") and c.get("token")]
    return php.replace("__TJ360FF_RULES__", json.dumps(rules)).replace("__TJ360FF_COMPANIES__", json.dumps(companies))


WP = (os.getenv("TECHJOBS_WP_URL") or "https://techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-deploy/1.0"}


def api(method, path, body=None, timeout=60):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=timeout)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def site_ok(label):
    """Home page and jobs page must load fully with the theme's stylesheets (2 tries each)."""
    for path in ("/", "/jobs/"):
        ok, note = False, ""
        for attempt in (1, 2):
            try:
                r = requests.get(f"{WP}{path}", headers=UA, timeout=90)
                body = r.text.lower()
                ok = r.status_code == 200 and "</html>" in body and "critical error" not in body and "stylesheet" in body
                note = f"HTTP {r.status_code} in {r.elapsed.total_seconds():.1f}s"
            except requests.RequestException as e:
                note = f"no answer ({type(e).__name__})"
            if ok:
                break
            time.sleep(20)
        print(f"  [{label}] {path}: {note} {'OK' if ok else 'PROBLEM'}")
        if not ok:
            return False
    return True


def main():
    if "--build-only" in sys.argv:
        out = sys.argv[sys.argv.index("--build-only") + 1]
        open(out, "w", encoding="utf-8").write("<?php\n" + build())
        print(f"built {out}")
        return 0
    if not AUTH[1]:
        print("TECHJOBS_WP_APP_PASSWORD is not set")
        return 1

    if "--if-needed" in sys.argv:
        want = re.search(r"define\( 'TJ360FF_VERSION', '([^']+)'", open(SRC, encoding="utf-8").read()).group(1)
        try:
            st = api("GET", "/tj360ff/v1/status")
            if st.get("version") == want and st.get("enabled"):
                print(f"Engine {want} already installed and switched on; nothing to do.")
                return 0
        except Exception as e:  # noqa: BLE001  (not installed yet)
            print(f"Engine not installed yet ({str(e)[:80]}); installing.")

    print("1) Site check before install")
    if not site_ok("before"):
        print("Site already has a problem; not installing anything.")
        return 1

    print("2) Save snippet")
    code = build()
    snippets = api("GET", "/code-snippets/v1/snippets") or []
    existing = next((s for s in snippets if (s.get("name") or "") == NAME), None)
    body = {"name": NAME, "code": code, "scope": "global", "active": True,
            "desc": "Free job sources every 4 hours, run by the site itself. Installed by deploy_free_feeds.py."}
    saved = api("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved = api("POST", f"/code-snippets/v1/snippets/{saved['id']}", {"active": True})
    sid = saved["id"]
    print(f"  snippet #{sid} active={saved.get('active')}")

    print("3) Site check after install")
    time.sleep(5)
    if not site_ok("after"):
        api("POST", f"/code-snippets/v1/snippets/{sid}", {"active": False})
        print("Site problem after install -> snippet switched OFF again. Nothing else changed.")
        return 1

    print("3b) Move non-India jobs to Worldwide Remote Jobs, clean company ids")
    try:
        print("  dry:", json.dumps(api("POST", "/tj360ff/v1/recat", {"dry": 1}, timeout=240))[:1200])
        print("  done:", json.dumps(api("POST", "/tj360ff/v1/recat", {"dry": 0}, timeout=240))[:600])
    except Exception as e:  # noqa: BLE001
        print(f"  recat ERROR {e}")
    if not site_ok("after-recat"):
        print("Site problem after the tidy; check by hand.")
        return 1

    print("4) Test run of every source (nothing is published)")
    status = api("GET", "/tj360ff/v1/status")
    print(f"  engine {status.get('version')} enabled={status.get('enabled')} wp_cron_disabled={status.get('wp_cron_disabled')}")
    working = 0
    for src in ("ats", "hn", "himalayas", "remoteok", "remotive", "jobicy", "arbeitnow"):
        try:
            r = api("POST", "/tj360ff/v1/run", {"source": src, "dry": 1}, timeout=180)
        except Exception as e:  # noqa: BLE001
            print(f"  {src:10s} ERROR {e}")
            continue
        if r.get("status"):
            print(f"  {src:10s} {r}")
            continue
        working += 1 if r.get("fetched") else 0
        time.sleep(20)  # spread the test runs out so the server stays fast
        print(f"  {src:10s} fetched {r.get('fetched', 0):4d}  new {r.get('new', 0):3d}  direct {r.get('direct', 0):3d}  "
              f"skipped {json.dumps(r.get('skipped', {}))}")
        for ex in r.get("examples", [])[:3]:
            print(f"               e.g. {ex}")
    if working < 3:
        print(f"Only {working} sources returned jobs; leaving the schedule OFF.")
        return 1

    if "--no-enable" in sys.argv:
        print("Schedule left OFF (--no-enable).")
        return 0

    print("5) Switch on the 4-hourly schedule and run the direct company boards once")
    print(" ", api("POST", "/tj360ff/v1/enable", {"on": 1}))
    r = api("POST", "/tj360ff/v1/run", {"source": "ats"}, timeout=240)
    print(f"  ats: added {r.get('added')} (direct {r.get('direct')}), e.g. {r.get('examples', [])[:3]}")

    print("6) Final site check")
    if not site_ok("final"):
        api("POST", "/tj360ff/v1/enable", {"on": 0})
        api("POST", f"/code-snippets/v1/snippets/{sid}", {"active": False})
        print("Site problem -> schedule and snippet switched OFF.")
        return 1
    print("Done.", json.dumps(api("GET", "/tj360ff/v1/status"), indent=1)[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
