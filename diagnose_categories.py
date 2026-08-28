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

print("--- Verifying Post Categories ---")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=5", auth=auth)
if res.status_code == 200:
    for p in res.json():
        print(f"Post: {p['title']['rendered']} | Categories: {p['categories']}")

print("\\n--- Checking Homepage TagDiv Shortcodes ---")
res_home = requests.get(f"{WP_URL}/wp-json/wp/v2/pages/68", auth=auth)
if res_home.status_code == 200:
    content = res_home.json()['content']['raw'] # Getting raw shortcode content if possible
    if not content: 
        content = res_home.json()['content']['rendered']
    
    # Just print the first 2000 chars to see the shortcode structure
    print(content[:2000])
    
    # Find all instances of category_ids or category_id
    import re
    filters = re.findall(r'category_id[s]?="([^"]*)"', content)
    print(f"\\nFound category filters in homepage shortcodes: {filters}")
else:
    print("Failed to fetch homepage")
