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
headers = {"Content-Type": "application/json"}

# Search for the Electrolyzer Calculator page
res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?search=Electrolyzer+Calculator", auth=auth)
if res.status_code == 200 and len(res.json()) > 0:
    page_id = res.json()[0]['id']
    print(f"Found Electrolyzer Calculator at Page ID: {page_id}")
    
    html_file_path = os.path.join(os.getcwd(), "widgets", "advanced_calculator.html")
    with open(html_file_path, "r", encoding="utf-8") as f:
        raw_html = f.read()

    gutenberg_content = f"<!-- wp:html -->\n{raw_html}\n<!-- /wp:html -->"

    payload = {
        "content": gutenberg_content
    }

    res_update = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{page_id}", headers=headers, auth=auth, json=payload)
    if res_update.status_code == 200:
        print("Successfully updated the Electrolyzer Calculator with live conversions!")
    else:
        print(f"Failed to update page: {res_update.text}")
else:
    print(f"Failed to find page: {res.status_code}")
