import os
import requests
import html
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

def check_dupes():
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100", auth=auth)
    posts = res.json()
    print(f"Total posts fetched: {len(posts)}")
    for p in posts:
        title = html.unescape(p['title']['rendered'])
        if "Hydrogen for Heritage" in title:
            print(f"ID: {p['id']}, Title: {title}, Status: {p['status']}")
            
if __name__ == "__main__":
    check_dupes()
