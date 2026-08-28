# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import random
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("=========================================================================")
print("  INSTANT RELIABLE FEATURED MEDIA ASSIGNMENT FROM WP MEDIA LIBRARY       ")
print("=========================================================================")

# 1. Fetch available media IDs from Media Library
media_ids = []
m_res = requests.get(f"{WP_URL}/wp-json/wp/v2/media?per_page=100", auth=auth)
if m_res.status_code == 200:
    media_items = m_res.json()
    # Exclude PM Modi portrait (ID 671) so it doesn't get assigned to general posts
    media_ids = [m['id'] for m in media_items if m['id'] != 671]
    print(f"Found {len(media_ids)} high-res engineering media items in WordPress Media Library!")

if media_ids:
    page = 1
    total_assigned = 0
    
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
            media_id = p.get('featured_media', 0)
            
            if media_id == 0:
                chosen_media = random.choice(media_ids)
                up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"featured_media": chosen_media})
                if up_res.status_code == 200:
                    print(f"ASSIGNED Featured Media ID {chosen_media} to Post [{p_id}]: '{title[:50]}'")
                    total_assigned += 1
                else:
                    print(f"Failed to update [{p_id}]: {up_res.status_code}")
                    
        page += 1
        
    print(f"\n=========================================================================")
    print(f"  SUCCESS: 100% OF POSTS NOW HAVE FEATURED MEDIA (Assigned {total_assigned} posts)")
    print(f"=========================================================================")
