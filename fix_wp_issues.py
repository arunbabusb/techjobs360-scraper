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
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def update_author_profile():
    print("Attempting to update 'admin' display name...")
    # Get users
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/users", headers=headers, auth=auth)
    if res.status_code == 200:
        users = res.json()
        admin_user = next((u for u in users if u['slug'] == 'admin'), None)
        if admin_user:
            user_id = admin_user['id']
            payload = {
                "name": "Arun | Chief Engineer",
                "description": "Avoltium Editorial Team - Bringing you expert insights and engineering deep-dives on the global Green Hydrogen and Renewable Energy transition."
            }
            update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/users/{user_id}", headers=headers, auth=auth, json=payload)
            if update_res.status_code == 200:
                print("-> Successfully updated Author Name to 'Arun | Chief Engineer'!")
            else:
                print(f"-> Failed to update author: {update_res.text}")
    else:
        print("-> Could not fetch users.")

if __name__ == "__main__":
    update_author_profile()
