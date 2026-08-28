# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import re
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/686", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    clean = re.sub(r'<p>\s*<figure.*?</figure>\s*</p>', '', content, flags=re.DOTALL)
    clean = re.sub(r'<figure.*?</figure>', '', clean, flags=re.DOTALL)
    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/686", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Post 686 cleaned of all duplicate body figures!")
