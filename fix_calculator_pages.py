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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?per_page=50", auth=auth)
if res.status_code == 200:
    for page in res.json():
        if "Calculator" in page['title']['rendered']:
            print(f"ID: {page['id']} | Title: {page['title']['rendered']}")
