import urllib.request
import re

url = "https://www.techjobs360.com/category/career-guide/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Cache-Control": "no-cache"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

css_links = re.findall(r'<link[^>]*stylesheet[^>]*>', html, re.I)
print(f"Total stylesheet links: {len(css_links)}")
for l in css_links:
    m = re.search(r'href=[\"\'](.*?)[\"\']', l)
    if m:
        href = m.group(1)
        try:
            r = urllib.request.Request(href, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(r, timeout=5) as c_resp:
                print(f"[OK {c_resp.status}] {href[:90]}")
        except Exception as e:
            print(f"[FAIL {e}] {href[:90]}")
