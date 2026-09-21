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

headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

page_ids = [20489, 19921, 19881, 169714]
for pid in page_ids:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/pages/{pid}", headers=headers)
    try:
        with urllib.request.urlopen(req) as r:
            p = json.loads(r.read().decode())
            content = p.get('content', {}).get('rendered', '')
            print(f"\n==============================================")
            print(f"Page ID {pid}: '{p.get('title', {}).get('rendered')}'")
            print(f"URL: {p.get('link')}")
            print(f"Status: {p.get('status')} | Content Length: {len(content)} chars")
            print(f"Has script: {'<script' in content} | Has inputs: {'<input' in content}")
            first_lines = [l.strip() for l in content.splitlines() if l.strip()][:3]
            print("Preview:", " ".join(first_lines)[:200])
    except Exception as e:
        print(f"Error fetching page {pid}: {e}")
