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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/menu-items?per_page=100", auth=auth)
if res.status_code == 200:
    items = res.json()
    for item in items:
        print(f"ID: {item['id']} | Title: {item['title']['rendered']} | Menu ID: {item['menus']} | Parent: {item['parent']}")
else:
    print(f"Failed to fetch menus: {res.status_code}")
