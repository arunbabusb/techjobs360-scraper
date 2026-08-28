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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=5&orderby=date&order=desc", auth=auth)
if res.status_code == 200:
    posts = res.json()
    print("Top 5 Latest Posts Overall:")
    for p in posts:
        print(f"- {p['title']['rendered']} | Date: {p['date']} | Status: {p['status']}")
else:
    print(f"Failed to fetch posts: {res.status_code}")

# Check for drafts
res_drafts = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?status=draft&per_page=5", auth=auth)
if res_drafts.status_code == 200:
    drafts = res_drafts.json()
    print("\\nTop 5 Latest Drafts:")
    for d in drafts:
        print(f"- {d['title']['rendered']} | Date: {d['date']}")
