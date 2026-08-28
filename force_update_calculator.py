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

# The ID of the Water Consumption Calculator page we just created
PAGE_ID = 539 

# Read the raw HTML file
html_file_path = os.path.join(os.getcwd(), "widgets", "water_calculator.html")
with open(html_file_path, "r", encoding="utf-8") as f:
    raw_html = f.read()

# Wrap the HTML in a WordPress Custom HTML block (Gutenberg) format
gutenberg_content = f"<!-- wp:html -->\n{raw_html}\n<!-- /wp:html -->"

payload = {
    "content": gutenberg_content
}

res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{PAGE_ID}", headers=headers, auth=auth, json=payload)
if res.status_code == 200:
    print("Successfully pushed the raw HTML and JavaScript to the WordPress page!")
else:
    print(f"Failed to update page: {res.status_code} - {res.text}")
