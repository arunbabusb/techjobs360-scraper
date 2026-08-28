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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=1&orderby=date&order=desc", auth=auth)
if res.status_code == 200:
    p = res.json()[0]
    print(f"Title: {p['title']['rendered']}")
    print("--- First 500 characters of humanized article ---")
    print(p['content']['rendered'][:500])
