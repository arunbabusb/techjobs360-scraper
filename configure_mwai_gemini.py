import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Configuring AI Engine plugin for Gemini via /mwai/v1/settings/update...")

# 1. Fetch options
res = requests.get(f"{WP_URL}/wp-json/mwai/v1/settings/options", auth=auth)
if res.status_code == 200:
    options = res.json()
    print("Fetched current AI Engine options.")
    
    # Update Google / Gemini settings
    options['googleApiKey'] = GEMINI_API_KEY
    options['defaultProvider'] = 'google'
    options['defaultModel'] = 'gemini-2.0-flash'
    
    # Save back
    up_res = requests.post(f"{WP_URL}/wp-json/mwai/v1/settings/update", headers=headers, auth=auth, json={"options": options})
    if up_res.status_code == 200:
        print("SUCCESS: Configured Gemini API Key in AI Engine plugin!")
        
        # Test connection
        test_res = requests.post(f"{WP_URL}/wp-json/mwai/v1/ai/test_connection", headers=headers, auth=auth, json={"provider": "google"})
        print(f"Connection test result: {test_res.status_code} | {test_res.text}")
    else:
        print(f"Failed updating options: {up_res.status_code} | {up_res.text}")
else:
    print(f"Failed fetching options: {res.status_code} | {res.text}")
