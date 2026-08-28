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
import time

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# Define category mapping for standardizing
CATEGORY_MAPPING = {
    "Hydrogen Policy & Market": ["policy", "subsidy", "market", "approve", "investment", "budget"],
    "Electrolyzer Technology": ["electrolyzer", "pem", "alkaline", "soec", "efficiency"],
    "Balance of Plant (BOP)": ["bop", "compressor", "storage", "cooling", "balance of plant"],
    "Water Treatment Systems": ["water", "ultrapure", "upw", "desalination", "ro"],
    "Pumps & Valves": ["pump", "valve", "piping", "seal", "leak"],
    "Industry News": ["ship", "train", "vehicle", "refinery", "steel", "oil", "gas", "shell", "launch"]
}

def get_or_create_category(name):
    # Check if category exists
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?search={name}", headers=headers, auth=auth)
    if res.status_code == 200:
        cats = res.json()
        for c in cats:
            if c['name'].lower() == name.lower():
                return c['id']
    # Create if not exists
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/categories", headers=headers, auth=auth, json={"name": name})
    if res.status_code == 201:
        return res.json()['id']
    return None

def determine_category_ids(title):
    title_lower = title.lower()
    matched_cats = []
    for cat_name, keywords in CATEGORY_MAPPING.items():
        if any(kw in title_lower for kw in keywords):
            cat_id = get_or_create_category(cat_name)
            if cat_id:
                matched_cats.append(cat_id)
    
    if not matched_cats:
        # Default fallback if nothing matches
        default_id = get_or_create_category("Green Hydrogen")
        if default_id: matched_cats.append(default_id)
        
    return matched_cats

def process_categories():
    page = 1
    total_processed = 0
    
    print("Starting massive re-categorization of old posts...")
    while True:
        try:
            res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth)
            if res.status_code != 200: break
            posts = res.json()
            if not posts: break
                
            for post in posts:
                post_id = post['id']
                title = post['title']['rendered']
                
                # Check current categories. If it only has category ID 1 (Uncategorized) or 8 (News), update it.
                cat_ids = determine_category_ids(title)
                if cat_ids:
                    update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json={'categories': cat_ids})
                    if update_res.status_code == 200:
                        print(f"  -> Categorized '{title[:30]}...' to {cat_ids}")
                        total_processed += 1
                
                time.sleep(1) 
            page += 1
        except Exception as e:
            print(f"Error: {e}")
            break
            
    print(f"\nDone! Re-categorized {total_processed} posts.")

if __name__ == "__main__":
    process_categories()
