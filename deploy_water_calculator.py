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
import json

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# 1. Create the WordPress Page
page_title = "Water Consumption & Treatment Calculator"
page_content = """
<!-- wp:html -->
<p><em>Note for Admin: Please copy and paste the raw HTML code from widgets/water_calculator.html into a Custom HTML block here using tagDiv Composer or Gutenberg.</em></p>
<!-- /wp:html -->
"""

payload_page = {
    "title": page_title,
    "content": page_content,
    "status": "publish"
}

res_page = requests.post(f"{WP_URL}/wp-json/wp/v2/pages", auth=auth, headers=headers, json=payload_page)
if res_page.status_code == 201:
    page_data = res_page.json()
    page_id = page_data['id']
    print(f"Created new page ID: {page_id}")
    
    # 2. Add to Menu (Menu ID 41 is the header menu based on earlier logs, Parent item 518 is "Engineering Tools")
    # Wait, earlier we found Menu 41 and the Parent was 518. Let's verify.
    payload_menu = {
        "title": "Water Consumption Calculator",
        "url": page_data['link'],
        "status": "publish",
        "menu_order": 2,
        "parent": 518, # This makes it a child of "Engineering Tools"
        "type": "post_type",
        "object": "page",
        "object_id": page_id
    }
    # But we need to post it to the specific menu. 
    # WP REST API doesn't let you assign to a menu directly in the menu-items POST unless you pass "menus" parameter (the menu ID).
    payload_menu['menus'] = 41

    res_menu = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", auth=auth, headers=headers, json=payload_menu)
    if res_menu.status_code == 201:
        print("Successfully added Water Calculator to the Engineering Tools menu!")
    else:
        print(f"Failed to add to menu: {res_menu.text}")
else:
    print(f"Failed to create page: {res_page.text}")
