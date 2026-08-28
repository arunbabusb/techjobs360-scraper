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

print("=================================================================")
print("  AVOLTIUM.IN MASTER COMPETITOR-GRADE ELEVATION & AUDIT SWEEP  ")
print("=================================================================")

page = 1
total_updated = 0

def clean_and_humanize_content(text):
    if not text:
        return text
        
    # 1. Unescape HTML entities (fixes &#8220;, &#8221;, &#038;, &amp;#8220;, etc.)
    cleaned = html.unescape(html.unescape(text))
    
    # 2. Fix specific escaped quotation marks, ampersands, and broken UTF-8
    cleaned = cleaned.replace('&#8220;', '“').replace('&#8221;', '”').replace('&#038;', '&')
    cleaned = cleaned.replace('&amp;', '&').replace('&quot;', '"').replace('', '–')
    
    # 3. Ban AI Cliches from body text
    cliche_replacements = {
        r'\bdelve into\b': 'analyze',
        r'\bdelving into\b': 'analyzing',
        r'\bdelves into\b': 'analyzes',
        r'\btapestry of\b': 'complex system of',
        r'\btestament to\b': 'proof of',
        r'\bbeacon of\b': 'model for',
        r'\bpivotal role\b': 'critical role',
        r'\bparadigm shift\b': 'fundamental shift',
        r'\bever-evolving\b': 'rapidly advancing',
        r'\bcrucial milestone\b': 'key milestone',
        r'\bgame-changer\b': 'major technical breakthrough',
    }
    for pattern, repl in cliche_replacements.items():
        cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
        
    # 4. Apply Industry Chemical & Mathematical Typography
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
        post_id = p['id']
        title = p['title']['rendered']
        content = p['content']['rendered']
        media_id = p.get('featured_media', 0)
        
        # 1. Clean content & humanize
        cleaned_content = clean_and_humanize_content(content)
        cleaned_title = html.unescape(html.unescape(title))
        
        # 2. Embed figure image if media attached and not already in content
        if media_id and media_id > 0:
            m_res = requests.get(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", auth=auth)
            if m_res.status_code == 200:
                media_data = m_res.json()
                img_url = media_data.get('source_url')
                caption = media_data.get('caption', {}).get('rendered', '')
                if img_url and img_url not in cleaned_content:
                    fig_html = f"""
                    <figure class="avoltium-article-image" style="margin: 0 0 25px 0; text-align: center;">
                        <img src="{img_url}" alt="{cleaned_title}" style="max-width: 100%; max-height: 460px; width: 100%; object-fit: cover; object-position: top center; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.06);" />
                        <figcaption style="font-size: 0.85em; color: #64748b; margin-top: 8px; font-style: italic;">{caption}</figcaption>
                    </figure>
                    """
                    cleaned_content = fig_html + cleaned_content
                    
        if cleaned_content != content or cleaned_title != title:
            payload = {
                "title": cleaned_title,
                "content": cleaned_content
            }
            up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
            if up_res.status_code == 200:
                print(f"ELEVATED & PROOFREAD [{post_id}]: {cleaned_title}")
                total_updated += 1
            else:
                print(f"Failed to update post [{post_id}]: {up_res.status_code}")
                
    page += 1

print(f"\n=== MASTER SITE ELEVATION COMPLETE: Successfully updated {total_updated} posts ===")
