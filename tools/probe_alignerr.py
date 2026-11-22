import json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128 Safari/537.36"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")
print("ROBOTS:", get("https://www.alignerr.com/robots.txt")[:600].replace("\n", " | "))
body = get("https://www.alignerr.com/jobs")
nd = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body, re.S).group(1))
found = []
def walk(o, path):
    if isinstance(o, list) and o and isinstance(o[0], dict) and ("title" in o[0] or "name" in o[0]) and len(o) > 5:
        found.append((path, len(o), o[0]))
    if isinstance(o, dict):
        for k, v in o.items(): walk(v, path + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o[:3]): walk(v, f"{path}[{i}]")
walk(nd, "")
for path, n, first in found[:4]:
    print("LIST", path, n)
    print("  KEYS", list(first.keys())[:40])
    print("  SAMPLE", json.dumps({k: (str(v)[:120]) for k, v in first.items()})[:1500])
one = re.findall(r'href="(/jobs/[0-9a-f-]{36})"', body)[0]
page = get("https://www.alignerr.com" + one)
nd2 = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
print("JOB PAGE", one, len(page), "next_data" if nd2 else "no next_data")
if nd2:
    d2 = json.loads(nd2.group(1))
    print("  JOB KEYS", json.dumps(d2.get("props", {}).get("pageProps", {}))[:1500])
print("APPLY LINKS:", sorted(set(re.findall(r'href="(https://[^"]*(?:apply|signin|signup|app\.alignerr)[^"]*)"', page)))[:5])
