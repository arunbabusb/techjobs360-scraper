import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("=========================================================")
print("  WORDPRESS SECURITY & PLUGIN CLEANUP AUDIT FOR AVOLTIUM  ")
print("=========================================================")

res = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=auth)
if res.status_code == 200:
    plugins = res.json()
    print(f"Total Plugins: {len(plugins)}")
    for p in plugins:
        plugin_file = p.get('plugin') # e.g. amp/amp.php
        name = p.get('name')
        status = p.get('status')
        print(f"[{status.upper()}] {name} ({plugin_file})")
        
        # Deactivate / Delete unneeded inactive plugins
        unneeded_inactive = ['amp/amp.php', 'td-mobile-plugin/td-mobile-plugin.php', 'advanced-custom-fields/acf.php', 'fileorganizer/fileorganizer.php']
        
        if plugin_file in unneeded_inactive:
            print(f"--> Attempting cleanup of unneeded plugin: {name}...")
            del_res = requests.delete(f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_file}", auth=auth)
            if del_res.status_code in [200, 204]:
                print(f"    SUCCESS: Deleted unneeded plugin [{name}]!")
            else:
                print(f"    Notice: Delete returned status {del_res.status_code}")
