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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages/68?context=edit", auth=auth)
if res.status_code == 200:
    content = res.json().get('content', {}).get('raw', '')
    print("--- Homepage Content Analysis ---")
    print(f"Contains 'Trending In Mobile': {'Trending In Mobile' in content}")
    print(f"Contains 'Latest Articles': {'Latest Articles' in content}")
    print(f"Contains 'Stay on op': {'Stay on op' in content}")
    print(f"Contains 'App Store': {'App Store' in content}")
else:
    print("Failed to fetch homepage")
