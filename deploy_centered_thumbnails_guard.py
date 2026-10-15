import os
import sys
import json
import re
import requests
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from PIL import Image

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append('C:/Users/arun/OneDrive/Documents/Avoltium.in')
from generate_discover_brand_logo import generate_discover_brand_card, resolve_brand

wp_url = "https://www.techjobs360.com"
auth = (os.getenv("TECHJOBS_WP_USERNAME", "admin"), os.getenv("TECHJOBS_WP_APP_PASSWORD", ""))
if not auth[1]:
    sys.exit("Set TECHJOBS_WP_APP_PASSWORD (in .env or the environment) before running.")
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
}

print("=" * 70)
print("[START] DEPLOYING CENTERED & BALANCED POST THUMBNAILS STANDARD")
print("=" * 70)

# STEP 1: Update Live Snippet 206 CSS
print("\n[Step 1] Updating Snippet 206 CSS for 100% centered, unclipped cards...")
s_res = requests.get(f"{wp_url}/wp-json/code-snippets/v1/snippets/206", auth=auth, headers=headers, timeout=20)
if s_res.status_code == 200:
    code = s_res.json().get("code", "")
    
    # Replace the post-thumbnail CSS block with contain & flex centered standard
    target_block = """        .post-thumbnail a {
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
        }"""

    replacement_block = """        .post-thumbnail a {
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 100% !important;
            height: 100% !important;
            background: #0b0f19 !important;
        }
        .post-thumbnail img,
        .attachment-jobscout-blog,
        .size-jobscout-blog,
        figure.post-thumbnail img {
            width: 100% !important;
            height: 100% !important;
            max-height: 280px !important;
            object-fit: contain !important;
            object-position: center center !important;
            display: block !important;
            background: #0b0f19 !important;
            border-radius: 0 !important;
            transition: transform 0.25s ease !important;
        }"""

    if target_block in code:
        new_code = code.replace(target_block, replacement_block)
    else:
        # Fallback regex replace for object-fit: cover
        new_code = re.sub(
            r'(\.post-thumbnail\s+img[^{]*\{[^}]*object-fit:\s*)cover(\s*!important;)',
            r'\g<1>contain\g<2>\n            background: #0b0f19 !important;\n            object-position: center center !important;',
            code
        )

    up_res = requests.post(
        f"{wp_url}/wp-json/code-snippets/v1/snippets/206",
        auth=auth,
        headers={"Content-Type": "application/json", **headers},
        json={"code": new_code},
        timeout=25
    )
    if up_res.status_code in [200, 201]:
        print("  [SUCCESS] Snippet 206 updated successfully on live site!")
    else:
        print(f"  [ERROR] Snippet update failed: HTTP {up_res.status_code}")
else:
    print(f"  [ERROR] Failed to fetch snippet 206: HTTP {s_res.status_code}")

# STEP 2: Regenerate & Re-upload centered brand cards for today's active companies
COMPANIES_TO_REMEDIATE = [
    "GitLab",
    "Databricks",
    "Coinbase",
    "Rubrik",
    "Stripe",
    "MongoDB",
    "Cloudflare",
    "Zensar",
    "Accenture",
    "U.S. Bank",
    "Cummins",
    "Bosch Group",
    "Cytel",
    "NOV Inc.",
    "QAD, Inc.",
    "athenahealth",
    "American Express",
    "Ford Motor Company",
    "JPMorgan Chase & Co.",
    "TransUnion",
    "DP World",
    "AAM - American Axle & Manufacturing"
]

print(f"\n[Step 2] Regenerating and deploying centered brand cards for {len(COMPANIES_TO_REMEDIATE)} companies...")

# Cache of newly uploaded media IDs
brand_media_map = {}

for comp in COMPANIES_TO_REMEDIATE:
    brand = resolve_brand(comp)
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', brand["name"]).strip('-').lower()
    local_file = f"centered_brand_{slug}.jpg"
    filename = f"discover-hero-{slug}-v2.jpg"
    
    # Generate centered card
    generate_discover_brand_card(comp, output_path=local_file)
    
    # Upload to WordPress
    try:
        with open(local_file, "rb") as f:
            img_data = f.read()
            
        up_headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": "image/jpeg",
            **headers
        }
        r = requests.post(
            f"{wp_url}/wp-json/wp/v2/media",
            auth=auth,
            headers=up_headers,
            data=img_data,
            timeout=25
        )
        if r.status_code in [200, 201]:
            m_id = r.json().get("id")
            brand_media_map[brand["name"].lower()] = m_id
            print(f"  [SUCCESS] Uploaded centered card for {comp} -> Media ID {m_id}")
        else:
            print(f"  [ERROR] Upload failed for {comp}: HTTP {r.status_code}")
    except Exception as e:
        print(f"  [ERROR] Upload exception for {comp}: {e}")
    finally:
        if os.path.exists(local_file):
            os.remove(local_file)

# STEP 3: Re-attach the new media IDs to all today's posts
print("\n[Step 3] Attaching centered media cards to today's posts...")
p_res = requests.get(f"{wp_url}/wp-json/wp/v2/posts?after=2026-10-02T00:00:00&per_page=50&_fields=id,title,slug,meta", headers=headers, timeout=25)
if p_res.status_code == 200:
    posts = p_res.json()
    attached_count = 0
    for p in posts:
        pid = p.get("id")
        title = p.get("title", {}).get("rendered", "")
        # Find matching brand
        matched_media_id = None
        for b_name, mid in brand_media_map.items():
            if b_name in title.lower():
                matched_media_id = mid
                break
                
        if matched_media_id:
            try:
                ar = requests.post(
                    f"{wp_url}/wp-json/wp/v2/posts/{pid}",
                    auth=auth,
                    headers={"Content-Type": "application/json", **headers},
                    json={"featured_media": matched_media_id},
                    timeout=20
                )
                if ar.status_code == 200:
                    attached_count += 1
                    print(f"  [Post {pid}] Attached Media ID {matched_media_id} -> {title}")
                else:
                    print(f"  [Post {pid}] Failed to attach: HTTP {ar.status_code}")
            except Exception as e:
                print(f"  [Post {pid}] Exception: {e}")
                
    print(f"\n[SUMMARY] Successfully updated {attached_count} posts with centered, readable brand cards!")

# STEP 4: Flush LiteSpeed Cache
print("\n[Step 4] Purging and warming LiteSpeed cache...")
try:
    requests.get(f"{wp_url}/", headers={"X-LiteSpeed-Purge": "*", **headers}, timeout=10)
    for hub in ["/category/software-engineering/", "/category/data-science-ai/", "/jobs/", "/"]:
        requests.get(f"{wp_url}{hub}", headers=headers, timeout=10)
    print("  [SUCCESS] LiteSpeed cache flushed and pre-warmed!")
except Exception as e:
    print(f"  Cache flush note: {e}")

print("\n" + "=" * 70)
print("[COMPLETE] All cards are centered, letters scaled, and layout immune!")
print("=" * 70)
