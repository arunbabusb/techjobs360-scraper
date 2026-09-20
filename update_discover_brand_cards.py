import sys
import os
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

import json
import base64
import urllib.request
import re
import html
from generate_discover_brand_logo import generate_discover_brand_card, resolve_brand

# Read .env
env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers_auth = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

def upload_media_if_not_exists(local_path, filename):
    # First search if this filename is already in WP media library
    slug = filename.rsplit(".", 1)[0]
    search_url = f"{WP_URL}/wp-json/wp/v2/media?search={slug}&per_page=5"
    req_search = urllib.request.Request(search_url, headers=headers_auth)
    try:
        with urllib.request.urlopen(req_search, timeout=15) as res:
            items = json.loads(res.read().decode())
            for item in items:
                src = item.get("source_url", "")
                # If exact filename match and width is 1200
                details = item.get("media_details", {})
                if filename in src and details.get("width") == 1200:
                    print(f"  [CACHE] Reusing existing Media ID {item['id']} for {filename}")
                    return item["id"], src
    except Exception as e:
        print(f"  [MEDIA SEARCH NOTE] {e}")

    # Upload new 1200x675 image
    with open(local_path, "rb") as f:
        img_bytes = f.read()

    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": "image/jpeg",
        "User-Agent": "Mozilla/5.0"
    }

    req_upload = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_bytes, headers=headers, method="POST")
    with urllib.request.urlopen(req_upload, timeout=20) as resp:
        res_data = json.loads(resp.read().decode("utf-8"))
        mid = res_data.get("id")
        murl = res_data.get("source_url")
        print(f"  [UPLOAD] Uploaded {filename} -> Media ID {mid}")
        return mid, murl

def update_post_featured_media(post_id, media_id):
    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
        data=json.dumps({"featured_media": media_id}).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res.get("id")

def backfill_recent_posts(limit=30):
    print("=" * 70)
    print(f"🚀 Updating Recent Posts to 1200x675 Google Discover Brand Logos")
    print("=" * 70)

    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page={limit}&_embed=1", headers=headers_auth)
    with urllib.request.urlopen(req, timeout=20) as resp:
        posts = json.loads(resp.read().decode("utf-8"))

    company_media_cache = {}

    for post in posts:
        pid = post["id"]
        title = html.unescape(post["title"]["rendered"])
        
        # Check current featured media
        embedded = post.get("_embedded", {})
        fm = embedded.get("wp:featuredmedia", [])
        src = fm[0].get("source_url", "") if fm else ""
        
        # Update any post using benchmarked or discover-brand or belonging to our brand registry
        is_benchmarked = "benchmarked-" in src or "discover-brand-" in src
        brand_info = resolve_brand(title)
        comp_name = brand_info["name"]
        slug = re.sub(r'[^a-zA-Z0-9]+', '-', comp_name).strip('-').lower()
        
        is_registered = any(k in title.lower() for k in ["pure storage", "rubrik", "coinbase", "inmobi", "stripe", "okta", "datadog", "flexport", "sumo logic"])
        
        if not is_benchmarked and not is_registered:
            continue

        if slug in company_media_cache:
            media_id = company_media_cache[slug]
            update_post_featured_media(pid, media_id)
            print(f"Post {pid}: '{title[:42]}' -> Reused Hero Media ID {media_id} ({comp_name})")
            continue

        # Generate fresh Discover 1200x675 Hero card
        local_path = f"hero_{slug}.jpg"
        filename = f"discover-hero-{slug}.jpg"
        
        generate_discover_brand_card(
            company_name=comp_name,
            output_path=local_path
        )

        media_id, source_url = upload_media_if_not_exists(local_path, filename)
        company_media_cache[slug] = media_id
        
        update_post_featured_media(pid, media_id)
        print(f"SUCCESS: Post {pid} ('{title[:42]}') -> Assigned Hero Media ID {media_id}")

        if os.path.exists(local_path):
            os.remove(local_path)

    # Purge LiteSpeed cache
    try:
        urllib.request.urlopen(f"{WP_URL}/?LSCWP_CTRL=PURGE_ALL", timeout=10)
        print("\n✅ LiteSpeed Cache Purged successfully!")
    except Exception as e:
        print(f"\nLiteSpeed Purge note: {e}")

if __name__ == "__main__":
    backfill_recent_posts(limit=35)
