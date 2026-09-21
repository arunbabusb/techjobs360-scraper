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

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
u = env.get("TECHJOBS_WP_USERNAME", "admin")
p = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{u}:{p}".encode()).decode()
headers = {"Authorization": f"Basic {creds}", "Content-Type": "application/json"}

# Fetch posts from offset 25 to 50
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=25&offset=25&_embed=1", headers=headers)
with urllib.request.urlopen(req, timeout=20) as res:
    posts = json.loads(res.read().decode())
    print("Posts offset 25-50:")
    for p in posts[:15]:
        pid = p['id']
        title = p['title']['rendered']
        embedded = p.get('_embedded', {})
        fm = embedded.get('wp:featuredmedia', [])
        fm_url = fm[0].get('source_url', 'NO_FEATURED_IMAGE') if fm else 'NO_FEATURED_IMAGE'
        fm_w = fm[0].get('media_details', {}).get('width', '') if fm else ''
        fm_h = fm[0].get('media_details', {}).get('height', '') if fm else ''
        print(f"ID {pid}: {title[:35]} | {fm_url} | {fm_w}x{fm_h}")

# Also search media library for 'coinbase' or 'logo' or 'brand'
req2 = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media?search=coinbase&per_page=10", headers=headers)
with urllib.request.urlopen(req2, timeout=20) as res2:
    media = json.loads(res2.read().decode())
    print("\nMedia matching 'coinbase':")
    for m in media:
        print(f"Media ID {m['id']}: {m['title']['rendered']} | {m['source_url']}")
