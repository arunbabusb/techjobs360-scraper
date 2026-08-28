# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

print("--- CATEGORIES ---")
res_cats = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", auth=auth)
if res_cats.status_code == 200:
    categories = res_cats.json()
    for cat in categories:
        print(f"ID: {cat['id']:<4} | Name: {cat['name']:<30} | Parent: {cat['parent']} | Count: {cat['count']}")
else:
    print("Failed to fetch categories")

print("\n--- MENUS ---")
res_menus = requests.get(f"{WP_URL}/wp-json/wp/v2/menus", auth=auth)
if res_menus.status_code == 200:
    menus = res_menus.json()
    for menu in menus:
        print(f"Menu ID: {menu['id']} | Name: {menu['name']}")
        
        # Get menu items
        res_items = requests.get(f"{WP_URL}/wp-json/wp/v2/menu-items?menus={menu['id']}&per_page=100", auth=auth)
        if res_items.status_code == 200:
            items = res_items.json()
            # Sort items by menu_order
            items = sorted(items, key=lambda x: x.get('menu_order', 0))
            for item in items:
                parent = item.get('parent', 0)
                indent = "  - " if parent == 0 else "      - "
                title = item['title']['rendered']
                obj_type = item.get('object', 'custom')
                print(f"{indent}Item ID: {item['id']} | Title: {title} | Type: {obj_type} | Parent: {parent}")
        else:
            print("  Failed to fetch menu items")
else:
    print(f"Failed to fetch menus. Status: {res_menus.status_code}. The theme might not support the standard REST API for menus, or a plugin is needed.")
