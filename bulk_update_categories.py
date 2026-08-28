# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# Category IDs
# 12: Technical Articles

print("Fetching all posts to bulk assign to 'Technical Articles'...")
page = 1
total_updated = 0

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", auth=auth)
    if res.status_code != 200:
        break
        
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        current_cats = p.get('categories', [])
        if 12 not in current_cats:
            current_cats.append(12)
            
            payload = {"categories": current_cats}
            update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p['id']}", headers=headers, auth=auth, json=payload)
            if update_res.status_code == 200:
                print(f"Updated: {p['title']['rendered']}")
                total_updated += 1
            else:
                print(f"Failed to update post ID {p['id']}")
    
    page += 1

print(f"\\nDone! Successfully bulk assigned {total_updated} articles to the 'Technical Articles' category.")
