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

# Fetch 25 posts with _embed to see their featured media URLs and dimensions
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=25&_embed=1", headers=headers)
with urllib.request.urlopen(req, timeout=20) as res:
    posts = json.loads(res.read().decode())
    print(f"Total posts inspected: {len(posts)}")
    for p in posts:
        pid = p['id']
        title = p['title']['rendered']
        embedded = p.get('_embedded', {})
        fm = embedded.get('wp:featuredmedia', [])
        fm_url = fm[0].get('source_url', 'NO_FEATURED_IMAGE') if fm else 'NO_FEATURED_IMAGE'
        fm_width = fm[0].get('media_details', {}).get('width', 'N/A') if fm else 'N/A'
        fm_height = fm[0].get('media_details', {}).get('height', 'N/A') if fm else 'N/A'
        print(f"ID {pid}: {title[:40]} | Image: {fm_url.split('/')[-1]} | {fm_width}x{fm_height}")
