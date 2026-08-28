import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Deactivating and removing unneeded AI Engine plugin from WordPress...")
# Deactivate
res = requests.post(f"{WP_URL}/wp-json/wp/v2/plugins/ai-engine/ai-engine", headers=headers, auth=auth, json={"status": "inactive"})
if res.status_code == 200:
    print("Deactivated AI Engine plugin.")
    # Delete
    del_res = requests.delete(f"{WP_URL}/wp-json/wp/v2/plugins/ai-engine/ai-engine", auth=auth)
    if del_res.status_code in [200, 204]:
        print("SUCCESS: Deleted AI Engine plugin from WordPress!")
    else:
        print(f"Delete status: {del_res.status_code}")
else:
    print(f"Deactivation status: {res.status_code}")
