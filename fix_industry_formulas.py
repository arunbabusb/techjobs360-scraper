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

print("Applying Industry-Standard Clean Typography & Math formatting to post 613...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    
    # Complete dictionary of industry-standard chemical & math replacements
    replacements = [
        (r'5\s*mOmegacdotcm\^2', '5 mΩ·cm²'),
        (r'mOmegacdotcm\^2', 'mΩ·cm²'),
        (r'mOmegacdotcm²', 'mΩ·cm²'),
        (r'mOmega', 'mΩ'),
        (r'cdot\s*OH', '·OH'),
        (r'cdot\s*OOH', '·OOH'),
        (r'cdot', '·'),
        (r'H_2O_2', 'H<sub>2</sub>O<sub>2</sub>'),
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
        (r'eta_act,a', 'η<sub>act,a</sub>'),
        (r'eta_act,c', 'η<sub>act,c</sub>'),
        (r'eta_ohm', 'η<sub>ohm</sub>'),
        (r'eta_trans', 'η<sub>trans</sub>'),
        (r'eta_conc', 'η<sub>conc</sub>'),
        (r'A/cm\^2', 'A/cm²'),
        (r'mg Ir/cm\^2', 'mg Ir/cm²'),
        (r'1.52.5 MPa', '1.5–2.5 MPa'),
        (r'2.03.0  mg', '2.0–3.0 mg'),
    ]
    
    clean = content
    for pattern, repl in replacements:
        clean = re.sub(pattern, repl, clean)
        
    # Clean up bold tags wrapping variables so text flows naturally
    clean = clean.replace('<b>V<sub>cell</sub></b>', 'V<sub>cell</sub>')
    clean = clean.replace('<b>TiO<sub>2</sub></b>', 'TiO<sub>2</sub>')
    clean = clean.replace('<b>TiN</b>', 'TiN')
    clean = clean.replace('<b>Ca<sup>2+</sup>, Mg<sup>2+</sup>, Fe<sup>2+/3+</sup>, Cu<sup>2+</sup></b>', 'Ca<sup>2+</sup>, Mg<sup>2+</sup>, Fe<sup>2+/3+</sup>, Cu<sup>2+</sup>')
    clean = clean.replace('<b>H<sup>+</sup></b>', 'H<sup>+</sup>')
    clean = clean.replace('<b>-SO<sub>3</sub><sup>-</sup></b>', '-SO<sub>3</sub><sup>-</sup>')
    clean = clean.replace('<b>eta_ohm</b>', 'η<sub>ohm</sub>')
    clean = clean.replace('<b>eta_act,a</b>', 'η<sub>act,a</sub>')
    clean = clean.replace('<b>eta_act,c</b>', 'η<sub>act,c</sub>')
    clean = clean.replace('<b>H<sub>2</sub>O<sub>2</sub></b>', 'H<sub>2</sub>O<sub>2</sub>')
    clean = clean.replace('<b>·OH</b>', '·OH')
    clean = clean.replace('<b>·OOH</b>', '·OOH')
    clean = clean.replace('<b>5 mΩ·cm²</b>', '5 mΩ·cm²')
    clean = clean.replace('<b>1.5–2.5 MPa</b>', '1.5–2.5 MPa')
    
    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/613", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Industry-standard math & chemical typography successfully applied to post 613!")
    else:
        print(f"Failed to update post: {up_res.status_code}")
