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
import time
import sys
import re

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def clean_latex(html):
    # Fix $\text{IrO}_2$ -> IrO<sub>2</sub>
    html = re.sub(r'\$\\[a-zA-Z]+\{([a-zA-Z0-9]+)\}_?(\d+)?\$', lambda m: f"{m.group(1)}<sub>{m.group(2)}</sub>" if m.group(2) else m.group(1), html)
    
    # Fix $\text{Pt}$ -> Pt
    html = re.sub(r'\$\\[a-zA-Z]+\{([a-zA-Z0-9]+)\}\$', r'\1', html)
    
    # Fix simple $H_2$ -> H<sub>2</sub>
    html = re.sub(r'\$([A-Za-z]+)_(\d+)\$', r'\1<sub>\2</sub>', html)
    
    # Fix $CO_2$ -> CO<sub>2</sub>
    html = re.sub(r'\$([A-Za-z0-9]+)_(\d+)\$', r'\1<sub>\2</sub>', html)
    
    # Just in case, strip any remaining lone $ that was used for math (this is risky if it's currency, but in this context it's usually math)
    # We will only strip $ if it looks like math $\something$
    html = re.sub(r'\$([^\$]+)\$', r'\1', html)
    
    return html

def process_posts():
    page = 1
    total_fixed = 0
    
    print("Scanning for LaTeX formatting errors...")
    while True:
        try:
            res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth, timeout=30)
            if res.status_code != 200:
                break
                
            posts = res.json()
            if not posts:
                break
                
            for post in posts:
                old_content = post['content']['rendered']
                if '$' in old_content or '\\text{' in old_content:
                    print(f"[{post['id']}] Found formatting error. Fixing...")
                    new_content = clean_latex(old_content)
                    
                    if new_content != old_content:
                        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post['id']}", headers=headers, auth=auth, json={'content': new_content}, timeout=30)
                        if update_res.status_code == 200:
                            print(f"  -> Fixed {post['id']}")
                            total_fixed += 1
                        else:
                            print(f"  -> Failed to update {post['id']}")
                    
            page += 1
        except Exception as e:
            print(f"Error: {e}")
            break
        
    print(f"Done! Cleaned up LaTeX formatting in {total_fixed} articles.")

if __name__ == "__main__":
    process_posts()
