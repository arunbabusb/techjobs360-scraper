import os
import re
import json
import base64
import requests
import html
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

WP_URL = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = ""

if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if "TECHJOBS_WP_APP_PASSWORD" in line:
                WP_APP_PASS = line.split("=", 1)[1].strip().strip('"').strip("'")
            elif not WP_APP_PASS and "WP_APP_PASSWORD" in line:
                WP_APP_PASS = line.split("=", 1)[1].strip().strip('"').strip("'")
            if "TECHJOBS_WP_USERNAME" in line:
                WP_USERNAME = line.split("=", 1)[1].strip().strip('"').strip("'")

creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()

session = requests.Session()
retries = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
session.mount("https://", HTTPAdapter(max_retries=retries))
session.headers.update({
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
})

def log(msg):
    print(f"[SYNC] {msg}", flush=True)

# Pre-fetch existing job_listings to prevent duplicate posts
existing_slugs = set()
try:
    r = session.get(f"{WP_URL}/?rest_route=/wp/v2/job-listings&per_page=100&_fields=id,slug,title", timeout=20)
    if r.status_code == 200:
        for item in r.json():
            existing_slugs.add(item.get("slug"))
        log(f"Cached {len(existing_slugs)} existing job listing slugs.")
except Exception as e:
    log(f"Listing cache note: {e}")

# Fetch posts published today
today_posts = []
page = 1
while True:
    try:
        url = f"{WP_URL}/wp-json/wp/v2/posts?after=2026-10-02T00:00:00&per_page=30&page={page}&_fields=id,date,title,content,slug,featured_media"
        res = session.get(url, timeout=25)
        if res.status_code != 200:
            break
        data = res.json()
        if not data:
            break
        today_posts.extend(data)
        if len(data) < 30:
            break
        page += 1
    except Exception as e:
        log(f"Error fetching posts page {page}: {e}")
        break

log(f"Found {len(today_posts)} posts published today (2026-10-02).")

# Category mapping
def get_cat_id(title, content):
    text = (title + " " + content[:500]).lower()
    if any(k in text for k in ["ai", "machine learning", "data science", "data engineer", "deep learning"]):
        return 84  # Data Science & AI
    if any(k in text for k in ["cloud", "devops", "sre", "infrastructure", "site reliability"]):
        return 85  # Cloud & DevOps
    if any(k in text for k in ["backend", "java", "golang", "python developer"]):
        return 80  # Backend Development
    if any(k in text for k in ["frontend", "react", "angular", "ui/ux", "web developer"]):
        return 83  # Frontend Development
    if any(k in text for k in ["full stack", "fullstack"]):
        return 87  # Full Stack Development
    if any(k in text for k in ["qa", "tester", "quality", "automation engineer"]):
        return 71  # QA & Testing
    if any(k in text for k in ["product manager", "product owner"]):
        return 809 # Product Management
    return 62      # Software Engineering

def get_job_type_id(title, loc):
    t = (title + " " + loc).lower()
    if "remote" in t:
        return 51   # Remote
    if "intern" in t:
        return 6    # Internship
    if "fresher" in t or "graduate" in t or "trainee" in t:
        return 784  # Fresher
    return 2        # Full Time

created_count = 0
for post in today_posts:
    raw_title = post.get("title", {}).get("rendered", "")
    # Unescape HTML entities
    title_clean = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
    
    # Parse company from title ("Role at Company")
    company = "Tech Company"
    if " at " in title_clean:
        company = title_clean.split(" at ")[-1].strip()
    elif " – " in title_clean:
        company = title_clean.split(" – ")[-1].strip()
        
    slug = post.get("slug")
    if slug in existing_slugs:
        continue
        
    raw_content = post.get("content", {}).get("rendered", "")
    
    # Extract apply link using regex
    apply_url = f"{WP_URL}/{slug}/"
    links = re.findall(r'href=["\'](https?://[^"\']+)["\']', raw_content)
    for href in links:
        if any(ats in href for ats in ["greenhouse.io", "lever.co", "myworkdayjobs.com", "smartrecruiters.com", "ashbyhq.com", "taleo.net", "icims.com"]):
            apply_url = href
            break
            
    # Extract location using regex
    loc = "India"
    loc_match = re.search(r'Location\s*[:\-\|]?\s*([^\n<]+)', raw_content, re.IGNORECASE)
    if loc_match:
        loc = re.sub(r'<[^>]+>', '', loc_match.group(1)).strip()[:50]
                
    cat_id = get_cat_id(title_clean, raw_content)
    type_id = get_job_type_id(title_clean, loc)
    is_rem = 1 if "remote" in (loc + " " + title_clean).lower() else 0
    
    payload = {
        "title": title_clean,
        "slug": slug,
        "content": raw_content,
        "status": "publish",
        "featured_media": post.get("featured_media") or 0,
        "job-categories": [cat_id],
        "job-types": [type_id],
        "meta": {
            "_company_name": company,
            "_job_location": loc,
            "_application": apply_url,
            "_remote_position": is_rem,
            "_filled": 0,
            "_featured": 0
        }
    }
    
    try:
        r = session.post(f"{WP_URL}/?rest_route=/wp/v2/job-listings", json=payload, timeout=20)
        if r.status_code in [200, 201]:
            jid = r.json().get("id")
            existing_slugs.add(slug)
            created_count += 1
            log(f"[{created_count}] Published Job Listing: ID {jid} -> {title_clean} ({company})")
        else:
            log(f"Listing publish note for {slug}: HTTP {r.status_code}")
    except Exception as e:
        log(f"Error publishing listing {slug}: {e}")

log(f"\nCompleted! Successfully synchronized {created_count} job listings into WP Job Manager / Homepage.")
