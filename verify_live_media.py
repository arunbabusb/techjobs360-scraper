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

print("Checking latest posts & featured media status...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=3&orderby=date&order=desc", auth=auth)
if res.status_code == 200:
    posts = res.json()
    for p in posts:
        media_id = p.get('featured_media')
        print(f"- Post: '{p['title']['rendered']}' | ID: {p['id']} | Featured Media ID: {media_id}")
        if media_id:
            m_res = requests.get(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", auth=auth)
            if m_res.status_code == 200:
                print(f"  -> Media URL: {m_res.json().get('source_url')}")
else:
    print(f"Failed to fetch posts: {res.status_code}")
