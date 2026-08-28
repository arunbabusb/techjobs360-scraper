import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Creating Shortcode block widget...")

# 1. Create a Custom HTML widget containing the shortcode
payload = {
    "id_base": "custom_html",
    "sidebar": "sidebar-1",
    "instance": {
        "raw": {
            "content": "[tj360_sidebar_filters]"
        }
    }
}

res = requests.post(f"{WP_URL}/wp-json/wp/v2/widgets", headers=headers, auth=auth, json=payload)
if res.status_code == 201:
    widget_id = res.json()['id']
    print(f"Created widget: {widget_id}")
    
    # 2. Get current sidebar widgets
    sidebar_res = requests.get(f"{WP_URL}/wp-json/wp/v2/sidebars/sidebar-1", auth=auth)
    current_widgets = sidebar_res.json().get('widgets', [])
    
    # Ensure it's at the top
    if widget_id in current_widgets:
        current_widgets.remove(widget_id)
    new_widgets = [widget_id] + current_widgets
    
    # 3. Update sidebar order
    update_res = requests.post(
        f"{WP_URL}/wp-json/wp/v2/sidebars/sidebar-1", 
        headers=headers, 
        auth=auth, 
        json={"widgets": new_widgets}
    )
    print(f"Sidebar updated: {update_res.status_code}")
else:
    print(f"Failed to create widget: {res.status_code} {res.text}")
