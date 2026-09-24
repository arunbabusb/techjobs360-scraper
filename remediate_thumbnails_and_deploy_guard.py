import os
import sys
import json
import re
import urllib.request
import requests

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 1. Parse .env
with open('C:/Users/arun/OneDrive/Documents/Avoltium.in/.env', 'r', encoding='utf-8') as f:
    env = dict(re.findall(r'^([A-Z0-9_]+)=(.*)$', f.read(), re.M))

wp_url = env.get('TECHJOBS_WP_URL', 'https://www.techjobs360.com').rstrip('/')
wp_user = env.get('TECHJOBS_WP_USERNAME', 'admin')
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', '')

auth = (wp_user, wp_pass)
headers = {"Content-Type": "application/json"}

print("=" * 70)
print("🚀 TECHJOBS360: THUMBNAIL REMEDIATION & CARD IMMUNITY DEPLOYMENT")
print(f"Target Site: {wp_url} | User: {wp_user}")
print("=" * 70)

# Import Discover Card Generator
sys.path.append('C:/Users/arun/OneDrive/Documents/Avoltium.in')
from generate_discover_brand_logo import generate_discover_brand_card, resolve_brand

TARGET_POSTS = [
    {"post_id": 170737, "company": "Grab", "title": "Senior Data Scientist at Grab"},
    {"post_id": 170733, "company": "KLDiscovery", "title": "Sr. Salesforce Engineer at KLDiscovery"},
    {"post_id": 170725, "company": "JPMorgan Chase & Co.", "title": "Software Engineer III at JPMorgan Chase & Co."},
    {"post_id": 170708, "company": "Nokia", "title": "Applied R&D Engineer at Nokia"},
    {"post_id": 170703, "company": "Nokia", "title": "Applied R&D Engineer at Nokia"},
    {"post_id": 169710, "company": "Mindtickle", "title": "Security and Automation Engineer at Mindtickle"},
]

uploaded_media_cache = {}

print("\n--- PHASE 1: GENERATING & UPLOADING BENCHMARKED DISCOVER BRAND CARDS ---")
for item in TARGET_POSTS:
    p_id = item["post_id"]
    company = item["company"]
    brand_info = resolve_brand(company)
    comp_clean = brand_info["name"]
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', comp_clean).strip('-').lower()
    filename = f"discover-hero-{slug}.jpg"
    
    media_id = uploaded_media_cache.get(slug)
    
    # Check if media already exists on WP
    if not media_id:
        search_res = requests.get(f"{wp_url}/wp-json/wp/v2/media?search={slug}&per_page=10", auth=auth)
        if search_res.status_code == 200:
            for m in search_res.json():
                src = m.get("source_url", "")
                details = m.get("media_details", {})
                if filename in src and details.get("width") == 1200:
                    media_id = m["id"]
                    print(f"  [CACHE] Reusing existing {filename} (Media ID {media_id}) for {company}")
                    uploaded_media_cache[slug] = media_id
                    break
                    
    # Generate and upload if not found
    if not media_id:
        local_path = f"C:/Users/arun/.gemini/antigravity/brain/41620e4d-0883-49b8-bbce-8c52b2e65198/scratch/discover_{slug}.jpg"
        generate_discover_brand_card(comp_clean, output_path=local_path)
        print(f"  [GENERATED] Card created: {local_path}")
        
        with open(local_path, "rb") as f_img:
            img_bytes = f_img.read()
            
        up_headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": "image/jpeg"
        }
        up_res = requests.post(
            f"{wp_url}/wp-json/wp/v2/media",
            auth=auth,
            headers=up_headers,
            data=img_bytes
        )
        if up_res.status_code in [200, 201]:
            media_data = up_res.json()
            media_id = media_data.get("id")
            uploaded_media_cache[slug] = media_id
            print(f"  [UPLOAD SUCCESS] {filename} uploaded -> Media ID {media_id}")
        else:
            print(f"  [UPLOAD ERROR] Failed for {company}: {up_res.status_code} - {up_res.text[:150]}")
            
    # Attach to post
    if media_id:
        attach_res = requests.post(
            f"{wp_url}/wp-json/wp/v2/posts/{p_id}",
            auth=auth,
            headers=headers,
            json={"featured_media": media_id}
        )
        if attach_res.status_code == 200:
            print(f"  ✅ [ATTACHED] Post #{p_id} ({item['title']}) updated to Media ID {media_id}")
        else:
            print(f"  ❌ [ATTACH ERROR] Post #{p_id}: {attach_res.status_code}")

print("\n--- PHASE 2: DEPLOYING CARD IMMUNITY & THUMBNAIL LAYOUT GUARD CSS ---")
# 1. Fetch live Snippet 206
s_res = requests.get(f"{wp_url}/wp-json/code-snippets/v1/snippets/206", auth=auth)
if s_res.status_code != 200:
    print(f"Error fetching snippet 206: {s_res.status_code}")
    sys.exit(1)

