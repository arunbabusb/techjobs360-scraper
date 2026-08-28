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

def remove_duplicates():
    print("Fetching all posts to check for duplicates...")
    posts = []
    page = 1
    while True:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth)
        if res.status_code != 200:
            if res.status_code == 400: # past last page
                break
            print(f"Error fetching posts: {res.text}")
            break
        
        batch = res.json()
        if not batch:
            break
            
        posts.extend(batch)
        print(f"Fetched {len(posts)} posts so far...")
        page += 1

    # Find duplicates
    title_map = {}
    duplicates = []
    
    for post in posts:
        # Clean title for comparison
        title = post['title']['rendered'].strip().lower()
        if title in title_map:
            duplicates.append(post)
        else:
            title_map[title] = post
            
    if not duplicates:
        print("No duplicate articles found!")
        return

    print(f"Found {len(duplicates)} duplicate articles. Moving them to trash...")
    for post in duplicates:
        title = post['title']['rendered']
        print(f"Deleting duplicate: '{title}' (ID: {post['id']})")
        del_res = requests.delete(f"{WP_URL}/wp-json/wp/v2/posts/{post['id']}", headers=headers, auth=auth)
        if del_res.status_code == 200:
            print(" -> Moved to trash.")
        else:
            print(f" -> Failed to delete: {del_res.text}")

if __name__ == "__main__":
    remove_duplicates()
