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

# Check available routes for menus
res = requests.get(f"{WP_URL}/wp-json/", auth=auth)
if res.status_code == 200:
    data = res.json()
    routes = data.get("routes", {})
    menu_routes = [r for r in routes.keys() if 'menu' in r.lower()]
    print("Available Menu Routes:", menu_routes)
else:
    print("Failed to fetch routes", res.status_code)
