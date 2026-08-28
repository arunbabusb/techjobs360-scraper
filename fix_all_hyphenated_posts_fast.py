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

print("=========================================================")
print("  FAST UNHYPHENATION RESTORE ACROSS ALL WORDPRESS POSTS  ")
print("=========================================================")

def clean_text(text):
    if not text:
        return text
    cleaned = text.replace('–', '')
    # If the text has hyphenated letters like H-a-r-y-a-n-a or -<-p->-
    if re.search(r'[a-zA-Z0-9]-+[a-zA-Z0-9]', cleaned) or '-<-' in cleaned:
        for _ in range(8):
            cleaned = re.sub(r'([a-zA-Z0-9<>/="'"_:;,.#?])-(?=[a-zA-Z0-9<>/="'"_:;,.#?])', r'\1', cleaned)
        cleaned = re.sub(r'<-+', '<', cleaned)
        cleaned = re.sub(r'-+>', '>', cleaned)
        cleaned = re.sub(r'<-\s*', '<', cleaned)
        cleaned = re.sub(r'\s*->', '>', cleaned)
    return cleaned

page = 1
fixed = 0

while True:
    posts = None
    for attempt in range(4):
        try:
            r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=5&page={page}", auth=auth, timeout=30)
            if r.status_code == 200:
                posts = r.json()
                break
        except Exception as e:
            print(f"Attempt {attempt+1} failed fetching page {page}: {e}", flush=True)
            
    if not posts:
        break
        
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        content = p['content']['rendered']
        
        if '----' in content or '-<-' in content or '---' in content or '–' in content:
            new_c = clean_text(content)
            new_t = clean_text(title)
            if new_c != content or new_t != title:
                for attempt in range(3):
                    try:
                        up = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"title": new_t, "content": new_c}, timeout=30)
                        if up.status_code == 200:
                            print(f"RESTORED [{p_id}]: {new_t[:50]}", flush=True)
                            fixed += 1
                            break
                    except Exception as e:
                        print(f"Attempt {attempt+1} failed updating [{p_id}]: {e}", flush=True)
                    
    page += 1

print(f"COMPLETE: Restored {fixed} posts back to clean readable text!")
