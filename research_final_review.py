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

print("--- Checking Front Page Settings ---")
res_settings = requests.get(f"{WP_URL}/wp-json/wp/v2/settings", auth=auth)
if res_settings.status_code == 200:
    settings = res_settings.json()
    print(f"Show on front: {settings.get('show_on_front')}")
    print(f"Page on front ID: {settings.get('page_on_front')}")
else:
    print(f"Failed to fetch settings: {res_settings.status_code}")

print("\\n--- Checking Important Pages ---")
# Find Privacy Policy and About Us
res_pages = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?per_page=100", auth=auth)
if res_pages.status_code == 200:
    pages = res_pages.json()
    for page in pages:
        title = page['title']['rendered'].upper()
        if "PRIVACY" in title or "ABOUT" in title:
            content = page['content']['rendered']
            print(f"\\nPage: {title}")
            print(f"Word count: {len(content.split())}")
            if "PRIVACY" in title:
                has_adsense = "AdSense" in content or "DoubleClick" in content or "Google" in content
                print(f"Mentions AdSense/Google Cookies? {has_adsense}")
else:
    print("Failed to fetch pages")