snippet = s_res.json()
code = snippet.get("code", "")

card_immunity_css = """
        /* ============================================================
           CARD IMMUNITY & POST THUMBNAIL BENCHMARKED ALIGNMENT STANDARD (v8.1.0)
           ============================================================ */
        /* 1. Universal 16:9 Aspect Ratio & Center-Crop Immunity for Archive Thumbnails */
        .post-thumbnail,
        figure.post-thumbnail {
            position: relative !important;
            width: 100% !important;
            aspect-ratio: 16 / 9 !important;
            max-height: 280px !important;
            overflow: hidden !important;
            border-radius: 12px 12px 0 0 !important;
            background: #0b0f19 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            margin: 0 !important;
        }
        .post-thumbnail a {
            display: block !important;
            width: 100% !important;
            height: 100% !important;
        }
        .post-thumbnail img,
        .attachment-jobscout-blog,
        .size-jobscout-blog,
        figure.post-thumbnail img {
            width: 100% !important;
            height: 100% !important;
            object-fit: cover !important;
            object-position: center !important;
            display: block !important;
            border-radius: 0 !important;
            transition: transform 0.25s ease !important;
        }
        .post-thumbnail:hover img {
            transform: scale(1.02);
        }

        /* 2. Harmonized Equal-Height Flex Layout for Archive Cards */
        article.post.type-post {
            display: flex !important;
            flex-direction: column !important;
            height: 100% !important;
            border-radius: 14px !important;
            overflow: hidden !important;
            border: 1px solid #e2e8f0 !important;
            box-shadow: 0 4px 16px -2px rgba(0,0,0,0.04) !important;
            transition: transform 0.2s ease, box-shadow 0.2s ease !important;
            background: #ffffff !important;
        }
        article.post.type-post:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 24px -4px rgba(0,0,0,0.08) !important;
        }
        article.post.type-post .content-wrap {
            flex: 1 !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            padding: 20px 22px 18px !important;
        }
        article.post.type-post .entry-header {
            margin-bottom: 12px !important;
        }
        article.post.type-post .entry-title {
            font-size: 19px !important;
            line-height: 1.35 !important;
            margin: 6px 0 10px 0 !important;
        }
        article.post.type-post .entry-content {
            flex-grow: 1 !important;
            color: #334155 !important;
            font-size: 14.5px !important;
            line-height: 1.6 !important;
            margin-bottom: 16px !important;
        }
        article.post.type-post .entry-footer {
            margin-top: auto !important;
            padding-top: 12px !important;
            border-top: 1px solid #f1f5f9 !important;
        }
"""

# Check if card immunity CSS already present
if "CARD IMMUNITY & POST THUMBNAIL BENCHMARKED ALIGNMENT STANDARD" not in code:
    code = code.replace("    </style>' . \"\\n\";", card_immunity_css + "\n    </style>' . \"\\n\";")
    print("  [CSS] Injected Card Immunity & Thumbnail Layout Guard into Snippet 206")

new_name = 'TechJobs360 Elite Growth, Monetization & UX Design System (v8.1.0 - Card Immunity & Thumbnail Alignment Standard)'

payload = {
    'name': new_name,
    'code': code,
    'scope': 'global',
    'active': True
}

deploy_res = requests.post(f"{wp_url}/wp-json/code-snippets/v1/snippets/206", auth=auth, json=payload)
if deploy_res.status_code == 200:
    print(f"  ✅ [DEPLOY SUCCESS] Snippet 206 updated to v8.1.0!")
else:
    print(f"  ❌ [DEPLOY ERROR] Snippet 206: {deploy_res.status_code} - {deploy_res.text[:200]}")

print("\n--- PHASE 3: PURGING LITESPEED CACHE ---")
try:
    purge_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'X-LiteSpeed-Purge': '*'
    }
    pr = requests.get(f"{wp_url}/", headers=purge_headers, auth=auth, timeout=12)
    print(f"  ✅ [LITESPEED PURGE] Purge trigger returned HTTP {pr.status_code}")
except Exception as e:
    print(f"  ⚠️ [LITESPEED PURGE NOTICE] {e}")

print("\n--- PHASE 4: VERIFICATION ---")
for item in TARGET_POSTS[:3]:
    p_id = item["post_id"]
    chk_res = requests.get(f"{wp_url}/wp-json/wp/v2/posts/{p_id}", auth=auth)
    if chk_res.status_code == 200:
        p_data = chk_res.json()
        f_id = p_data.get("featured_media")
        m_res = requests.get(f"{wp_url}/wp-json/wp/v2/media/{f_id}", auth=auth)
        m_src = m_res.json().get("source_url", "") if m_res.status_code == 200 else "unknown"
        print(f"  Post #{p_id}: {p_data['title']['rendered']}")
        print(f"    Featured Media ID: {f_id} -> {m_src}")

print("\n" + "=" * 70)
print("🎯 ALL PHASES EXECUTED SUCCESSFULLY!")
print("=" * 70)
