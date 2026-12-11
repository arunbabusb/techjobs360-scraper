"""Read-only: Google PageSpeed Insights (Lighthouse) for key pages, mobile and desktop.

Writes stats/pagespeed.json and prints one ::notice:: per page/strategy (run logs
can't be read from the review session). Uses the public API without a key.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

PAGES = sys.argv[1:] or [
    "https://www.techjobs360.com/",
    "https://www.techjobs360.com/jobs/",
    "https://www.techjobs360.com/category/worldwide-remote-jobs/",
]
API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?"
out = []
for url in PAGES:
    for strategy in ("mobile", "desktop"):
        params = {"url": url, "strategy": strategy, "category": "performance"}
        key = os.getenv("PSI_KEY", "").strip()
        data = None
        for attempt in range(3):
            # With a Google API key the shared keyless quota (often used up) doesn't apply;
            # if the key isn't enabled for PageSpeed, the next try goes without it.
            q = urllib.parse.urlencode({**params, **({"key": key} if key and attempt < 2 else {})})
            try:
                with urllib.request.urlopen(API + q, timeout=120) as r:
                    data = json.loads(r.read())
                break
            except Exception as e:  # noqa: BLE001
                err = str(e)[:120]
                time.sleep(20)
        if not data:
            print(f"::notice title=PSI {strategy} {url}::failed: {err}")
            out.append({"url": url, "strategy": strategy, "error": err})
            continue
        lh = data["lighthouseResult"]
        a = lh["audits"]
        score = round((lh["categories"]["performance"]["score"] or 0) * 100)
        m = {k: a[k].get("displayValue") for k in ("first-contentful-paint", "largest-contentful-paint",
                                                   "total-blocking-time", "cumulative-layout-shift", "speed-index")}
        opps = sorted(((v.get("details") or {}).get("overallSavingsMs") or 0, k, v.get("title"))
                      for k, v in a.items() if (v.get("details") or {}).get("type") == "opportunity")
        opps = [f"{t} ({int(ms)} ms)" for ms, k, t in reversed(opps) if ms >= 100][:6]
        third = a.get("third-party-summary", {}).get("details", {}).get("items", [])
        third = [f"{(i.get('entity') if isinstance(i.get('entity'), str) else (i.get('entity') or {}).get('text'))}: "
                 f"{int(i.get('blockingTime') or 0)} ms blocking, {int((i.get('transferSize') or 0) / 1024)} KB"
                 for i in sorted(third, key=lambda i: -(i.get("blockingTime") or 0))[:5]]
        lcp_el = (a.get("largest-contentful-paint-element", {}).get("details", {}).get("items") or [{}])
        rec = {"url": url, "strategy": strategy, "score": score, "metrics": m, "opportunities": opps,
               "third_party": third, "field": (data.get("loadingExperience") or {}).get("overall_category")}
        out.append(rec)
        print(f"::notice title=PSI {strategy} {score} {url}::{json.dumps(m)} | fixes: {'; '.join(opps)} | 3rd party: {'; '.join(third)}")
os.makedirs("stats", exist_ok=True)
json.dump({"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": out},
          open("stats/pagespeed.json", "w"), indent=1)
