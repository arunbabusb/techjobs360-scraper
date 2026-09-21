import urllib.request
import re

url = "https://www.techjobs360.com/wp-content/themes/jobscout/style.css"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    css = resp.read().decode("utf-8", errors="ignore")

# Extract section headers from Table of Contents or comments
toc = re.findall(r'/\*.*?\*/', css, re.DOTALL)
print("=== Main Comment Sections in style.css ===")
for c in toc[:25]:
    c_clean = c.replace("/*", "").replace("*/", "").strip()
    if len(c_clean) > 0 and len(c_clean) < 100 and "\n" not in c_clean:
        print(" -", c_clean)

# Search for header, navigation, and mobile media queries
print("\n=== Navigation & Header Rules ===")
nav_matches = re.findall(r'(\.site-header[^{]*\{[^}]*\})', css)
for n in nav_matches[:5]:
    print(n.strip())

print("\n=== Card / Job Listing Layout Rules ===")
job_matches = re.findall(r'(\.job_listing[^{]*\{[^}]*\})', css)
for j in job_matches[:5]:
    print(j.strip())

print("\n=== Key Mobile Media Queries (max-width: 1024px & 767px) ===")
mobile_sections = re.findall(r'@media\s+screen\s+and\s+\(max-width:\s*1024px\)\s*\{(.*?)\}\s*/\*', css, re.DOTALL)
if mobile_sections:
    print(f"Found {len(mobile_sections[0])} bytes of rules under max-width: 1024px")
