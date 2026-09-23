import os
import sys
import json
import urllib.request
import urllib.parse
import re
import base64
import time

sys.stdout.reconfigure(encoding='utf-8')

env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(env_file):
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip("\"'"))

WP_URL      = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "***REMOVED***")

def wp_headers():
    creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
    return {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "Connection": "close"
    }

def request_with_retry(req, timeout=25, retries=3):
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return res.read().decode("utf-8")
        except Exception as e:
            if attempt < retries:
                time.sleep(2 * attempt)
            else:
                raise e

# Specific mapping for all 16 Remote Tech Jobs
CLEAN_TITLES = {
    169677: ("Senior IT Automation Engineer at Coinbase", "Coinbase"),
    169667: ("Staff Infrastructure Security Engineer at GitLab", "GitLab"),
    169658: ("Technical Support Engineer 2 at Twilio", "Twilio"),
    169657: ("Technical Support Engineer 1 at Twilio", "Twilio"),
    169650: ("Applications Engineer 2 at Twilio", "Twilio"),
    169629: ("Technical Support Engineer 2 (Tier-2 Support) at Twilio", "Twilio"),
    169628: ("Technical Support Engineer 1 (Tier-1 Support) at Twilio", "Twilio"),
    169627: ("Tech Lead / Sr. Principal Engineer (L6) at Twilio", "Twilio"),
    169626: ("Senior/Staff Applied Research Software Engineer at Twilio", "Twilio"),
    169625: ("Senior Network Engineer at Twilio", "Twilio"),
    169624: ("Senior Manager, Machine Learning at Twilio", "Twilio"),
    169623: ("Senior Application Engineer (Zuora Billing) at Twilio", "Twilio"),
    169622: ("Principal Engineer (L5) at Twilio", "Twilio"),
    169621: ("Applications Engineer 2 (Integrations) at Twilio", "Twilio"),
    169620: ("AI Engineer – Forward Deployed Engineer (FDE) at Databricks", "Databricks"),
    168569: ("Technical Analyst (Home Office / Remote) at Enpal", "Enpal")
}

from generate_discover_brand_logo import generate_discover_brand_card

def get_or_upload_brand_card(company_name):
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', company_name).strip('-').lower()
    filename = f"discover-hero-{slug}.jpg"
    
    # 1. Search if already in WordPress media library
    search_url = f"{WP_URL}/wp-json/wp/v2/media?search={slug}&per_page=10"
    req_s = urllib.request.Request(search_url, headers=wp_headers())
    try:
        data = request_with_retry(req_s, timeout=15)
        items = json.loads(data)
        for item in items:
            src = item.get("source_url", "")
            details = item.get("media_details", {})
            if filename in src and details.get("width") == 1200:
                print(f"  [MEDIA] Reusing existing 1200x675 Card: ID {item['id']} for {company_name}")
                return item["id"]
    except Exception as e:
        print(f"  [MEDIA SEARCH NOTE] {e}")
        
    # 2. Generate locally and upload
    local_path = f"discover_temp_{slug}.jpg"
    generate_discover_brand_card(company_name, output_path=local_path)
    
    with open(local_path, "rb") as f:
        img_bytes = f.read()
        
    headers = {
        "Authorization": wp_headers()["Authorization"],
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": "image/jpeg",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "Connection": "close"
    }
    
    m_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_bytes, headers=headers, method="POST")
    try:
        data = request_with_retry(m_req, timeout=35)
        res_json = json.loads(data)
        media_id = res_json.get("id")
        print(f"  [MEDIA] Uploaded new 1200x675 Card: ID {media_id} for {company_name}")
    finally:
        if os.path.exists(local_path):
            try: os.remove(local_path)
            except Exception: pass
        
    return media_id

