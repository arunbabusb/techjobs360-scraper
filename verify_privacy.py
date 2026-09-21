import urllib.request
import re

url = "https://www.techjobs360.com/senior-partner-manager-channels-indian-gsi-at-datadog/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8")

matches = [line.strip() for line in html.splitlines() if "privacy-policy" in line.lower()]
print(f"Total privacy-policy matches on single post: {len(matches)}")
for idx, m in enumerate(matches):
    print(f"Match {idx+1}: {m[:200]}")
    if "aside" in m:
        # print around the privacy link
        pos = m.find("privacy-policy")
        print("Surrounding:", m[max(0, pos-100):min(len(m), pos+150)])

