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

# Search for the calculator pages
res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?search=calculator", auth=auth)
if res.status_code == 200:
    for page in res.json():
        print(f"Title: {page['title']['rendered']}")
        print(f"URL: {page['link']}\n")
else:
    print(f"Failed to fetch pages: {res.status_code}")
