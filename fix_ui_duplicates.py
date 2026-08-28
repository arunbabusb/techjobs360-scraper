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

def fix_ui_duplicates():
    print("Fetching homepage (ID 68) to fix UI grid duplication...")
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages/68?context=edit", auth=auth)
    if res.status_code != 200:
        print("Failed to fetch homepage")
        return

    page_data = res.json()
    content_raw = page_data['content']['raw']

    # The issue is that multiple blocks are using sort="random_posts" or pulling the same latest posts without an offset.
    # Let's replace sort="random_posts" with nothing, and add an offset to each block sequentially.
    
    # We will find all [td_flex_block_1 ... ] and inject an offset.
    blocks = re.findall(r'\[td_flex_block_1.*?\]', content_raw)
    
    new_content = content_raw
    current_offset = 0
    
    for block in blocks:
        # Extract limit
        limit_match = re.search(r'limit="(\d+)"', block)
        limit = int(limit_match.group(1)) if limit_match else 5
        
        # Remove sort="random_posts"
        new_block = block.replace('sort="random_posts"', '')
        
        # Add offset
        # Only add offset if it doesn't have one
        if 'offset="' not in new_block:
            # insert offset before the closing bracket
            new_block = new_block[:-1] + f' offset="{current_offset}"]'
            
        new_content = new_content.replace(block, new_block, 1)
        current_offset += limit

    if new_content != content_raw:
        print(f"Applied offsets to prevent duplicate UI cards (Total offset reached: {current_offset})")
        payload = {"content": new_content}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/68", headers=headers, auth=auth, json=payload)
        if update_res.status_code == 200:
            print("Successfully updated the homepage grid to eliminate visual duplicates!")
        else:
            print(f"Failed to update homepage: {update_res.text}")
    else:
        print("No changes made to homepage.")

if __name__ == "__main__":
    fix_ui_duplicates()
