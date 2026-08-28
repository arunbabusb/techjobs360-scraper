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

headers = {"Content-Type": "application/json"}
auth = (WP_USERNAME, WP_APP_PASSWORD)

categories_to_create = [
    "News",
    "Electrolyzers",
    "Green Hydrogen",
    "Balance of Plant (BOP)",
    "Pumps",
    "Valves",
    "Water Treatment",
    "Calculators"
]

def create_categories():
    print("Fetching existing categories...")
    response = requests.get(f"{WP_URL}/wp-json/wp/v2/categories", headers=headers, auth=auth)
    
    if response.status_code != 200:
        print(f"Failed to fetch categories. Status: {response.status_code} - {response.text}")
        return {}
        
    existing_categories = {cat['name'].lower(): cat['id'] for cat in response.json()}
    
    category_map = {}
    for cat_name in categories_to_create:
        if cat_name.lower() in existing_categories:
            print(f"Category '{cat_name}' already exists (ID: {existing_categories[cat_name.lower()]}).")
            category_map[cat_name] = existing_categories[cat_name.lower()]
        else:
            print(f"Creating category '{cat_name}'...")
            payload = {"name": cat_name}
            res = requests.post(f"{WP_URL}/wp-json/wp/v2/categories", headers=headers, auth=auth, json=payload)
            if res.status_code in (200, 201):
                new_id = res.json()['id']
                print(f" -> Created! ID: {new_id}")
                category_map[cat_name] = new_id
            else:
                print(f" -> Failed to create. {res.text}")
                
    return category_map

def move_existing_posts(news_cat_id):
    print("\nFetching all existing posts to move them to the News category...")
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts", headers=headers, auth=auth)
    if res.status_code != 200:
        print("Failed to fetch posts.")
        return
        
    posts = res.json()
    print(f"Found {len(posts)} posts.")
    for post in posts:
        post_id = post['id']
        payload = {"categories": [news_cat_id]}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
        if update_res.status_code == 200:
            print(f" -> Moved post '{post['title']['rendered']}' to News category.")
        else:
            print(f" -> Failed to move post {post_id}.")

if __name__ == "__main__":
    print("Starting Avoltium Architecture Setup...")
    cat_map = create_categories()
    
    if "News" in cat_map:
        news_id = cat_map["News"]
        move_existing_posts(news_id)
        print(f"\nSUCCESS! Your 'News' category ID is: {news_id}")
        print("Please use this ID in daily_news_bot.py")
    else:
        print("\nERROR: Could not determine the ID for the 'News' category.")
