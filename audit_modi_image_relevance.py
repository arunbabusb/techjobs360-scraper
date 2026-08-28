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

print("Auditing image relevance across all posts attached to PM Modi media (ID 671)...")

# Fetch posts attached to media 671
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?featured_media=671&per_page=50", auth=auth)
if res.status_code == 200:
    posts = res.json()
    for p in posts:
        title = p['title']['rendered']
        p_id = p['id']
        if "Modi" not in title:
            print(f"Removing PM Modi image from unrelated post [{p_id}]: '{title}'...")
            requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"featured_media": 0})
        else:
            print(f"KEPT (Relevant Title) [{p_id}]: '{title}'")
            # Also inject object-position: top center so face is never cropped
            content = p['content']['rendered']
            if "object-position: top center" not in content:
                css = '<style>.td-post-featured-image img, .entry-content img { object-position: top center !important; object-fit: cover !important; }</style>'
                requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"content": css + content})
else:
    print(f"Failed to fetch posts: {res.status_code}")
