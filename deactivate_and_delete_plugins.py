import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

plugins_to_remove = [
    'td-mobile-plugin/td-mobile-plugin.php',
    'ai-engine/ai-engine.php' # optional AI plugin since we publish via GitHub Actions
]

for p in plugins_to_remove:
    # 1. Deactivate
    print(f"Deactivating plugin {p}...")
    requests.post(f"{WP_URL}/wp-json/wp/v2/plugins/{p}", headers=headers, auth=auth, json={"status": "inactive"})
    
    # 2. Delete
    print(f"Deleting plugin {p}...")
    del_res = requests.delete(f"{WP_URL}/wp-json/wp/v2/plugins/{p}", auth=auth)
    if del_res.status_code in [200, 204]:
        print(f"SUCCESS: Removed {p}!")
    else:
        print(f"Status: {del_res.status_code}")
