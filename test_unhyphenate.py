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

print("Testing Un-hyphenation regex on Post 401 (Haryana Policy)...")

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?search=Haryana&per_page=1", auth=auth)
if res.status_code == 200:
    p = res.json()[0]
    p_id = p['id']
    content = p['content']['rendered']
    
    print(f"Corrupted Content snippet (ID {p_id}):")
    print(content[:200])
    
    # Unhyphenation regex: remove en-dashes and hyphens inserted between characters
    # Repeatedly collapse hyphens between characters until clean
    unhyphenated = content
    # Remove en-dashes '–'
    unhyphenated = unhyphenated.replace('–', '')
    
    # Remove hyphens inserted between non-whitespace characters
    for _ in range(5):
        unhyphenated = re.sub(r'([a-zA-Z0-9<>/="'"_:;,.#?])-(?=[a-zA-Z0-9<>/="'"_:;,.#?])', r'\1', unhyphenated)
        
    # Clean up any leftover hyphens around tags
    unhyphenated = re.sub(r'<-+', '<', unhyphenated)
    unhyphenated = re.sub(r'-+>', '>', unhyphenated)
    
    print("\n--- RESTORED CLEAN CONTENT SNIPPET ---")
    print(unhyphenated[:300])
