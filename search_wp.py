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

def search_term(term):
    print(f"\nSearching for '{term}'...")
    # Search posts
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?search={term}", auth=auth)
    if res.status_code == 200 and res.json():
        for item in res.json():
            print(f" Found in POST: {item['id']} - {item.get('title',{}).get('rendered')}")
            
    # Search pages
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?search={term}", auth=auth)
    if res.status_code == 200 and res.json():
        for item in res.json():
            print(f" Found in PAGE: {item['id']} - {item.get('title',{}).get('rendered')}")
            
    # Check custom post types for td-composer templates
    # We might not have direct API access to tdb_templates unless they are exposed in REST.
    # We can try to list types
    res_types = requests.get(f"{WP_URL}/wp-json/wp/v2/types", auth=auth)
    if res_types.status_code == 200:
        for t, data in res_types.json().items():
            if 'rest_base' in data and data['rest_base'] not in ['posts', 'pages']:
                base = data['rest_base']
                res_custom = requests.get(f"{WP_URL}/wp-json/wp/v2/{base}?search={term}", auth=auth)
                if res_custom.status_code == 200 and res_custom.json():
                    for item in res_custom.json():
                         print(f" Found in {t}: {item['id']} - {item.get('title',{}).get('rendered')}")

search_term('gadgets')
search_term('entertainment')
search_term('lifestyle')
