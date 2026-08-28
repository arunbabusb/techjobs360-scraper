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

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    print("--- Post 613 Formula Area Snippet ---")
    lines = content.split('\n')
    for line in lines:
        if "V_cell" in line or "V_rev" in line or "Vcell" in line or "eta" in line or "V =" in line or "V=" in line:
            print(line[:300])
else:
    print(f"Failed to fetch post 613: {res.status_code}")
