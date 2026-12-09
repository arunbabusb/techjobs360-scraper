#!/usr/bin/env python3
"""Install the snippet that adds current jobs to the city/MNC/fresher/company category pages, file the
existing jobs, and check every page. If any page lost listings or the site is unhealthy, the snippet is switched off."""
import re
import sys
import time

import requests

from job_quality import UA, WP, api, install

PAGES = ["mnc-tech-jobs", "bangalore-tech-jobs", "hyderabad-tech-jobs", "pune-tech-jobs", "delhi-ncr-tech-jobs",
         "mumbai-tech-jobs", "remote-tech-jobs", "off-campus-drives-2026", "tcs-jobs", "infosys-jobs"]
NAME = "TJ360 - category pages add current jobs"


def show(label):
    out = {}
    for s in PAGES:
        r = requests.get(f"{WP}/category/{s}/?v={int(time.time())}", headers=UA, timeout=90)
        m = re.search(r'tj360c-count">([\d,]+) listing', r.text)
        n = int(m.group(1).replace(",", "")) if m else -1
        ages = re.findall(r'(\d+ (?:d|h|m|w) ago|Today|Yesterday)', r.text)[:3]
        print(f"[{label}] {s}: HTTP {r.status_code}, {n} listings, newest: {ages}")
        out[s] = (r.status_code, n)
    return out


before = show("before")
install(NAME, open("snippets/category_feed.php").read(),
        "Adds current job listings to city, MNC, remote, off-campus and company category pages next to the old posts. Switch off to undo.")
time.sleep(6)
print("backfill:", api("POST", "/tj360/v1/cat-backfill").json())
time.sleep(5)
after = show("after")
bad = [s for s in PAGES if after[s][0] != 200 or after[s][1] < before[s][1]]
if bad:
    snip = next(x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == NAME)
    api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"active": False})
    sys.exit(f"PROBLEM: {bad} got worse; snippet switched off again.")
print("All pages kept or gained listings.")