def clean_post_content(raw_html):
    text = raw_html
    text = text.replace("📌 The Job at a Glance", "Role Overview & Key Details")
    text = text.replace("🟢 100% Verified Opening", "Verified Opening")
    text = text.replace("🟢 Actively Hiring", "Actively Hiring")
    text = text.replace("👉 Apply for", "Apply for")
    text = text.replace("👉 Apply", "Apply")
    text = text.replace("🚀 Apply", "Apply")
    text = text.replace("✉️ Proven", "Proven")
    text = text.replace("💡 TechJobs360", "TechJobs360")
    text = text.replace("📝 Official Role", "Official Role")
    text = text.replace("📋 Primary Job", "Primary Job")
    text = text.replace("📑 Table of Contents", "Table of Contents")
    
    # Strip all unicode emojis
    emoji_pattern = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\u2b50-\u2b55\u200d\ufe0f]", flags=re.UNICODE)
    cleaned = emoji_pattern.sub("", text)
    
    cleaned = re.sub(r'\s{2,}', ' ', cleaned)
    cleaned = cleaned.replace(" :", ":")
    cleaned = cleaned.replace("<strong> </strong>", "")
    return cleaned

def execute_remote_jobs_overhaul():
    print("=" * 80)
    print("🚀 Starting Remote Jobs Quality Control & Overhaul Engine (Robust)")
    print("=" * 80)
    
    brand_media_cache = {}
    
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/posts?categories=663&per_page=50",
        headers={"User-Agent": "Mozilla/5.0", "Connection": "close"}
    )
    posts = json.loads(request_with_retry(req, timeout=20))
    print(f"Found {len(posts)} posts in 'Remote Tech Jobs' category.\n")
    
    success_count = 0
    emoji_pattern = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\u2b50-\u2b55\u200d\ufe0f]", flags=re.UNICODE)
    
    for p in posts:
        pid = p["id"]
        if pid not in CLEAN_TITLES:
            continue
            
        new_title, company = CLEAN_TITLES[pid]
        current_title = p["title"]["rendered"]
        raw_content = p.get("content", {}).get("rendered", "")
        current_media = p.get("featured_media", 0)
        
        has_emojis = bool(emoji_pattern.search(raw_content))
        is_title_clean = (current_title == new_title)
        
        # Check if already updated
        if is_title_clean and not has_emojis and current_media not in [0, 170084, 169970]:
            print(f"Post {pid}: [ALREADY UP TO DATE] '{current_title}' | Media: {current_media}")
            success_count += 1
            continue
            
        print(f"Processing Post {pid}:")
        print(f"  Current Title : {current_title}")
        print(f"  Target Title  : {new_title}")
        print(f"  Company       : {company}")
        
        # 1. Resolve 1200x675 brand card
        if company not in brand_media_cache:
            media_id = get_or_upload_brand_card(company)
            brand_media_cache[company] = media_id
        else:
            media_id = brand_media_cache[company]
            
        # 2. Clean content emojis
        cleaned_content = clean_post_content(raw_content)
        
        # 3. Prepare update payload
        payload = {
            "title": new_title,
            "content": cleaned_content,
            "featured_media": media_id,
            "meta": {
                "_company_name": company,
                "fsp_employer": company
            }
        }
        
        update_url = f"{WP_URL}/wp-json/wp/v2/posts/{pid}"
        req_up = urllib.request.Request(
            update_url,
            data=json.dumps(payload).encode("utf-8"),
            headers=wp_headers(),
            method="POST"
        )
        
        try:
            res_str = request_with_retry(req_up, timeout=25)
            res_data = json.loads(res_str)
            print(f"  [OK] Successfully updated Post {pid} -> {res_data.get('link')}")
            print(f"  [OK] Featured Media set to ID {media_id}")
            success_count += 1
        except Exception as e:
            print(f"  [ERROR] Failed to update post {pid}: {e}")
            
        time.sleep(1)
        print("-" * 60)
        
    print("\n" + "=" * 80)
    print(f"✅ Overhaul Complete! {success_count}/{len(CLEAN_TITLES)} Remote Job listings verified and upgraded.")
    print("=" * 80)

if __name__ == "__main__":
    execute_remote_jobs_overhaul()
