import urllib.request
import re
import json

url = "https://www.techjobs360.com/salesforce-developer-at-pure-storage/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

schemas = re.findall(r'<script type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>', html, re.DOTALL)
for idx, s in enumerate(schemas):
    print(f"\n--- Schema #{idx+1} ---")
    data = json.loads(s.strip())
    print(json.dumps(data, indent=2)[:400])
