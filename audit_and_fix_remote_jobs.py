import os
import sys
import json
import urllib.request
import re

sys.stdout.reconfigure(encoding='utf-8')

env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(env_file):
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip("\"'"))

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?categories=663&per_page=50", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    posts = json.loads(res.read().decode("utf-8"))

print(f"Auditing {len(posts)} Remote Tech Jobs:")
print("=" * 80)

for p in posts:
    pid = p["id"]
    title = p["title"]["rendered"]
    content = p.get("content", {}).get("rendered", "")
    featured = p.get("featured_media", 0)
    
    # Detect employer
    company = ""
    c_match = re.search(r"Apply for .*? at ([A-Za-z0-9\s\.\,\-]+)", content)
    if c_match:
        company = c_match.group(1).split("</a>")[0].split("<")[0].strip()
    if not company:
        c_match2 = re.search(r"hiringOrganization\":\s*\{\"@type\":\s*\"Organization\",\s*\"name\":\s*\"([^\"]+)\"", content)
        if c_match2:
            company = c_match2.group(1).strip()
    if not company:
        c_match3 = re.search(r"<strong>([A-Za-z0-9\s]+)</strong>\s*career portal", content)
        if c_match3:
            company = c_match3.group(1).strip()
            
    # Detect proposed title
    if company and " at " not in title.lower():
        clean_title = f"{title.strip()} at {company}"
    else:
        clean_title = title.strip()
        
    print(f"ID: {pid}")
    print(f"  Current Title: {title}")
    print(f"  Detected Employer: '{company}'")
    print(f"  Proposed Title: {clean_title}")
    print(f"  Current Featured Media: {featured}")
    print("-" * 80)
