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

print("--- Updating Author Bio ---")
# Get current user
res_me = requests.get(f"{WP_URL}/wp-json/wp/v2/users/me", auth=auth)
if res_me.status_code == 200:
    user_id = res_me.json()['id']
    bio = "Arun is the Chief Engineer and Editorial Director at Avoltium. With extensive experience in Balance of Plant (BOP) architecture, green hydrogen generation, and industrial water treatment systems, he provides authoritative insights and technical analysis for the global energy transition."
    
    payload = {
        "description": bio,
        "name": "Arun - Chief Engineer"
    }
    update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/users/{user_id}", headers=headers, auth=auth, json=payload)
    if update_res.status_code == 200:
        print("Successfully updated author biography (E-E-A-T credentials established).")
    else:
        print(f"Failed to update user: {update_res.status_code}")
else:
    print(f"Failed to fetch user: {res_me.status_code}")
