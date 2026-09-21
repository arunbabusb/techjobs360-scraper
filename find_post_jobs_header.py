import urllib.request
import re

req = urllib.request.Request("https://www.techjobs360.com/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

matches = re.findall(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>.*?Post\s*Job.*?</a>', html, re.IGNORECASE | re.DOTALL)
print("Post Job links found:", matches)
for m in re.finditer(r'Post\s*Job', html, re.IGNORECASE):
    start = max(0, m.start() - 100)
    end = min(len(html), m.end() + 100)
    print("Context:", html[start:end])
