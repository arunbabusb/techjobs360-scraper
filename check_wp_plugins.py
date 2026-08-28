import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

print("Checking installed plugins on Avoltium.in...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=auth)
if res.status_code == 200:
    plugins = res.json()
    print(f"Total Plugins Found: {len(plugins)}")
    for p in plugins:
        print(f"- {p.get('name')} | Status: {p.get('status')} | Version: {p.get('version')}")
else:
    print(f"Plugins endpoint returned status {res.status_code}. Checking alternative plugin endpoints...")
