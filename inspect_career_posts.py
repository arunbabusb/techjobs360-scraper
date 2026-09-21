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

WP_URL = env.get("TECHJOBS_WP_URL")
WP_USER = env.get("TECHJOBS_WP_USERNAME")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?categories=245&per_page=20", headers={"Authorization": f"Basic {creds}"})
with urllib.request.urlopen(req) as resp:
    posts = json.loads(resp.read().decode())
    print(f"Total posts in Career Guide (cat 245): {len(posts)}")
    for p in posts:
        print(f"ID: {p['id']} | Title: {p['title']['rendered']} | Media ID: {p.get('featured_media')}")
