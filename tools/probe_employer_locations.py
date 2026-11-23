"""Read-only: location strings and US-only hits on the three remote employer boards."""
import collections
import remote_ai_jobs as r
import ats_scraper
for b in r.EMPLOYER_BOARDS:
    rows = r.fetch_employer(b)
    locs = collections.Counter((x.get("location") or "")[:40] + ("|R" if x.get("work_mode") == "Remote" else "") for x in rows)
    print(f"::notice title={b['name']} locations::" + "; ".join(f"{k} x{v}" for k, v in locs.most_common(12)))
    blocked = []
    for x in rows:
        d = x.get("description") or ""
        t = r.html_text(d) if "<" in d else d
        m = r.BODY_BLOCK_RE.search(t[:6000])
        if m:
            blocked.append(m.group(0)[:30])
    print(f"::notice title={b['name']} body blocks::{len(blocked)}: " + "; ".join(collections.Counter(blocked).keys())[:400])
