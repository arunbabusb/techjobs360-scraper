#!/usr/bin/env python3
"""Job category terms (job_listing_category): list every term, empty ones too. 'list' is read-only."""
import json
import sys

from job_quality import all_pages

terms = all_pages("/wp/v2/job-categories", {"hide_empty": "false", "_fields": "id,name,slug,parent,count"})
by_id = {t["id"]: t for t in terms}
print(f"{len(terms)} job category terms")
for t in sorted(terms, key=lambda t: (by_id.get(t['parent'], t)['name'].lower(), t['parent'] != 0, t['name'].lower())):
    print(f"TERM {t['id']:>5} | {t['name']} | {t['slug']} | parent={t['parent']} | count={t['count']}")
json.dump(terms, open("stats/category_terms.json", "w"), indent=1)
