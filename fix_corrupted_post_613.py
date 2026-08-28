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

print("Fixing post 613 hyphenation corruption...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    
    # Remove the inserted dashes from empty string replacement
    clean = content.replace('–', '').replace('', '')
    
    # Ensure HTML tags like <div style="..."> are clean
    clean = re.sub(r'<\s+', '<', clean)
    clean = re.sub(r'\s+>', '>', clean)
    
    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/613", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Post 613 hyphenation corruption completely fixed!")
    else:
        print(f"Failed to update post: {up_res.status_code}")
