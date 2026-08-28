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
import json

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def fetch_pages():
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?per_page=100", headers=headers, auth=auth)
    if res.status_code == 200:
        pages = res.json()
        print("Pages found:")
        for p in pages:
            print(f"- {p['title']['rendered']} (ID: {p['id']})")
    else:
        print("Failed to fetch pages:", res.text)

if __name__ == "__main__":
    fetch_pages()
