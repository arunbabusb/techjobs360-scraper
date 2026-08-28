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

print("=========================================================================")
print("  RESTORING ALL HYPHENATED POSTS BACK TO CLEAN HUMAN READABLE ARTICLES   ")
print("=========================================================================")

def restore_hyphenated_content(text):
    if not text:
        return text
        
    # Check if text contains character-by-character hyphenation corruption
    if not re.search(r'[a-zA-Z0-9]<.*?>[a-zA-Z0-9]', text) and re.search(r'[a-zA-Z0-9]-+[a-zA-Z0-9]', text):
        cleaned = text.replace('–', '')
        
        # Remove hyphens inserted between characters repeatedly
        for _ in range(8):
            cleaned = re.sub(r'([a-zA-Z0-9<>/="'"_:;,.#?])-(?=[a-zA-Z0-9<>/="'"_:;,.#?])', r'\1', cleaned)
            
        # Clean tag brackets
        cleaned = re.sub(r'<-+', '<', cleaned)
        cleaned = re.sub(r'-+>', '>', cleaned)
        cleaned = re.sub(r'<-\s*', '<', cleaned)
        cleaned = re.sub(r'\s*->', '>', cleaned)
        return cleaned
    return text

page = 1
fixed_count = 0

while True:
    res = None
    for _ in range(3):
        try:
            res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10&page={page}", auth=auth, timeout=30)
            if res.status_code == 200:
                break
        except Exception as e:
            print(f"Retrying page {page} fetch... ({e})")
            
    if not res or res.status_code != 200:
        break
        
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        content = p['content']['rendered']
        
        # Check if content has character-by-character hyphenation (e.g. -<-p->- or H-a-r-y-a-n-a)
        if '----' in content or '-<-' in content or '---' in content:
            restored = restore_hyphenated_content(content)
            restored_title = restore_hyphenated_content(title)
            
            if restored != content or restored_title != title:
                for _ in range(3):
                    try:
                        up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"title": restored_title, "content": restored}, timeout=30)
                        if up_res.status_code == 200:
                            print(f"RESTORED & FIXED [{p_id}]: {restored_title[:60]}", flush=True)
                            fixed_count += 1
                            break
                    except Exception as e:
                        print(f"Retrying post [{p_id}] update... ({e})")
                    
    page += 1

print(f"\n=========================================================================")
print(f"  UNHYPHENATION COMPLETE: RESTORED {fixed_count} POSTS TO CLEAN READABLE FORM")
print(f"=========================================================================")
