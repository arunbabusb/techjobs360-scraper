# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "beautifulsoup4"
# ]
# ///
import os
import requests
import re
import html
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("=====================================================================")
print("  GLOBAL FULL-DATABASE SANITIZATION & REFRESH ACROSS ALL ARTICLES   ")
print("=====================================================================")

page = 1
total_sanitized = 0

def sanitize_article_content(text):
    if not text:
        return text
        
    # 1. Strip any hyphenated corruption tags (e.g. -<-f-i-g-u-r-e-...-, -<-d-i-v-..., etc.)
    cleaned = re.sub(r'-\s*<-\s*[a-zA-Z0-9_-]+.*?>-', '', text, flags=re.DOTALL)
    cleaned = re.sub(r'-\s*<-\s*/\s*[a-zA-Z0-9_-]+.*?>-', '', cleaned, flags=re.DOTALL)
    
    # 2. Remove duplicate body <figure> tags to prevent stacked images
    cleaned = re.sub(r'<p>\s*<figure[^>]*>.*?</figure>\s*</p>', '', cleaned, flags=re.DOTALL)
    cleaned = re.sub(r'<figure[^>]*>.*?</figure>', '', cleaned, flags=re.DOTALL)
    
    # 3. Double-unescape HTML entities
    cleaned = html.unescape(html.unescape(cleaned))
    cleaned = cleaned.replace('&#8220;', '“').replace('&#8221;', '”').replace('&#038;', '&')
    cleaned = cleaned.replace('&amp;', '&').replace('&quot;', '"').replace('', '–')
    
    # 4. Clean up any trailing dashes or malformed angle brackets
    cleaned = re.sub(r'<\s+', '<', cleaned)
    cleaned = re.sub(r'\s+>', '>', cleaned)
    
    # 5. Clean LaTeX & Unit Symbols
    latex_fixes = [
        (r'5\s*mOmegacdotcm\^2', '5 mΩ·cm²'),
        (r'mOmegacdotcm\^2', 'mΩ·cm²'),
        (r'MOmegacdotcm', 'MΩ·cm'),
        (r'MOmega', 'MΩ'),
        (r'mOmega', 'mΩ'),
        (r'25\^circC', '25 °C'),
        (r'\^circC', ' °C'),
        (r'\^circ', '°'),
        (r'cdot\s*OH', '·OH'),
        (r'cdot\s*OOH', '·OOH'),
        (r'cdot', '·'),
        (r'P_H_2', 'P<sub>H<sub>2</sub></sub>'),
        (r'P_O_2', 'P<sub>O<sub>2</sub></sub>'),
        (r'a_H2O', 'a<sub>H<sub>2</sub>O</sub>'),
        (r'P_H2', 'P<sub>H<sub>2</sub></sub>'),
        (r'P_O2', 'P<sub>O<sub>2</sub></sub>'),
        (r'a_H_2O', 'a<sub>H<sub>2</sub>O</sub>'),
        (r'H_2O_2', 'H<sub>2</sub>O<sub>2</sub>'),
        (r'H_2O', 'H<sub>2</sub>O'),
        (r'H_2', 'H<sub>2</sub>'),
        (r'O_2', 'O<sub>2</sub>'),
        (r'TiO_2', 'TiO<sub>2</sub>'),
        (r'IrO_2', 'IrO<sub>2</sub>'),
        (r'-SO_3\^-', '-SO<sub>3</sub><sup>-</sup>'),
        (r'Ca\^2\+', 'Ca<sup>2+</sup>'),
        (r'Mg\^2\+', 'Mg<sup>2+</sup>'),
        (r'Fe\^2\+/3\+', 'Fe<sup>2+/3+</sup>'),
        (r'Fe\^2\+', 'Fe<sup>2+</sup>'),
        (r'Cu\^2\+', 'Cu<sup>2+</sup>'),
        (r'H\^\+', 'H<sup>+</sup>'),
        (r'V_cell', 'V<sub>cell</sub>'),
        (r'V_rev', 'V<sub>rev</sub>'),
        (r'V_tn', 'V<sub>tn</sub>'),
        (r'V_Nernst', 'V<sub>Nernst</sub>'),
        (r'eta_act,a', 'η<sub>act,a</sub>'),
        (r'eta_act,c', 'η<sub>act,c</sub>'),
        (r'eta_ohm', 'η<sub>ohm</sub>'),
        (r'eta_trans', 'η<sub>trans</sub>'),
        (r'eta_conc', 'η<sub>conc</sub>'),
        (r'A/cm\^2', 'A/cm²'),
        (r'mg Ir/cm\^2', 'mg Ir/cm²')
    ]
    for pattern, repl in latex_fixes:
        cleaned = re.sub(pattern, repl, cleaned)
        
    return cleaned

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=50&page={page}", auth=auth)
    if res.status_code != 200:
        break
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        content = p['content']['rendered']
        
        sanitized = sanitize_article_content(content)
        sanitized_title = html.unescape(html.unescape(title))
        
        if sanitized != content or sanitized_title != title:
            payload = {
                "title": sanitized_title,
                "content": sanitized
            }
            for attempt in range(3):
                try:
                    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json=payload, timeout=20)
                    if up_res.status_code == 200:
                        print(f"SANITIZED & REFRESHED [{p_id}]: {sanitized_title}")
                        total_sanitized += 1
                        break
                    else:
                        print(f"Failed to update post [{p_id}]: {up_res.status_code}")
                except Exception as e:
                    print(f"Attempt {attempt+1} failed for [{p_id}]: {e}")
                
    page += 1

print(f"\n=====================================================================")
print(f"  GLOBAL SANITIZATION COMPLETE: {total_sanitized} POSTS PURIFIED & REFRESHED")
print(f"=====================================================================")
