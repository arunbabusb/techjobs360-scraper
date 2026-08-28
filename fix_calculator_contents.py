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

def update_page(page_id, file_name):
    html_file_path = os.path.join(os.getcwd(), "widgets", file_name)
    with open(html_file_path, "r", encoding="utf-8") as f:
        raw_html = f.read()

    gutenberg_content = f"<!-- wp:html -->\n{raw_html}\n<!-- /wp:html -->"
    payload = {"content": gutenberg_content}
    
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{page_id}", headers=headers, auth=auth, json=payload)
    if res.status_code == 200:
        print(f"Successfully updated Page {page_id} with {file_name}")
    else:
        print(f"Failed to update {page_id}: {res.text}")

# Restore Water Calculator
update_page(539, "water_calculator.html")

# Update Electrolyzer Calculator
update_page(505, "advanced_calculator.html")
