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

print("--- Fixing Homepage TagDiv Shortcodes ---")
res_home = requests.get(f"{WP_URL}/wp-json/wp/v2/pages/68?context=edit", auth=auth)
if res_home.status_code == 200:
    page_data = res_home.json()
    content_raw = page_data['content']['raw']
    
    # Let's remove all category_id="something" and category_ids="something" from the tagDiv shortcodes
    # This will force the blocks to just display the latest global posts.
    new_content = re.sub(r'category_id(s)?="[^"]*"', '', content_raw)
    
    if new_content != content_raw:
        print("Found restrictive category filters on the homepage grid. Removing them...")
        payload = {"content": new_content}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/68", headers=headers, auth=auth, json=payload)
        
        if update_res.status_code == 200:
            print("Successfully updated the homepage layout to show ALL latest articles!")
        else:
            print(f"Failed to update homepage: {update_res.status_code} - {update_res.text}")
    else:
        print("No category filters found to remove.")
else:
    print(f"Failed to fetch homepage: {res_home.status_code}")
