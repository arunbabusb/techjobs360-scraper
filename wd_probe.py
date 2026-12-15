#!/usr/bin/env python3
"""Why can't the employer description be fetched for some job pages?

For job pages that still say "The employer's posting has the full description",
read the posting the same way the scraper does and record what the employer's
site answered (status code, start of the reply). Uses the site's own honest
User-Agent only. Writes stats/wd_probe.json. Changes nothing on the site.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from collections import Counter

from refetch_job_descriptions import PLACEHOLDER, UA, _listings, _text, detail_endpoints


def hit(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    rows = []
    for item in _listings():
        raw = (item.get("content") or {}).get("raw") or ""
        if PLACEHOLDER not in raw:
            continue
        apply_url = str((item.get("meta") or {}).get("_application") or "").strip()
        eps = detail_endpoints(apply_url)
        row = {"id": item["id"], "host": urllib.parse.urlparse(apply_url).netloc,
               "apply_url": apply_url, "endpoint": eps[0] if eps else ""}
        if eps:
            code, body = hit(eps[0])
            n = 0
            if code == 200:
                try:
                    n = len(_text((json.loads(body).get("jobPostingInfo") or {}).get("jobDescription") or ""))
                except Exception:
                    pass
            row.update(status=code, desc_chars=n, reply=" ".join(body[:200].split()))
        rows.append(row)
        if len(rows) >= limit:
            break
    summary = {"status": dict(Counter(str(r.get("status")) for r in rows)),
               "with_text": sum(1 for r in rows if r.get("desc_chars", 0) > 200)}
    os.makedirs("stats", exist_ok=True)
    json.dump({"summary": summary, "rows": rows}, open("stats/wd_probe.json", "w"), indent=1)
    print(json.dumps(summary))
    for r in rows:
        print(r.get("status"), r.get("desc_chars"), r["host"], r["endpoint"][-90:], "|", r.get("reply", "")[:120])


if __name__ == "__main__":
    main()
