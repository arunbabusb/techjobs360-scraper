import urllib.request
import json
import base64
import os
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
headers = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

print("=== 1. Check XML Sitemaps ===")
for sitemap_url in [f"{WP_URL}/sitemap_index.xml", f"{WP_URL}/wp-sitemap.xml", f"{WP_URL}/sitemap.xml"]:
    try:
        req = urllib.request.Request(sitemap_url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            print(f"{sitemap_url} -> Status {resp.status}, length: {len(resp.read())}")
    except Exception as e:
        print(f"{sitemap_url} -> {e}")

print("\n=== 2. Check Homepage Search Functionality ===")
# Test searching for a 'post' (Pure Storage) vs a 'job_listing' (Snowflake)
for query in ["Pure Storage", "Snowflake"]:
    search_url = f"{WP_URL}/?s={urllib.parse.quote(query)}"
    try:
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            # Check results found
            has_results = "No Results Found" not in html and "Nothing Found" not in html
            articles = re.findall(r'<article[^>]*id=[\"\']post-(\d+)[\"\']', html)
            print(f"Search '{query}' -> Found {len(articles)} articles (has_results text: {has_results})")
    except Exception as e:
        print(f"Search '{query}' -> Error: {e}")

print("\n=== 3. Check Expired / Broken Jobs & Status ===")
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/job-listings?per_page=10", headers=headers)
with urllib.request.urlopen(req) as resp:
    jl_list = json.loads(resp.read().decode())
    print(f"Recent job_listings count: {len(jl_list)}")
    for jl in jl_list[:3]:
        print(f"  JL ID {jl['id']}: {jl['title']['rendered']} (status: {jl['status']}, link: {jl['link']})")

print("\n=== 4. Check Plugins installed ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/plugins", headers=headers)
    with urllib.request.urlopen(req, timeout=5) as resp:
        plugins = json.loads(resp.read().decode())
        print(f"Total Plugins: {len(plugins)}")
        for p in plugins:
            print(f"  Plugin: {p.get('name')} (Status: {p.get('status')})")
except Exception as e:
    print("Plugins API:", e)
