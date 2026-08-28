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

# 1. Delete old wrong menu items (518, 519, 540)
for old_id in [518, 519, 540]:
    requests.delete(f"{WP_URL}/wp-json/wp/v2/menu-items/{old_id}?force=true", auth=auth)
    print(f"Deleted old menu item {old_id}")

# 2. Add Electrolyzer Calculator to Menu 44, parent 196
payload_1 = {
    "title": "Electrolyzer Calculator",
    "url": "https://www.avoltium.in/electrolyzer-calculator/",
    "status": "publish",
    "menus": 44,
    "parent": 196,
    "type": "custom"
}
res1 = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", auth=auth, headers=headers, json=payload_1)
if res1.status_code == 201:
    print("Added Electrolyzer Calculator to TOOLS menu!")
else:
    print(f"Error adding 1: {res1.text}")

# 3. Add Water Calculator to Menu 44, parent 196
payload_2 = {
    "title": "Water Consumption Calculator",
    "url": "https://www.avoltium.in/water-consumption-treatment-calculator/",
    "status": "publish",
    "menus": 44,
    "parent": 196,
    "type": "custom"
}
res2 = requests.post(f"{WP_URL}/wp-json/wp/v2/menu-items", auth=auth, headers=headers, json=payload_2)
if res2.status_code == 201:
    print("Added Water Consumption Calculator to TOOLS menu!")
else:
    print(f"Error adding 2: {res2.text}")
