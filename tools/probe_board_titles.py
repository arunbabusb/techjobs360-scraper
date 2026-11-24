"""Read-only: titles and locations on one public job board. Usage: probe_board_titles.py ats token"""
import collections
import sys
import ats_scraper

ats, token = sys.argv[1], sys.argv[2]
rows = {"ashby": ats_scraper._fetch_ashby, "greenhouse": ats_scraper._fetch_greenhouse,
        "lever": ats_scraper._fetch_lever}[ats](token) or []
locs = collections.Counter((r.get("location") or "")[:30] + ("|R" if r.get("work_mode") == "Remote" else "") for r in rows)
print(f"::notice title={token} {len(rows)} jobs, locations::" + "; ".join(f"{k} x{v}" for k, v in locs.most_common(10)))
print(f"::notice title={token} titles::" + "; ".join(sorted({r['title'][:50] for r in rows}))[:3500])
print(f"::notice title={token} apply urls::" + "; ".join(r['apply_url'] for r in rows[:3]))
