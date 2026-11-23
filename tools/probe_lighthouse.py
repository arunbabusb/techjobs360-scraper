"""Read-only: run Lighthouse (the engine behind PageSpeed Insights) on key pages, mobile and desktop.

Used because the keyless PageSpeed API returns 429. Prints one ::notice:: per run.
"""
import json
import subprocess
import sys

PAGES = sys.argv[1:] or [
    "https://www.techjobs360.com/",
    "https://www.techjobs360.com/jobs/",
    "https://www.techjobs360.com/job/data-engineer-remote-at-prolific/",
]
for url in PAGES:
    for strategy in ("mobile", "desktop"):
        cmd = ["npx", "-y", "lighthouse@12.2.1", url, "--output=json", "--output-path=/tmp/lh.json", "--quiet",
               "--only-categories=performance", "--chrome-flags=--headless=new --no-sandbox"]
        if strategy == "desktop":
            cmd.append("--preset=desktop")
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            lh = json.load(open("/tmp/lh.json"))
        except Exception as e:  # noqa: BLE001
            print(f"::notice title=LH {strategy} {url}::failed: {str(e)[:150]}")
            continue
        a = lh["audits"]
        score = round((lh["categories"]["performance"]["score"] or 0) * 100)
        m = {k.split("-")[0] + k.split("-")[-1][:1]: a[k].get("displayValue") for k in (
            "first-contentful-paint", "largest-contentful-paint", "total-blocking-time",
            "cumulative-layout-shift", "speed-index")}
        opps = sorted((((v.get("details") or {}).get("overallSavingsMs") or 0), v.get("title"))
                      for v in a.values() if (v.get("details") or {}).get("type") == "opportunity")
        opps = [f"{t} {int(ms)}ms" for ms, t in reversed(opps) if ms >= 150][:6]
        third = a.get("third-party-summary", {}).get("details", {}).get("items", [])
        def ent(i):
            e = i.get("entity")
            return e if isinstance(e, str) else (e or {}).get("text") if isinstance(e, dict) else str(e)
        third = [f"{ent(i)} {int(i.get('blockingTime') or 0)}ms/{int((i.get('transferSize') or 0) / 1024)}KB"
                 for i in sorted(third, key=lambda i: -(i.get("blockingTime") or 0))[:5]]
        lcp = ((a.get("largest-contentful-paint-element", {}).get("details", {}).get("items") or [{}])[0])
        lcp_txt = json.dumps(lcp)[:160]
        weight = a.get("total-byte-weight", {}).get("displayValue")
        print(f"::notice title=LH {strategy} {score} {url}::{json.dumps(m)} | {weight} | fixes: {'; '.join(opps)}"
              f" | 3rd: {'; '.join(third)} | LCP el: {lcp_txt}")
