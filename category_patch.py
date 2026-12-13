"""Temporary read-only audit of every public category page."""
import re
import time

import requests

from job_quality import UA, WP


def get(url):
    for _ in range(3):
        r = requests.get(url, headers=UA, timeout=90)
        if r.status_code < 500:
            return r
        time.sleep(15)
    return r


for kind in ("categories", "job-categories"):
    terms = get(f"{WP}/wp-json/wp/v2/{kind}?per_page=100&_fields=slug,count,link").json()
    for t in terms:
        if kind == "job-categories" and not t.get("count"):
            continue
        r = get(t["link"] + f"?v={int(time.time())}")
        ages = re.findall(r"(\d+ (?:m|h|d|w) ago)", r.text)[:2]
        n = re.search(r'tj360c-count">([\d,]+) listing', r.text)
        print(f"AUDIT|{kind}|{t['slug']}|{r.status_code}|count={t.get('count')}|shown={n.group(1) if n else '-'}|{ages}")
        time.sleep(1.5)
