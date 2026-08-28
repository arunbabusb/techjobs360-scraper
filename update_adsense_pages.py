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

# 1. Update Privacy Policy
res_pages = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?search=Privacy Policy", auth=auth)
if res_pages.status_code == 200 and res_pages.json():
    pp_id = res_pages.json()[0]['id']
    pp_content = res_pages.json()[0]['content']['rendered']
    
    if "AdSense" not in pp_content:
        adsense_clause = """
        <h2>Advertising and Third-Party Cookies</h2>
        <p>This website uses third-party advertising companies, including Google AdSense, to serve ads when you visit our website. These companies may use cookies to serve ads based on your prior visits to this website or other websites.</p>
        <ul>
            <li>Google's use of advertising cookies enables it and its partners to serve ads to our users based on their visit to our sites and/or other sites on the Internet.</li>
            <li>Users may opt out of personalized advertising by visiting <a href="https://myadcenter.google.com/">Ads Settings</a>. Alternatively, you can opt out of a third-party vendor's use of cookies for personalized advertising by visiting <a href="https://www.aboutads.info/">www.aboutads.info</a>.</li>
        </ul>
        <p>We do not have access to or control over cookies that are used by third-party advertisers. You should consult the respective privacy policies of these third-party ad servers for more detailed information on their practices.</p>
        """
        
        payload = {"content": pp_content + adsense_clause}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{pp_id}", headers=headers, auth=auth, json=payload)
        print(f"Privacy Policy Updated: {update_res.status_code}")

# 2. Update About Us
res_about = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?search=About Us", auth=auth)
if res_about.status_code == 200 and res_about.json():
    about_id = res_about.json()[0]['id']
    about_content = res_about.json()[0]['content']['rendered']
    
    if "Editorial" not in about_content:
        eeat_clause = """
        <h2>Our Engineering & Editorial Expertise</h2>
        <p>At Avoltium, accuracy and engineering rigor are our highest priorities. Our content, calculators, and tools are developed and reviewed by professionals with deep experience in balance of plant (BOP) architecture, green hydrogen electrolyzer technology, and industrial water treatment systems.</p>
        <p>We adhere to strict editorial guidelines to ensure that all data, chemical conversions, and industry news are sourced from verified scientific literature and real-world engineering standards. Our mission is to provide an authoritative, trustworthy resource for the global energy transition.</p>
        """
        
        payload = {"content": about_content + eeat_clause}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{about_id}", headers=headers, auth=auth, json=payload)
        print(f"About Us Updated: {update_res.status_code}")
