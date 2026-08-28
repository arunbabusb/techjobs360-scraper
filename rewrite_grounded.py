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
PAGE_CONTACT = 227
PAGE_ABOUT = 225
PAGE_TERMS = 223
PAGE_DISCLAIMER = 221
PAGE_PRIVACY = 3

content_about = """
<!-- wp:paragraph -->
<p><strong>Avoltium</strong> is an engineering-driven platform dedicated to the Green Hydrogen sector. Built by engineers, for engineers, our goal is to cut through the marketing hype and provide the industry with hard data, technical news, and practical tools.</p>
<!-- /wp:paragraph -->
<!-- wp:heading -->
<h2>What We Do</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The transition to a hydrogen economy requires more than just high-level policy—it requires exact calculations, realistic Balance of Plant (BOP) understanding, and up-to-date knowledge on electrolyzer technologies. We provide:</p>
<!-- /wp:paragraph -->
<!-- wp:list -->
<ul>
<li><strong>Technical Articles & Industry News:</strong> Deep dives into the latest developments in water treatment, pumps, valves, and green hydrogen projects worldwide.</li>
<li><strong>Engineering Tools:</strong> Free, rigorous calculators to help professionals and students quickly estimate power capacities, water requirements, and basic system sizing.</li>
</ul>
<!-- /wp:list -->
<!-- wp:heading -->
<h2>Connect With Us</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Whether you're a project developer, a student, or a technology manufacturer, we are always open to collaborating, sharing insights, or discussing the technical realities of green hydrogen.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Drop us a line at: <strong>hello@avoltium.in</strong></p>
<!-- /wp:paragraph -->
"""

content_contact = """
<!-- wp:paragraph -->
<p>We are always looking to connect with professionals, researchers, and companies in the Green Hydrogen space.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>Get in Touch</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>If you have questions about our articles, want to report a bug in our calculators, or are interested in collaborating on technical content, please reach out to us:</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p><strong>Email:</strong> <a href="mailto:hello@avoltium.in">hello@avoltium.in</a></p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>We try our best to respond to all emails within a day or two.</p>
<!-- /wp:paragraph -->
"""

content_privacy = """
<!-- wp:heading -->
<h2>Privacy Policy</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p><strong>Last Updated: July 2026</strong></p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Avoltium respects your privacy. This page explains how we handle any information you provide when using our website and calculators.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>1. Website Usage and Calculators</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Our engineering calculators run entirely in your browser. When you type numbers into them, that data is processed on your own device and is <strong>not</strong> sent to our servers or saved by us.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>2. Analytics and Cookies</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Like most websites, we use standard analytics tools to see which articles are popular and how many people visit the site. This involves standard cookies and anonymous usage data. We do not sell your personal data.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>3. Contacting Us</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>If you email us, we will only use your email address to reply to your message.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>For any questions, reach out to <strong>hello@avoltium.in</strong>.</p>
<!-- /wp:paragraph -->
"""

content_terms = """
<!-- wp:heading -->
<h2>Terms of Use</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p><strong>Last Updated: July 2026</strong></p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>By reading our articles or using our tools at Avoltium.in, you agree to these simple terms.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>1. Our Calculators Are Educational</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The calculators on this site are built to give you a quick, rough idea of system sizing based on standard formulas. They are strictly for educational and preliminary planning purposes. Do not use them as a replacement for a real, certified engineering study for an actual commercial project.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>2. Content Usage</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>You are welcome to share our articles and tools, but please link back to us as the source. Do not copy our calculators or articles and present them as your own work.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>3. Contact</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>If you have any issues with the site, email us at <strong>hello@avoltium.in</strong>.</p>
<!-- /wp:paragraph -->
"""

content_disclaimer = """
<!-- wp:heading -->
<h2>Disclaimer</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The content, articles, and calculators on Avoltium.in are provided for informational and educational purposes only.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>Not Professional Engineering Advice</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>While we try to make our calculators as accurate as possible using standard industry formulas, we cannot guarantee they are perfect for every real-world scenario. Building a hydrogen plant involves complex, site-specific variables (like exact water quality, localized grid power quality, and specific hardware efficiency curves) that a simple web calculator cannot account for.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Avoltium and its authors are not liable for any financial loss, project failure, or damages that occur from relying on the information or calculations provided on this website. Always hire certified, professional engineers to design and approve real-world industrial projects.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Questions? Contact us at <strong>hello@avoltium.in</strong>.</p>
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
    print("Updating ABOUT US...")
    update_page(PAGE_ABOUT, content_about)
    print("Updating CONTACT US...")
    update_page(PAGE_CONTACT, content_contact)
    print("Updating PRIVACY POLICY...")
    update_page(PAGE_PRIVACY, content_privacy)
    print("Updating TERMS AND CONDITIONS...")
    update_page(PAGE_TERMS, content_terms)
    print("Updating DISCLAIMER...")
    update_page(PAGE_DISCLAIMER, content_disclaimer)
    print("All legal and corporate pages updated with grounded copy!")
