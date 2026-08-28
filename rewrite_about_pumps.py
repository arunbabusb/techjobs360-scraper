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

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# Page IDs
PAGE_ABOUT = 225

content_about = """
<!-- wp:paragraph -->
<p><strong>Avoltium</strong> is an engineering-driven platform dedicated to the Green Hydrogen sector. Built by engineers, for engineers, our goal is to cut through the marketing hype and provide the industry with hard data, technical news, and practical tools.</p>
<!-- /wp:paragraph -->
<!-- wp:heading -->
<h2>What We Do</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The transition to a hydrogen economy requires more than just high-level policy—it requires exact calculations, realistic Balance of Plant (BOP) understanding, and up-to-date knowledge on critical hardware. We provide:</p>
<!-- /wp:paragraph -->
<!-- wp:list -->
<ul>
<li><strong>Pumps & Valves:</strong> Detailed engineering analysis on the specialized pumps, valves, and fluid dynamics required for safe hydrogen handling.</li>
<li><strong>Water Treatment:</strong> Deep dives into Reverse Osmosis, Ultra-Pure Water (UPW) systems, and the stoichiometry behind electrolyzer water requirements.</li>
<li><strong>Electrolyzer Technology:</strong> Straight-talking breakdowns of PEM, Alkaline, SOEC, and Membrane-Free architectures.</li>
<li><strong>Engineering Tools:</strong> Free, rigorous calculators to help professionals quickly estimate power capacities and BOP sizing.</li>
</ul>
<!-- /wp:list -->
<!-- wp:heading -->
<h2>Connect With Us</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Whether you're a project developer, a student, or a hardware manufacturer, we are always open to collaborating, sharing insights, or discussing the technical realities of green hydrogen.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Drop us a line at: <strong>hello@avoltium.in</strong></p>
<!-- /wp:paragraph -->
"""

def update_page(page_id, new_content):
    payload = {"content": new_content}
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{page_id}", headers=headers, auth=auth, json=payload)
    if res.status_code == 200:
        print(f"Successfully updated page ID {page_id}")
    else:
        print(f"Failed to update page ID {page_id}: {res.text}")

if __name__ == "__main__":
    print("Updating ABOUT US with Pumps, Valves, etc...")
    update_page(PAGE_ABOUT, content_about)
