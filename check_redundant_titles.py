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

# Fetch Categories
res_cat = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", auth=auth)
if res_cat.status_code == 200:
    categories = res_cat.json()
    print("Categories:")
    for c in categories:
        print(f" - {c['id']}: {c['name']} (slug: {c['slug']}) - Count: {c['count']}")
else:
    print("Failed to fetch categories.")

# Fetch Menu Items to see if they are in the menu
res_menus = requests.get(f"{WP_URL}/wp-json/wp/v2/menu-items?per_page=100", auth=auth)
if res_menus.status_code == 200:
    menu_items = res_menus.json()
    print("\nMenu Items:")
    for m in menu_items:
        print(f" - {m['id']}: {m['title']['rendered']} (Type: {m['type_label']}, Menu: {m['menus']})")
else:
    print("Failed to fetch menus.")
