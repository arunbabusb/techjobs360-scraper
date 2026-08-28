# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import sys
import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    print("--- Verified Snippets ---")
    for phrase in ["m\u03a9\u00b7cm\u00b2", "V<sub>cell</sub>", "Ca<sup>2+</sup>", "H<sub>2</sub>O<sub>2</sub>", "\u00b7OH"]:
        if phrase in content:
            print(f"FOUND phrase: {repr(phrase)}")
        else:
            print(f"NOT FOUND phrase: {repr(phrase)}")
