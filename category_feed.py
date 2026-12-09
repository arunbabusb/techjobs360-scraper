#!/usr/bin/env python3
"""Install the snippet that makes city/MNC/fresher/company category pages list current job_listings."""
import re
import time

import requests

from job_quality import UA, WP, install

PAGES = ["mnc-tech-jobs", "bangalore-tech-jobs", "hyderabad-tech-jobs", "pune-tech-jobs", "delhi-ncr-tech-jobs",
         "mumbai-tech-jobs", "remote-tech-jobs", "off-campus-drives-2026", "tcs-jobs", "infosys-jobs"]


def show(label):
    for s in PAGES:
        r = requests.get(f"{WP}/category/{s}/?v={int(time.time())}", headers=UA, timeout=90)
        m = re.search(r'tj360c-count">([\d,]+) listing', r.text)
        ages = re.findall(r'(\d+ (?:d|h|m|w) ago|Today|Yesterday)', r.text)[:3]
        print(f"[{label}] {s}: HTTP {r.status_code}, {m.group(1) if m else '?'} listings, newest: {ages}")


show("before")
install("TJ360 - category pages show current jobs", open("snippets/category_feed.php").read(),
        "City, MNC, off-campus and company category pages list current job listings. Switch off to undo.")
show("after")
