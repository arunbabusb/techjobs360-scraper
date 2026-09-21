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
headers = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

print("=== Checking 'job_listing_category' Taxonomies ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/job_listing_category?per_page=100", headers=headers)
    with urllib.request.urlopen(req) as resp:
        cats = json.loads(resp.read().decode())
        print(f"Total job_listing_categories: {len(cats)}")
        for c in cats:
            print(f"  [{c['id']}] {c['name']} (slug: {c['slug']}, count: {c['count']})")
except Exception as e:
    print("Error:", e)

print("\n=== Checking 'job_listing_region' Taxonomies ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/job_listing_region?per_page=100", headers=headers)
    with urllib.request.urlopen(req) as resp:
        regs = json.loads(resp.read().decode())
        print(f"Total job_listing_regions: {len(regs)}")
        for r in regs[:15]:
            print(f"  [{r['id']}] {r['name']} (slug: {r['slug']}, count: {r['count']})")
except Exception as e:
    print("Error:", e)
