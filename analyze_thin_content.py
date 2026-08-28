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

print("--- Fetching sample posts to analyze for 'Thin Content' ---")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=3", auth=auth)
if res.status_code == 200:
    posts = res.json()
    for p in posts:
        title = p['title']['rendered']
        content = p['content']['rendered']
        word_count = len(content.split())
        has_images = "<img" in content
        has_h2 = "<h2" in content
        print(f"\\nTitle: {title}")
        print(f"Word Count: {word_count}")
        print(f"Contains inline images? {has_images}")
        print(f"Contains subheadings (H2)? {has_h2}")
        print(f"Excerpt: {content[:300]}...")
else:
    print(f"Failed to fetch posts: {res.status_code}")
