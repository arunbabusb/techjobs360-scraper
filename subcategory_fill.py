#!/usr/bin/env python3
"""File current job listings under the narrower category pages (HVAC, Chemical, Internships...).

The engine only files jobs under the broad headings, so these pages never got new ones. This reads the
title of each listing from the last 45 days and ADDS the matching category; nothing is removed.
Dry run unless --apply. Every addition is recorded in subcategory_ledger.json (undo: remove that term).
At most CAP updates per category per run, to be gentle with the host and Google's daily indexing quota.
"""
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

from job_quality import api

CAP = 12
LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "subcategory_ledger.json")
RULES = {  # job category slug: title pattern
    "engineering-management": r"\bengineering manager\b|\bmanager,? (software |platform )?engineering\b|"
                              r"\bdirector,? (of )?engineering\b|\bhead of engineering\b",
    "hard-tech-engineering": r"\b(embedded|firmware|vlsi|fpga|asic|semiconductor|robotics|mechatronics)\b",
    "electronics-hardware": r"\b(electronics|hardware|pcb|analog|vlsi|battery management)\b",
    "power-systems-utilities": r"\b(power systems?|transformers?|substation|switchgear|transmission line)\b",
    "chemical-process-process-manufacturing": r"\b(chemical|process (design |safety )?engineer|refinery|polymer|coating)\b",
    "hvac-building-services": r"\b(hvac|mep|chillers?|building services)\b",
    "internships": r"\b(intern|internship|apprentice|trainee)\b",
    "product-management-product-design-2": r"\b(product manager|product management|product owner|product designer)\b",
}


def wanted(title, rules=RULES):
    # match the role only: the employer ("at Analog Devices", "at Tata Electronics") must not decide
    t = re.sub(r"\bbusiness process\b", "business", title.lower().rsplit(" at ", 1)[0])
    return [slug for slug, pattern in rules.items() if re.search(pattern, t)]


def listings(days=45):
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    for page in range(1, 41):
        r = api("GET", "/wp/v2/job-listings", params={"per_page": 100, "page": page, "after": since,
                "orderby": "date", "order": "desc", "_fields": "id,title,job-categories"})
        rows = r.json()
        if not isinstance(rows, list) or not rows:
            return
        yield from rows
        if len(rows) < 100:
            return
        time.sleep(2)


def main(apply):
    ids = {c["slug"]: c["id"] for c in api("GET", "/wp/v2/job-categories", params={"per_page": 100}).json()}
    ledger = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {}
    done = {s: 0 for s in RULES}
    found = {s: 0 for s in RULES}
    failed = 0
    for j in listings():
        title = html.unescape(j["title"]["rendered"])
        have = list(j.get("job-categories") or [])
        add = []
        for slug in wanted(title):
            if slug not in ids:
                continue
            found[slug] += 1
            if ids[slug] not in have and done[slug] < CAP:
                add.append(slug)
        if not add:
            continue
        for slug in add:
            done[slug] += 1
        print(f"{'ADD' if apply else 'would add'} #{j['id']} {title[:70]} -> {', '.join(add)}")
        if not apply:
            continue
        r = api("POST", f"/wp/v2/job-listings/{j['id']}", {"job-categories": have + [ids[s] for s in add]})
        if r.status_code == 200:
            ledger.setdefault(str(j["id"]), []).extend(ids[s] for s in add)
            json.dump(ledger, open(LEDGER, "w"), indent=1)
        else:
            failed += 1
            print(f"  failed: HTTP {r.status_code}")
            if failed >= 5:
                sys.exit("Five updates failed; stopping.")
        time.sleep(3)
    print("\ncategory | matching listings | " + ("added" if apply else "would add"))
    for s in RULES:
        print(f"SUM|{s}|{found[s]}|{done[s]}")


if __name__ == "__main__":
    main("--apply" in sys.argv)
