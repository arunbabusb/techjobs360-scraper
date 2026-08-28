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
<p><strong>Avoltium</strong> is India's premier engineering and consulting firm dedicated exclusively to the Green Hydrogen economy. We specialize in providing end-to-end technical insights, rigorous mathematical modeling, and comprehensive Balance of Plant (BOP) engineering solutions for the next generation of energy infrastructure.</p>
<!-- /wp:paragraph -->
<!-- wp:heading -->
<h2>Our Mission</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>As the global energy paradigm shifts toward decarbonization, the complexity of deploying utility-scale electrolyzers requires unparalleled technical precision. Our mission is to accelerate India's transition to a net-zero future by providing the industry's most robust engineering calculators, industry intelligence, and Front-End Engineering Design (FEED) insights.</p>
<!-- /wp:paragraph -->
<!-- wp:heading -->
<h2>Engineering Excellence</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>From Membrane-Free flow dynamics to precision water stoichiometry, Avoltium represents the absolute cutting edge of Hydrogen systems architecture. We do not just observe the market; we engineer the building blocks that make it possible.</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>For engineering inquiries, consulting, and system design, contact our engineering desk at <strong>hello@avoltium.in</strong>.</p>
<!-- /wp:paragraph -->
"""

content_contact = """
<!-- wp:paragraph -->
<p>At Avoltium, we collaborate with energy producers, infrastructure developers, and technology manufacturers to engineer the future of Green Hydrogen.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>Engineering & Consulting Inquiries</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>For Front-End Engineering Design (FEED) studies, Balance of Plant (BOP) sizing, or general technical consulting, please reach out to our Chief Engineering team directly:</p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p><strong>Email:</strong> <a href="mailto:hello@avoltium.in">hello@avoltium.in</a></p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>We aim to respond to all technical and commercial inquiries within 24 business hours.</p>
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
<p>Avoltium ("we," "our," or "us") operates the Avoltium.in platform. We are committed to protecting the privacy and security of our users' engineering data and personal information. This Privacy Policy details how we collect, use, and safeguard the information you provide when using our engineering calculators and digital resources.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>1. Information We Collect</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>When you utilize our Engineering Calculators, we may temporarily process the mathematical inputs (e.g., target production, hours) to generate your results. This mathematical data is processed client-side and is not permanently stored on our servers unless explicitly submitted through a consultation request. We collect standard analytical data (IP addresses, browser type) to optimize our platform's performance.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>2. How We Use Your Information</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Any personal information collected (such as email addresses submitted for inquiries) is used strictly for engineering consultations, service delivery, and responding to your direct requests. We do not sell, rent, or lease our client data to third parties.</p>
<!-- /wp:heading -->
<!-- wp:heading {"level":3} -->
<h3>3. Data Security</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>We implement robust, industry-standard security measures to protect against unauthorized access to our platforms and consulting databases.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>4. Contact Us</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>If you have any questions regarding this Privacy Policy or your data, please contact our administrative team at <strong>hello@avoltium.in</strong>.</p>
<!-- /wp:paragraph -->
"""

content_terms = """
<!-- wp:heading -->
<h2>Terms & Conditions</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p><strong>Last Updated: July 2026</strong></p>
<!-- /wp:paragraph -->
<!-- wp:paragraph -->
<p>Welcome to Avoltium.in. By accessing our platform, utilizing our engineering calculators, or engaging with our technical articles, you agree to comply with and be bound by the following terms and conditions.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>1. Use of Engineering Tools</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The engineering calculators provided on Avoltium.in (including but not limited to the Electrolyzer Sizing Engine) are intended for educational, preliminary sizing, and baseline modeling purposes only. While built on rigorous mathematical frameworks, these tools do not replace formal, certified Front-End Engineering Design (FEED) studies. Real-world deployment requires site-specific engineering to account for rectifier harmonic losses, thermal parasitic loads, and varying water mineralogy.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>2. Intellectual Property</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>All content, mathematical models, UI designs, and technical articles published on Avoltium.in are the exclusive intellectual property of Avoltium. Unauthorized reproduction or commercial deployment of our proprietary calculators without express written consent is strictly prohibited.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>3. Contact Information</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>For questions regarding these terms or commercial licensing of our calculation engines, please contact us at <strong>hello@avoltium.in</strong>.</p>
<!-- /wp:paragraph -->
"""

content_disclaimer = """
<!-- wp:heading -->
<h2>Engineering & Financial Disclaimer</h2>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>The information, mathematical models, and engineering calculations provided on Avoltium.in are provided "as is" for informational and educational purposes only.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>Engineering Accuracy</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>While every effort is made to ensure the rigorous accuracy of the Avoltium Electrolyzer Calculators and Balance of Plant (BOP) models, Avoltium makes no warranties, express or implied, regarding the absolute completeness, reliability, or exact real-world performance of these baseline estimates. The generated Megawatt (MW) capacities, Capital Expenditure (CAPEX) projections, and Water consumption metrics are theoretical estimates based on standard thermodynamic equations (e.g., LHV, specific energy constraints, stoichiometric water ratios). Avoltium shall not be held liable for any financial losses, hardware failures, or project delays resulting from the unverified use of these calculators.</p>
<!-- /wp:paragraph -->
<!-- wp:heading {"level":3} -->
<h3>Professional Consultation</h3>
<!-- /wp:heading -->
<!-- wp:paragraph -->
<p>Final project development and hardware procurement must always be preceded by a certified Front-End Engineering Design (FEED) study conducted by licensed engineers. To contract Avoltium for certified engineering consulting, contact us at <strong>hello@avoltium.in</strong>.</p>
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
    print("All legal and corporate pages updated successfully with hello@avoltium.in!")
