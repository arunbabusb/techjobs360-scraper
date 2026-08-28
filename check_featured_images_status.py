import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

print("Checking Featured Media IDs across posts...")

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=20", auth=auth)
if res.status_code == 200:
    posts = res.json()
    with_media = 0
    without_media = 0
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        media_id = p.get('featured_media', 0)
        if media_id > 0:
            print(f"[WITH MEDIA {media_id}] Post [{p_id}]: {title[:50]}")
            with_media += 1
        else:
            print(f"[NO MEDIA] Post [{p_id}]: {title[:50]}")
            without_media += 1
            
    print(f"\nSummary: {with_media} posts with media, {without_media} posts without media.")
else:
    print(f"Failed to fetch posts: {res.status_code}")
