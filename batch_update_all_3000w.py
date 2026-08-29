import os
import sys
import requests
import json
import time
from dotenv import load_dotenv
from deep_job_masterclass_engine import generate_3000_word_job_guide

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def update_all_database_posts():
    log("Fetching all posts from WordPress to apply 3,000+ word deep technical architecture...")
    page = 1
    all_posts = []
    while True:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", auth=auth)
        if res.status_code != 200:
            break
        data = res.json()
        if not data:
            break
        all_posts.extend(data)
        page += 1

    log(f"Total posts retrieved from database: {len(all_posts)}")

    updated = 0
    for p in all_posts:
        pid = p.get('id')
        title = p.get('title', {}).get('rendered', '').strip()
        slug = p.get('slug', '')
        content = p.get('content', {}).get('rendered', '')
        
        # Check if already 3000+ words
        word_count = len(content.split())
        if word_count >= 2500 and "Verified Job Specifications & Executive Snapshot" in content:
            continue
            
        company = "Leading Tech Enterprise"
        if " at " in title:
            company = title.split(" at ")[-1].strip()
        elif "Amazon" in title:
            company = "Amazon Web Services (AWS)"
        elif "Google" in title:
            company = "Google India"
        elif "TCS" in title:
            company = "Tata Consultancy Services"
            
        location = "Bengaluru, Hyderabad, Pune, India / Remote"
        salary = "₹8,00,000 – ₹28,00,000 PA (Market Standard CTC)"
        if "Amazon" in title:
            salary = "₹16,00,000 – ₹28,00,000 PA"
        elif "Google" in title:
            salary = "₹18,00,000 – ₹32,00,000 PA"
        elif "TCS" in title:
            salary = "₹3.36 LPA – ₹11.50 LPA (Ninja/Digital/Prime)"
            
        apply_url = f"https://www.techjobs360.com/jobs/"

        log(f"Upgrading Post ID {pid} ({title}) to 3,000+ word masterclass...")
        
        new_content = generate_3000_word_job_guide(
            title=title,
            company=company,
            location=location,
            salary=salary,
            raw_desc=content[:800],
            apply_url=apply_url
        )

        res = requests.put(
            f"{WP_URL}/wp-json/wp/v2/posts/{pid}",
            headers=headers,
            auth=auth,
            json={"content": new_content}
        )

        if res.status_code == 200:
            updated += 1
            log(f"  [OK] Post {pid} successfully updated! ({len(new_content.split())} words)")
        else:
            log(f"  [ERR] Post {pid} failed: {res.status_code}")

        time.sleep(0.5)

    log("=" * 60)
    log(f"Finished updating {updated} posts to full 3,000+ word depth!")
    log("=" * 60)

if __name__ == "__main__":
    update_all_database_posts()
