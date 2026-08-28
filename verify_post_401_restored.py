import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/401", auth=auth)
if res.status_code == 200:
    p = res.json()
    print("Title:", p['title']['rendered'])
    print("--- Content First 300 Chars ---")
    print(p['content']['rendered'][:300])
