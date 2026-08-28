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

# 1. Get the primary menu ID
res_loc = requests.get(f"{WP_URL}/wp-json/wp/v2/menu-locations", auth=auth)
locations = res_loc.json()
print("Menu Locations:", locations)

# Find primary menu ID (usually 'primary' or 'main' or 'header')
menu_id = None
for loc_name, loc_data in locations.items():
    if 'header' in loc_name or 'primary' in loc_name or 'main' in loc_name:
        if loc_data.get('menu'):
            menu_id = loc_data['menu']
            print(f"Found primary menu ID: {menu_id} at location: {loc_name}")
            break

if not menu_id:
    # Try fetching all menus and grabbing the first one
    res_menus = requests.get(f"{WP_URL}/wp-json/wp/v2/menus", auth=auth)
    menus = res_menus.json()
    if menus:
        menu_id = menus[0]['id']
        print(f"Fallback to first menu ID: {menu_id}")
    else:
        print("No menus found!")
        exit(1)

# 2. Create "Engineering Tools" Custom Link
payload_parent = {
    "title": "Engineering Tools",
    "url": "#",
    "status": "publish",
    "menus": menu_id,
    "type": "custom"
}
res_parent = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", headers=headers, auth=auth, json=payload_parent)
if res_parent.status_code == 201:
    parent_data = res_parent.json()
    parent_id = parent_data['id']
    print(f"Created parent menu item ID: {parent_id}")
    
    # 3. Create "Electrolyzer Calculator" child link (Page ID 505)
    payload_child = {
        "title": "Electrolyzer Calculator",
        "object_id": 505,
        "object": "page",
        "type": "post_type",
        "status": "publish",
        "menus": menu_id,
        "parent": parent_id
    }
    res_child = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", headers=headers, auth=auth, json=payload_child)
    if res_child.status_code == 201:
        print("Successfully created child menu item!")
    else:
        print("Failed to create child item:", res_child.text)
else:
    print("Failed to create parent item:", res_parent.text)

