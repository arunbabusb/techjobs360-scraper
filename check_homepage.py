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
    print("Content snippet (first 1000 chars):")
    print(content[:1000])
    print("\n--- Searches ---")
    print("gadgets in content:", 'gadgets' in content.lower())
    print("entertainment in content:", 'entertainment' in content.lower())
    print("lifestyle in content:", 'lifestyle' in content.lower())
    
    with open("homepage_raw.txt", "w", encoding="utf-8") as f:
        f.write(content)
else:
    print("Failed", res.status_code, res.text)
