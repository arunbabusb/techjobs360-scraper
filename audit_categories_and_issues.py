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

headers = {
    "Authorization": f"Basic {creds}",
    "User-Agent": "Mozilla/5.0"
}

print("=== 1. Fetching All Categories ===")
all_categories = []
page = 1
while True:
    try:
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100&page={page}", headers=headers)
        with urllib.request.urlopen(req) as resp:
            cats = json.loads(resp.read().decode())
            if not cats:
                break
            all_categories.extend(cats)
            page += 1
    except Exception as e:
        break

print(f"Total Categories Found: {len(all_categories)}")

# Analyze category counts
empty_cats = []
low_count_cats = []
active_cats = []
for c in all_categories:
    cnt = c.get("count", 0)
    name = c.get("name")
    slug = c.get("slug")
    cid = c.get("id")
    if cnt == 0:
        empty_cats.append((cid, name, slug))
    elif cnt <= 2:
        low_count_cats.append((cid, name, slug, cnt))
    else:
        active_cats.append((cid, name, slug, cnt))

print(f"\nActive Categories (>2 posts): {len(active_cats)}")
for cid, name, slug, cnt in sorted(active_cats, key=lambda x: x[3], reverse=True)[:25]:
    print(f"  [{cid}] {name} (slug: {slug}) -> {cnt} posts")

print(f"\nLow-Count Categories (1-2 posts): {len(low_count_cats)}")
for cid, name, slug, cnt in low_count_cats[:15]:
    print(f"  [{cid}] {name} (slug: {slug}) -> {cnt} posts")

print(f"\nEmpty Categories (0 posts): {len(empty_cats)}")
for cid, name, slug in empty_cats[:15]:
    print(f"  [{cid}] {name} (slug: {slug})")

print("\n=== 2. Check Other Taxonomies (job_listing_category, etc.) ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/taxonomies", headers=headers)
    with urllib.request.urlopen(req) as resp:
        tax = json.loads(resp.read().decode())
        for k, v in tax.items():
            print(f"Taxonomy: {k} (Name: {v.get('name')}, Types: {v.get('types')})")
except Exception as e:
    print("Taxonomies error:", e)

print("\n=== 3. Inspect Category Assignment on Recent Posts ===")
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10", headers=headers)
with urllib.request.urlopen(req) as resp:
    posts = json.loads(resp.read().decode())
    for p in posts:
        post_cats = p.get("categories", [])
        cat_names = [c.get("name") for c in all_categories if c.get("id") in post_cats]
        print(f"Post {p['id']} [{p['title']['rendered'][:40]}]")
        print(f"   -> Assigned to {len(post_cats)} categories: {', '.join(cat_names)}")
