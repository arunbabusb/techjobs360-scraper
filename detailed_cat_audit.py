import os
import json
import base64
import urllib.request
from collections import defaultdict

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
    categories = json.loads(resp.read().decode())

print("=== All 31 Categories with Parent/Count/Description ===")
for c in sorted(categories, key=lambda x: x["name"]):
    print(f"ID: {c['id']:<5} | Name: {c['name']:<30} | Slug: {c['slug']:<25} | Count: {c['count']:<4} | Parent: {c['parent']}")
