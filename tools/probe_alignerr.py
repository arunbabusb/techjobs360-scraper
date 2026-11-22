import json, re, urllib.request, urllib.error
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128 Safari/537.36"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", u
    except Exception as e:
        return type(e).__name__, "", u
for u in ("https://job-boards.greenhouse.io/alignerr", "https://www.alignerr.com/jobs", "https://boards.greenhouse.io/alignerr",
          "https://api.greenhouse.io/v1/boards/alignerr/jobs", "https://boards-api.greenhouse.io/v1/boards/labelbox/jobs"):
    st, body, final = get(u)
    links = sorted(set(re.findall(r'href="([^"]*(?:/jobs?/|/job/)[^"]+)"', body)))
    nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body, re.S)
    rx = re.findall(r'"(?:boardToken|board_token|urlToken|token)"\s*:\s*"([^"]+)"', body)
    print(u, "->", st, final, len(body), "bytes;", len(links), "job links; e.g.", links[:4], "; next_data", bool(nd), "; tokens", rx[:5])
    if "alignerr.com/jobs" in u and body:
        print("   titles:", re.findall(r'<h[23][^>]*>([^<]{5,80})</h[23]>', body)[:8])
