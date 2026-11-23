"""Read-only: is LiteSpeed serving cached pages? Two requests per page, cache headers and time to first byte."""
import time
import urllib.request

UA = "Mozilla/5.0 (Linux; Android 11; moto g power (2022)) AppleWebKit/537.36 Chrome/128 Mobile Safari/537.36"
for url in ("https://www.techjobs360.com/", "https://www.techjobs360.com/jobs/",
            "https://www.techjobs360.com/job/data-engineer-remote-at-prolific/",
            "https://www.techjobs360.com/category/worldwide-remote-jobs/"):
    res = []
    for n in range(2):
        t = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=60) as r:
            r.read(1)
            ttfb = int((time.time() - t) * 1000)
            h = r.headers
            res.append(f"{ttfb}ms cache={h.get('x-litespeed-cache')} ctrl={h.get('x-litespeed-cache-control')} "
                       f"cc={h.get('cache-control')} vary={h.get('vary')}")
    print(f"::notice title=cache {url}::" + " || ".join(res))
