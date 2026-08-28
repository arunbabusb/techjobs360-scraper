# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import re
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Fixing hyphenation corruption on Post 686...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/686", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    
    # 1. Remove the hyphenated figure string completely
    clean = re.sub(r'-\s*<-\s*f-\s*i-\s*g-\s*u-\s*r-\s*e-.*?-\s*<-\s*/\s*f-\s*i-\s*g-\s*u-\s*r-\s*e-\s*>-', '', content, flags=re.DOTALL)
    
    # 2. Strip any remaining string replacement dashes
    clean = clean.replace('–', '').replace('', '')
    
    # 3. Clean up HTML tag spacing
    clean = re.sub(r'<\s+', '<', clean)
    clean = re.sub(r'\s+>', '>', clean)
    
    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/686", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Post 686 hyphenation corruption completely fixed!")
    else:
        print(f"Failed to update post 686: {up_res.status_code}")
else:
    print(f"Failed to fetch post 686: {res.status_code}")
