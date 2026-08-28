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

print("=== STARTING MASTER INDUSTRY PROOFREADING & FORMATTING SWEEP ===")

page = 1
total_cleaned = 0

def clean_industry_typography(text):
    if not text:
        return text
        
    # 1. Unescape HTML entities (fixes &#8220;, &#8221;, &#038;, &amp;#8220;, etc.)
    # Run unescape twice to handle double-escaped entities like &amp;#8220;
    cleaned = html.unescape(html.unescape(text))
    
    # 2. Fix specific escaped quotation marks and ampersands
    cleaned = cleaned.replace('&#8220;', '“').replace('&#8221;', '”').replace('&#038;', '&')
    cleaned = cleaned.replace('&amp;', '&').replace('&quot;', '"')
    
    # 3. Fix Raw LaTeX & Unit Artifacts
    replacements = [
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
        (r'mg Ir/cm\^2', 'mg Ir/cm²'),
        (r'1.52.5', '1.5–2.5'),
        (r'2.03.0', '2.0–3.0')
    ]
    
    for pattern, repl in replacements:
        cleaned = re.sub(pattern, repl, cleaned)
        
    # 4. Clean Nernst / Fraction Equation Blocks into Executive Math Cards
    nernst_card = """
    <div style="background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); border-left: 5px solid #0284c7; border-radius: 8px; padding: 22px; text-align: center; margin: 25px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="font-family: 'Cambria', 'Georgia', serif; font-size: 1.3em; font-weight: bold; color: #0f172a; display: inline-block;">
            ΔV<sub>Nernst</sub> = <span style="display:inline-block; vertical-align:middle; text-align:center; padding:0 4px;"><span style="display:block; border-bottom:1.5px solid #0f172a; padding-bottom:2px;">R · T</span><span style="display:block; padding-top:2px;">n · F</span></span> · ln<span style="font-size:1.2em;">(</span> <span style="display:inline-block; vertical-align:middle; text-align:center; padding:0 4px;"><span style="display:block; border-bottom:1.5px solid #0f172a; padding-bottom:2px;">P<sub>H<sub>2</sub></sub> · P<sub>O<sub>2</sub></sub><sup>1/2</sup></span><span style="display:block; padding-top:2px;">a<sub>H<sub>2</sub>O</sub></span></span> <span style="font-size:1.2em;">)</span>
        </div>
        <div style="font-size: 0.85em; color: #64748b; margin-top: 10px; font-weight: 500;">(Nernst Equation for High-Pressure Hydrogen Cell Potential)</div>
    </div>
    """
    cleaned = re.sub(r'<div[^>]*>\s*ΔV_{?Nernst}?[^<]*</div>', nernst_card, cleaned, flags=re.DOTALL)
    cleaned = re.sub(r'<p>\s*ΔV_{?Nernst}?[^<]*</p>', nernst_card, cleaned, flags=re.DOTALL)
    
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
        content = p['content']['raw'] if 'raw' in p['content'] else p['content']['rendered']
        
        cleaned_content = clean_industry_typography(content)
        cleaned_title = html.unescape(html.unescape(title))
        
        if cleaned_content != content or cleaned_title != title:
            payload = {
                "title": cleaned_title,
                "content": cleaned_content
            }
            up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
            if up_res.status_code == 200:
                print(f"PROOFREAD & UPDATED [{post_id}]: {cleaned_title}")
                total_cleaned += 1
            else:
                print(f"Failed to update post [{post_id}]: {up_res.status_code}")
                
    page += 1

print(f"\n=== PROOFREADING COMPLETE: Successfully cleaned and proofread {total_cleaned} articles! ===")
