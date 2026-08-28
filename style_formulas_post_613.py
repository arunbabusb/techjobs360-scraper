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

print("Upgrading Post 613 Formula Typography & Card Styling...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    
    # 1. Clean up broken UTF-8 characters like ''
    clean = content.replace('', '–')
    
    # 2. Convert raw text variables to subscript/superscript HTML typography
    replacements = {
        'V_cell': 'V<sub>cell</sub>',
        'V_rev': 'V<sub>rev</sub>',
        'V_tn': 'V<sub>tn</sub>',
        'Delta H^circ': 'ΔH°',
        'Delta G^circ': 'ΔG°',
        'eta_act,a': 'η<sub>act,a</sub>',
        'eta_act,c': 'η<sub>act,c</sub>',
        'eta_ohm': 'η<sub>ohm</sub>',
        'eta_trans': 'η<sub>trans</sub>',
        'eta_conc': 'η<sub>conc</sub>',
        'IrO_2': 'IrO<sub>2</sub>',
        'Ca^2+': 'Ca<sup>2+</sup>',
        'Mg^2+': 'Mg<sup>2+</sup>',
        'Fe^2+/3+': 'Fe<sup>2+/3+</sup>',
        'Cu^2+': 'Cu<sup>2+</sup>',
        'H^+': 'H<sup>+</sup>',
        '-SO_3^-': '-SO<sub>3</sub><sup>-</sup>',
        'A/cm^2': 'A/cm²',
        'mg Ir/cm^2': 'mg Ir/cm²'
    }
    
    for old, new in replacements.items():
        clean = clean.replace(f'<b>{old}</b>', f'<strong>{new}</strong>')
        clean = clean.replace(old, new)
        
    # 3. Replace the plain equation text block with a high-end styled formula card
    eq_card = """
    <div style="background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); border-left: 5px solid #0284c7; border-radius: 8px; padding: 20px; text-align: center; margin: 25px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
        <div style="font-family: 'Cambria', 'Georgia', serif; font-size: 1.35em; font-weight: bold; color: #0f172a; letter-spacing: 0.5px;">
            V<sub>cell</sub> = V<sub>rev</sub> + η<sub>act,a</sub> + η<sub>act,c</sub> + η<sub>ohm</sub> + η<sub>trans</sub>
        </div>
        <div style="font-size: 0.85em; color: #64748b; margin-top: 8px; font-weight: 500;">(PEM Electrolyzer Total Operating Cell Voltage Equation)</div>
    </div>
    """
    
    # Replace plain formula block with eq_card
    clean = re.sub(r'<p>\s*(?:V<sub>cell</sub>|V_cell)\s*=.*?</p>', eq_card, clean, flags=re.DOTALL)
    
    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/613", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Post 613 formulas upgraded to publication-grade styled cards!")
    else:
        print(f"Failed to update post: {up_res.status_code}")
