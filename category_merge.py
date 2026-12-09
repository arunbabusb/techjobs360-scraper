#!/usr/bin/env python3
"""Merge duplicate job category terms. Dry run unless 'apply' is given.

Populated duplicates: every job moves to the canonical term, the old term is deleted only after it counts 0.
Empty duplicates: deleted (children first moved under the canonical term). Old categories per job are saved
in stats/category_merge_backup.json. Distinct disciplines (Oil & Gas, Mechanical Design, HVAC, Aerospace...) are kept.
"""
import json
import sys
import time

from job_quality import all_pages, api, healthy


def api_retry(method, path, body=None, params=None):
    """The site's firewall sometimes answers 403 to a burst of writes: wait and try again."""
    for attempt in range(6):
        try:
            return api(method, path, body, params)
        except RuntimeError as e:
            if (": 403 " in str(e) or ": 429 " in str(e)) and attempt < 5:
                print(f"  firewall said no ({str(e)[:40]}), waiting {45 * (attempt + 1)}s")
                time.sleep(45 * (attempt + 1))
                continue
            raise

APPLY = sys.argv[1:] == ["apply"]
# source id -> canonical id
MERGE = {813: 812, 814: 812,      # Chemical & Process, Manufacturing & Production -> Process & Manufacturing
         811: 810, 393: 810,      # Structural Engineering, Civil Engineering -> Civil & Structural
         264: 779,                # Electrical Engineering -> Electrical & Electronics
         781: 791}                # Clean Energy & Renewables -> Energy & Renewables
# empty duplicates to delete: id -> canonical they duplicate
EMPTY = {24: 403, 25: 403,        # Clean Energy & Core Engineering (x2)
         253: 85, 31: 85, 67: 85, 807: 85,   # Cloud, DevOps, DevOps & Cloud, second Cloud & DevOps
         30: 84,                  # Data Science -> Data Science & AI
         86: 808, 69: 808}        # Product & Design (2nd), Product & Management
REPARENT = {402: 85, 387: 85}     # children of the second Cloud & DevOps

terms = {t["id"]: t for t in all_pages("/wp/v2/job-categories", {"hide_empty": "false", "_fields": "id,name,slug,parent,count"})}
need = set(MERGE) | set(MERGE.values()) | set(EMPTY) | set(EMPTY.values()) | set(REPARENT)
missing = sorted(need - set(terms))
if missing:
    sys.exit(f"Terms not found, nothing done: {missing}")
for s, t in EMPTY.items():
    if terms[s]["count"]:
        sys.exit(f"Term {s} {terms[s]['name']} is not empty ({terms[s]['count']}); nothing done.")
print("APPLY" if APPLY else "DRY RUN")
if APPLY and not healthy("before"):
    sys.exit("Site not healthy; nothing changed.")

backup, moved = {}, 0
for src, dst in MERGE.items():
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish,draft,pending,private", "job-categories": src, "_fields": "id,job-categories"})
    print(f"{terms[src]['name']} ({src}) -> {terms[dst]['name']} ({dst}): {len(jobs)} jobs")
    for j in jobs:
        old = j["job-categories"]
        new = sorted(set(x for x in old if x != src) | {dst})
        backup[j["id"]] = old
        if APPLY:
            json.dump(backup, open("stats/category_merge_backup.json", "w"))
            api_retry("POST", f"/wp/v2/job-listings/{j['id']}", {"job-categories": new})
            time.sleep(1.5)
        moved += 1
if APPLY:
    for c, p in REPARENT.items():
        api_retry("POST", f"/wp/v2/job-categories/{c}", {"parent": p})
        print(f"moved {terms[c]['name']} under {terms[p]['name']}")
    for src in list(MERGE) + list(EMPTY):
        left = api("GET", f"/wp/v2/job-categories/{src}", params={"_fields": "count"}).json()["count"]
        if left:
            print(f"KEPT {terms[src]['name']} ({src}): still {left} jobs"); continue
        api_retry("DELETE", f"/wp/v2/job-categories/{src}", params={"force": "true"})
        print(f"deleted {terms[src]['name']} ({src})")
    try:
        from job_quality import purge
        purge()
    except Exception as e:
        print("cache purge:", str(e)[:100])
    time.sleep(5)
    print("site healthy after:", healthy("after"))
else:
    print(f"{moved} jobs would move; empty duplicates that would be deleted: "
          + ", ".join(f"{terms[s]['name']} ({s})" for s in EMPTY))
