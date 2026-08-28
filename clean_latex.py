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

print("Cleaning up raw LaTeX from the latest post...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=1&orderby=date&order=desc", auth=auth)
if res.status_code == 200:
    post = res.json()[0]
    post_id = post['id']
    content = post['content']['rendered']
    
    # Remove raw LaTeX syntax like ($\Delta H/\cnd$), $\Delta G^\circ$, \eta, \text{}, etc.
    clean_content = content
    clean_content = re.sub(r'\\\$([^\$]+)\\\$', r'<b>\1</b>', clean_content)
    clean_content = re.sub(r'\$([^\$]+)\$', r'<b>\1</b>', clean_content)
    clean_content = clean_content.replace(r'\cnd', '').replace(r'\text', '').replace('{', '').replace('}', '').replace('\\', '')
    
    if clean_content != content:
        payload = {"content": clean_content}
        up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
        if up_res.status_code == 200:
            print(f"Successfully cleaned up LaTeX formatting for post ID {post_id}!")
        else:
            print(f"Failed to update post: {up_res.status_code}")
    else:
        print("No raw LaTeX found to clean.")
else:
    print(f"Failed to fetch post: {res.status_code}")
