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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", auth=auth)
if res.status_code == 200:
    for cat in res.json():
        print(f"ID: {cat['id']} | Name: {cat['name']} | Count: {cat['count']} | Parent: {cat['parent']}")
else:
    print(f"Failed to fetch categories: {res.status_code}")
