#!/usr/bin/env python3
"""HTML entities stored in job titles. No argument = read-only report; 'fix' = install guard snippet and clean old titles."""
import re
import sys
from collections import Counter

from job_quality import all_pages, api, install

ENT = re.compile(r"&(#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);")


def report():
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish", "context": "edit", "_fields": "id,date,title"})
    bad = [j for j in jobs if ENT.search(j["title"]["raw"])]
    print(f"{len(bad)} of {len(jobs)} published titles hold HTML entities.")
    print("Entities:", Counter(m for j in bad for m in ENT.findall(j["title"]["raw"])).most_common())
    print("By day:", sorted(Counter(j["date"][:10] for j in bad).items())[-14:])
    for j in bad[:10]:
        print(" ", j["id"], j["title"]["raw"])


if sys.argv[1:] == ["fix"]:
    install("TJ360 - clean job titles", open("snippets/title_entities.php").read(),
            "Stops &amp; and similar being stored in job titles. Old titles kept in _tj360_title_before. Switch off to undo the guard.")
    print(api("POST", "/tj360/v1/title-clean").json())
report()
