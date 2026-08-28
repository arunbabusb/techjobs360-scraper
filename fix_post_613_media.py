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

print("Attaching featured media to post 613...")
payload = {"featured_media": 615}
res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/613", headers=headers, auth=auth, json=payload)
if res.status_code == 200:
    print("Successfully attached featured image to post 613!")
else:
    print(f"Failed to attach media: {res.status_code}")
