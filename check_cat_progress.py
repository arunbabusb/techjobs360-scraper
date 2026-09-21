import urllib.request
import json
import base64
import os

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
headers = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", headers=headers)
with urllib.request.urlopen(req) as resp:
    cats = json.loads(resp.read().decode())
    for c in sorted(cats, key=lambda x: x['count'], reverse=True):
        print(f"[{c['id']:<4}] {c['name']:<30} -> {c['count']} posts")

