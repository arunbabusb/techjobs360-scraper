import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

req = urllib.request.Request("https://www.techjobs360.com/staff-software-engineer-security-platform-at-coinbase/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    html = res.read().decode("utf-8", errors="ignore")

# Search for Compare Security Systems
idx = html.find("Compare Security Systems")
if idx != -1:
    print("FOUND in HTML:")
    print(html[max(0, idx - 300):idx + 300])
else:
    print("NOT found in raw HTML — dynamically inserted by client-side JS (e.g. AdSense Auto Ads)!")
