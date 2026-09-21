import urllib.request
import re
import json

url = "https://www.techjobs360.com/salesforce-developer-at-pure-storage/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

schemas = re.findall(r'<script type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script>', html, re.DOTALL)
print(f"Total ld+json scripts found: {len(schemas)}")
for idx, s in enumerate(schemas):
    try:
        data = json.loads(s.strip())
        if "@graph" in data:
            types = [x.get("@type") for x in data["@graph"]]
            print(f"Schema #{idx+1} [Rank Math @graph]: {types}")
        else:
            print(f"Schema #{idx+1} [Direct]: @type = {data.get('@type')}")
    except Exception as e:
        print(f"Schema #{idx+1}: error: {e}")
