import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

req = urllib.request.Request("https://www.techjobs360.com/wp-content/themes/jobscout/style.css", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    css = res.read().decode("utf-8", errors="ignore")
    
# Find all rules mentioning li
matches = re.findall(r'([^{}]+entry-content[^{}]*li[^{}]*{[^}]+})', css, re.DOTALL)
print(f"Found {len(matches)} entry-content li rules:")
for m in matches[:10]:
    print("---")
    print(m.strip())
