#!/usr/bin/env python3
"""Let the existing snippet 'TJ360 - category pages include new jobs' also match job listings that carry the
page's own category (MNC, Off-Campus...). One line added; old code saved in stats/; reverted if any page gets worse."""
import re
import sys
import time

import requests

from job_quality import UA, WP, api, healthy, purge

NAME = "TJ360 - category pages include new jobs"
PAGES = ["mnc-tech-jobs", "bangalore-tech-jobs", "hyderabad-tech-jobs", "pune-tech-jobs", "delhi-ncr-tech-jobs",
         "mumbai-tech-jobs", "remote-tech-jobs", "off-campus-drives-2026", "tcs-jobs", "infosys-jobs"]
ANCHOR = "    if ( $r['loc'] ) {"
ADD = ("    $or[] = $wpdb->prepare( \"EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr2 WHERE tr2.object_id = {$wpdb->posts}.ID "
       "AND tr2.term_taxonomy_id = %d )\", (int) $q->get( 'tj360_cat_tt' ) );   // jobs filed under this very category\n")


def show(label):
    out = {}
    for s in PAGES:
        r = requests.get(f"{WP}/category/{s}/?v={int(time.time())}", headers=UA, timeout=90)
        m = re.search(r'tj360c-count">([\d,]+) listing', r.text)
        n = int(m.group(1).replace(",", "")) if m else -1
        print(f"[{label}] {s}: HTTP {r.status_code}, {n} listings, newest: {re.findall(r'(\d+ (?:d|h|m|w) ago)', r.text)[:3]}")
        out[s] = (r.status_code, n)
    return out


snips = api("GET", "/code-snippets/v1/snippets").json()
snip = next((x for x in snips if x.get("name") == NAME), None)
if not snip:
    sys.exit(f"Snippet '{NAME}' not found; nothing changed.")
old = snip["code"]
print(f"snippet #{snip['id']} active={snip.get('active')}, {len(old)} bytes")
if ADD.strip() in old:
    sys.exit("Already patched; nothing to do.")
if old.count(ANCHOR) != 1:
    sys.exit(f"Anchor line found {old.count(ANCHOR)} times; nothing changed.")
open("stats/category_snippet_backup.php", "w").write(old)
before = show("before")
if not healthy("before"):
    sys.exit("Site not healthy; nothing changed.")
api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"code": old.replace(ANCHOR, ADD + ANCHOR)})
purge()
time.sleep(6)
after = show("after")
ok = healthy("after") and all(after[s][0] == 200 and after[s][1] >= before[s][1] for s in PAGES)
if not ok:
    api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"code": old})
    purge()
    sys.exit("PROBLEM: a page got worse or the site was unhealthy; the old code was put back.")
print("Patched and checked: every page kept or gained listings.")
