import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

res = requests.get(f"{WP_URL}/wp-json/", auth=auth)
if res.status_code == 200:
    routes = res.json().get('routes', {})
    mwai_routes = [r for r in routes.keys() if 'mwai' in r]
    print("Found MWAI routes:")
    for r in mwai_routes:
        print(f"- {r}")
