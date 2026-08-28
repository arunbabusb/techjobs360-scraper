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

print("Setting up AI Engine WordPress Plugin with Gemini API Key...")

# Read current options or check REST endpoints for MWAI
res = requests.get(f"{WP_URL}/wp-json/mwai/v1/options", auth=auth)
if res.status_code == 200:
    opts = res.json()
    print("Found MWAI options endpoint!")
    # Update google apiKey
    opts['googleApiKey'] = GEMINI_API_KEY
    opts['defaultProvider'] = 'google'
    opts['defaultModel'] = 'gemini-2.0-flash'
    up_res = requests.post(f"{WP_URL}/wp-json/mwai/v1/options", headers=headers, auth=auth, json=opts)
    if up_res.status_code == 200:
        print("SUCCESS: Configured Gemini API Key in AI Engine plugin via MWAI REST API!")
    else:
        print(f"Failed updating MWAI options: {up_res.status_code}")
else:
    print(f"MWAI options GET status: {res.status_code}. Checking alternative endpoints...")
    # Check general options
    g_res = requests.get(f"{WP_URL}/wp-json/wp/v2/settings", auth=auth)
    print(f"Settings status: {g_res.status_code}")
