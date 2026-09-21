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

print("=== Recent 5 'posts' ===")
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=5", headers=headers)
with urllib.request.urlopen(req) as resp:
    for p in json.loads(resp.read().decode()):
        print(f"Post {p['id']}: {p['title']['rendered']} | Link: {p['link']}")

print("\n=== Recent 5 'job-listings' ===")
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/job-listings?per_page=5", headers=headers)
with urllib.request.urlopen(req) as resp:
    for j in json.loads(resp.read().decode()):
        print(f"JobListing {j['id']}: {j['title']['rendered']} | Link: {j['link']}")
