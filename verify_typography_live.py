import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

url = "https://www.techjobs360.com/staff-software-engineer-security-platform-at-coinbase/"
print(f"Fetching {url} ...")
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    html = res.read().decode("utf-8", errors="ignore")

# 1. Check Google Fonts
print("Google Fonts Inter in HTML:", "family=Inter" in html)
print("Google Fonts Plus Jakarta Sans in HTML:", "family=Plus+Jakarta+Sans" in html)

# 2. Check 8pt occurrences
has_8pt = "8pt" in html
print("Contains '8pt' in rendered HTML:", has_8pt)
if has_8pt:
    matches = re.findall(r'.{0,40}8pt.{0,40}', html)
    print("Sample 8pt occurrences:", matches[:3])

# 3. Check Application Limit in body HTML
idx = html.find("Application Limit")
if idx != -1:
    print("\n--- Live Body HTML Around Application Limit ---")
    print(html[idx - 100:idx + 600])
else:
    print("Application Limit not found in body")

# 4. Check CSS rules in head
print("\n--- Typography CSS in HTML ---")
print("Inter in --tj-font-stack:", '"Inter"' in html)
print("Plus Jakarta Sans in --tj-font-heading:", '"Plus Jakarta Sans"' in html)
print("Theme chevron override present:", "display: none !important;\n            background: none !important;\n            content: none !important;" in html or "content-conclusion ul li::before" in html)
