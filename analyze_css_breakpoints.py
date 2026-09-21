import os
import json
import base64
import urllib.request
import re

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "User-Agent": "Mozilla/5.0"
}

# 1. Fetch Snippet 311 code
print("=== Snippet 311 Code ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets/311", headers=headers)
    with urllib.request.urlopen(req) as resp:
        s = json.loads(resp.read().decode())
        print(s.get("code")[:2000])
except Exception as e:
    print("Snippet 311 error:", e)

# 2. Analyze JobScout theme style.css media queries and breakpoints
print("\n=== JobScout theme style.css Analysis ===")
try:
    css_url = f"{WP_URL}/wp-content/themes/jobscout/style.css"
    req = urllib.request.Request(css_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        css = resp.read().decode("utf-8", errors="ignore")
        print(f"Total CSS lines: {len(css.splitlines())}, Size: {len(css)} bytes")
        
        # Find all media queries
        mqs = re.findall(r'@media[^{]+', css)
        print(f"Total media queries found: {len(mqs)}")
        unique_mqs = sorted(list(set([m.strip() for m in mqs])))
        print("Breakpoints used:")
        for m in unique_mqs:
            print("  -", m)
except Exception as e:
    print("CSS fetch error:", e)
