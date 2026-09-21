import os
import json
import base64
import urllib.request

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
headers = {"Authorization": f"Basic {creds}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

# Let's check homepage HTML to see if Webpushr tracking script is already outputting on the site!
req = urllib.request.Request(f"{WP_URL}/", headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')
    if "webpushr" in html.lower():
        print("Webpushr script IS rendered in homepage HTML!")
        import re
        matches = re.findall(r'.{0,100}webpushr.{0,150}', html, re.I)
        for m in matches[:5]:
            print("Match:", m)
    else:
        print("Webpushr script NOT found in homepage HTML yet.")
