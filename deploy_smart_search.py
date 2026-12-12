#!/usr/bin/env python3
"""Install, check or switch off the smart job search on TechJobs360.

--install : save server_engine/tj360_smart_search.php as a Code Snippets snippet,
            then check the live site. If a page breaks or the search does not
            behave, the snippet is switched off again and this exits non-zero.
--verify  : run the live checks only (no credentials needed).
--off     : switch the snippet off and clear the page cache.
--build-only PATH : write the snippet's PHP to PATH, for `php -l` in CI.

The checks are made against the public site, as a visitor would see it:
  * every page loads, with no PHP "critical error";
  * the filter chips are on the homepage (the snippet is running);
  * a search that finds nothing says so, not "There are currently no vacancies.";
  * choosing a category on the homepage changes the jobs shown;
  * the Location chip is there, and India and Worldwide give different jobs.
Top results for a few searches are printed for a person to read in the log.
"""
import argparse
import html
import os
import re
import sys
import time

import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 TechJobs360-deploy/1.0"}
NAME = "TJ360 Smart Job Search"
SRC = "server_engine/tj360_smart_search.php"
HOME = "/"


def build():
    return open(SRC, encoding="utf-8").read()


def api(method, path, body=None):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def page(path, **params):
    # A fresh query string per request, so the check never reads a stale cached copy.
    params["tjcheck"] = str(time.time())
    r = requests.get(WP + path, params=params, headers=UA, timeout=90)
    return r.status_code, r.text


def healthy(code, body):
    low = body.lower()
    return code == 200 and "</html>" in low and "critical error" not in low


def listing_ids(body):
    return re.findall(r"post-(\d+) [^\"]*job_listing", body)


def titles(body, n=5):
    out = []
    for block in re.split(r'(?=class="post-\d+ [^"]*job_listing)', body)[1:]:
        m = re.search(r"<h[23][^>]*>(.*?)</h[23]>", block, re.S)
        if m:
            out.append(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip())
        if len(out) >= n:
            break
    return out


def first_populated_category(body):
    """A category from the homepage dropdown that has jobs (after the snippet,
    the dropdown only offers those; this also proves the pruning ran)."""
    m = re.search(r'<select[^>]*name="search_category".*?</select>', body, re.S)
    if not m:
        return None, None, 0
    opts = re.findall(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', m.group(0), re.S)
    return (opts[0][0], html.unescape(re.sub(r"<[^>]+>", "", opts[0][1])).strip(), len(opts)) if opts else (None, None, 0)


def verify():
    ok = True

    code, home = page(HOME)
    good = healthy(code, home)
    print(f"  homepage loads: {'OK' if good else f'PROBLEM (HTTP {code})'}")
    ok &= good
    chips = "tj360ss-chips" in home
    print(f"  filter chips on homepage: {'OK' if chips else 'MISSING (snippet not running?)'}")
    ok &= chips
    base = listing_ids(home)

    code, body = page(HOME, search_keywords="zzqxjv")
    good = healthy(code, body) and "No jobs match your search." in body and "There are currently no vacancies" not in body
    print(f"  empty search explains itself: {'OK' if good else 'PROBLEM'}")
    ok &= good

    cat, name, n = first_populated_category(home)
    if cat:
        code, body = page(HOME, search_category=cat)
        got = listing_ids(body)
        good = healthy(code, body) and got != base
        print(f"  category filter on homepage ('{name}', {len(got)} shown; dropdown has {n} categories): "
              f"{'OK' if good else 'PROBLEM: same jobs as with no filter'}")
        ok &= good
    else:
        print("  category filter: no category dropdown found on the homepage (not checked)")

    code_in, india = page(HOME, where="india")
    code_w, world = page(HOME, where="world")
    in_ids, w_ids = listing_ids(india), listing_ids(world)
    good = healthy(code_in, india) and healthy(code_w, world) and in_ids and w_ids and in_ids != w_ids and 'name="where"' in home
    print(f"  Location chip (India {len(in_ids)} shown, Worldwide {len(w_ids)} shown): "
          f"{'OK' if good else 'PROBLEM: missing, empty, or both lists the same'}")
    ok &= bool(good)

    for params in ({"search_keywords": "python"}, {"search_keywords": "java"}, {"search_keywords": "nurse"},
                   {"search_location": "Bengaluru"}, {"where": "bangalore"}, {"level": "entry"}, {"level": "senior"},
                   {"posted": "1"}, {"remote": "1"}):
        code, body = page(HOME, **params)
        good = healthy(code, body)
        ok &= good
        label = ", ".join(f"{k}={v}" for k, v in params.items())
        print(f"  [{label}] {'' if good else 'PROBLEM '}{len(listing_ids(body))} shown")
        for t in titles(body):
            print(f"      - {t}")

    code, body = page("/jobs/")
    good = healthy(code, body)
    print(f"  /jobs/ board loads: {'OK' if good else 'PROBLEM'}")
    ok &= good
    return ok


def find_snippet():
    return next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)


def purge():
    try:
        requests.post(f"{WP}/wp-json/litespeed/v1/purge_all", auth=AUTH, headers=UA, timeout=30)
    except requests.RequestException as e:
        print(f"  cache purge not available ({type(e).__name__}); pages refresh as the cache expires")


def install():
    code, body = page(HOME)
    if not healthy(code, body):
        print("Homepage not healthy before the change; nothing installed.")
        return 1
    ex = find_snippet()
    snip = {"name": NAME, "code": build().split("<?php", 1)[-1], "scope": "global", "active": True,
            "desc": "Whole-word, best-first job search; working category, date, type and remote filters; "
                    "helpful empty results. Source: server_engine/tj360_smart_search.php"}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", snip)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:300]}")
    if not s.get("active"):
        print("Code Snippets refused to activate it; nothing changed on the site.")
        return 1
    time.sleep(8)
    print("Checking the live site:")
    if verify():
        print("\nInstalled and working.")
        return 0
    api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
    purge()
    print("\nA check failed, so the snippet was switched OFF again. The site is back to how it was.")
    return 1


def off():
    ex = find_snippet()
    if not ex:
        print("No snippet named", NAME)
        return 0
    api("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
    purge()
    print(f"snippet #{ex['id']} switched off")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--build-only", default="")
    a = ap.parse_args()
    if a.build_only:
        open(a.build_only, "w", encoding="utf-8").write(build())
        return 0
    if a.install:
        return install()
    if a.off:
        return off()
    if a.verify:
        print("Checking the live site:")
        return 0 if verify() else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
