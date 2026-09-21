import urllib.request
import re

url = "https://www.techjobs360.com/wp-content/themes/jobscout/style.css"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    css = resp.read().decode("utf-8", errors="ignore")

def print_rule(selector):
    pattern = re.escape(selector) + r'[^{]*\{[^}]*\}'
    matches = re.findall(pattern, css)
    for m in matches[:3]:
        print(m.strip())

print("=== Theme Color Palette in JobScout ===")
colors = re.findall(r'#([0-9a-fA-F]{3,6})\b', css)
from collections import Counter
top_colors = Counter(colors).most_common(12)
for col, count in top_colors:
    print(f"#{col} : {count} occurrences")

print("\n=== Single Post & Article Typography ===")
print_rule(".entry-content")
print_rule(".entry-title")
print_rule(".single-post")

print("\n=== Mobile Breakpoints for Articles and Containers ===")
mobile_767 = re.findall(r'@media\s+screen\s+and\s+\(max-width:\s*767px\)\s*\{(.*?)\}\s*/\*', css, re.DOTALL)
if mobile_767:
    sub_css = mobile_767[0]
    # find rules for container, article, primary, secondary
    for sel in ['article', '.container', '#primary', '#secondary', '.site-main', '.site-footer']:
        m = re.findall(re.escape(sel) + r'[^{]*\{[^}]*\}', sub_css)
        for r in m[:2]:
            print(f"[767px] {r.strip()}")
