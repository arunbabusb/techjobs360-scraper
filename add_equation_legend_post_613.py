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

print("Upgrading Post 613 with Peer-Reviewed Equation Card & Variable Legend Table...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/613", auth=auth)
if res.status_code == 200:
    content = res.json()['content']['rendered']
    
    # Industry Peer-Reviewed Standard Equation & Legend Card
    legend_equation_card = """
    <div class="equation-card-container" style="background: #ffffff; border: 1px solid #e2e8f0; border-left: 5px solid #0284c7; border-radius: 8px; padding: 24px; margin: 30px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
        
        <!-- Equation Header & Numbering -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #f1f5f9; padding-bottom: 12px; margin-bottom: 16px;">
            <span style="font-weight: 700; color: #0284c7; text-transform: uppercase; font-size: 0.85em; letter-spacing: 0.5px;">Thermodynamic Equation</span>
            <span style="font-weight: 600; color: #64748b; font-size: 0.85em; background: #f1f5f9; padding: 2px 8px; border-radius: 4px;">(Eq. 1)</span>
        </div>

        <!-- Rendered Equation -->
        <div style="font-family: 'Cambria', 'Georgia', serif; font-size: 1.4em; font-weight: bold; color: #0f172a; text-align: center; margin: 15px 0 20px 0; overflow-x: auto;">
            ΔV<sub>Nernst</sub> = <span style="display:inline-block; vertical-align:middle; text-align:center; padding:0 4px;"><span style="display:block; border-bottom:1.5px solid #0f172a; padding-bottom:2px;">R · T</span><span style="display:block; padding-top:2px;">n · F</span></span> · ln<span style="font-size:1.2em;">(</span> <span style="display:inline-block; vertical-align:middle; text-align:center; padding:0 4px;"><span style="display:block; border-bottom:1.5px solid #0f172a; padding-bottom:2px;">P<sub>H<sub>2</sub></sub> · P<sub>O<sub>2</sub></sub><sup>1/2</sup></span><span style="display:block; padding-top:2px;">a<sub>H<sub>2</sub>O</sub></span></span> <span style="font-size:1.2em;">)</span>
        </div>

        <!-- Variable Legend & SI Unit Table -->
        <div style="margin-top: 20px; background: #f8fafc; border-radius: 6px; padding: 16px;">
            <div style="font-weight: 700; color: #334155; font-size: 0.9em; margin-bottom: 10px; border-bottom: 1px dashed #cbd5e1; padding-bottom: 6px;">
                Variable Legend & SI Units:
            </div>
            <table style="width: 100%; border-collapse: collapse; font-size: 0.88em; color: #334155;">
                <thead>
                    <tr style="text-align: left; color: #64748b; font-size: 0.85em;">
                        <th style="padding: 6px 8px; width: 20%;">Symbol</th>
                        <th style="padding: 6px 8px; width: 55%;">Parameter Description</th>
                        <th style="padding: 6px 8px; width: 25%;">SI Unit</th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">ΔV<sub>Nernst</sub></td>
                        <td style="padding: 6px 8px;">Nernstian Overpotential Shift</td>
                        <td style="padding: 6px 8px; font-family: monospace;">Volts [V]</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">R</td>
                        <td style="padding: 6px 8px;">Universal Gas Constant (8.314)</td>
                        <td style="padding: 6px 8px; font-family: monospace;">J / (mol · K)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">T</td>
                        <td style="padding: 6px 8px;">Operating Temperature</td>
                        <td style="padding: 6px 8px; font-family: monospace;">Kelvin [K]</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">n</td>
                        <td style="padding: 6px 8px;">Electrons Transferred per mol H<sub>2</sub> (n = 2)</td>
                        <td style="padding: 6px 8px; font-family: monospace;">Dimensionless</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">F</td>
                        <td style="padding: 6px 8px;">Faraday Constant (96,485)</td>
                        <td style="padding: 6px 8px; font-family: monospace;">C / mol</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 6px 8px; font-weight: 600;">P<sub>H<sub>2</sub></sub>, P<sub>O<sub>2</sub></sub></td>
                        <td style="padding: 6px 8px;">Partial Pressures of H<sub>2</sub> and O<sub>2</sub></td>
                        <td style="padding: 6px 8px; font-family: monospace;">Bar [bar]</td>
                    </tr>
                    <tr>
                        <td style="padding: 6px 8px; font-weight: 600;">a<sub>H<sub>2</sub>O</sub></td>
                        <td style="padding: 6px 8px;">Activity of Water Feedstock</td>
                        <td style="padding: 6px 8px; font-family: monospace;">Dimensionless</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
    """
    
    # Replace existing nernst equation box/paragraph with the new Legend Card
    clean = re.sub(r'<div class="equation-card-container".*?</div>\s*</div>', legend_equation_card, content, flags=re.DOTALL)
    if "equation-card-container" not in clean:
        clean = re.sub(r'<div style="background: linear-gradient.*?ΔV<sub>Nernst</sub>.*?</div>', legend_equation_card, content, flags=re.DOTALL)
        clean = re.sub(r'<p>\s*ΔV<sub>Nernst</sub>.*?</p>', legend_equation_card, clean, flags=re.DOTALL)

    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/613", headers=headers, auth=auth, json={"content": clean})
    if up_res.status_code == 200:
        print("SUCCESS: Post 613 upgraded with Peer-Reviewed Equation Card & Variable Legend Table!")
    else:
        print(f"Failed to update post: {up_res.status_code}")
