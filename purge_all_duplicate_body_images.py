# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "beautifulsoup4"
# ]
# ///
import os
import requests
import re
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("=========================================================")
print("  PURGING ALL DUPLICATE BODY IMAGES ACROSS ENTIRE SITE  ")
print("=========================================================")

page = 1
total_purged = 0

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=50&page={page}", auth=auth)
    if res.status_code != 200:
        break
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        content = p['content']['rendered']
        
        # Remove any <figure class="avoltium-article-image"...> or prepended <figure> tags
        if '<figure' in content:
            clean_content = re.sub(r'<figure[^>]*>.*?</figure>\s*', '', content, count=1, flags=re.DOTALL)
            if clean_content != content:
                up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"content": clean_content})
                if up_res.status_code == 200:
                    print(f"PURGED duplicate body figure image from [{p_id}]: {title}")
                    total_purged += 1
                else:
                    print(f"Failed to update post [{p_id}]: {up_res.status_code}")
                    
    page += 1

print(f"\nSUCCESS: Purged duplicate body images from {total_purged} posts across the site!")
