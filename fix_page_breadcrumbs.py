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

css_fix = """
<!-- wp:html -->
<style>
/* Avoltium Breadcrumb Fix */
.entry-crumbs a.entry-crumb {
    color: #1a73e8 !important;
    font-weight: 600;
}
.entry-crumbs a.entry-crumb:hover {
    text-decoration: underline;
}
/* Hide the duplicate current page title from the breadcrumb */
.entry-crumbs .td-bred-no-url-last, 
.entry-crumbs .td-bread-sep.td-bred-no-url-last {
    display: none !important;
}
</style>
<!-- /wp:html -->
"""

res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?per_page=100&context=edit", auth=auth)
if res.status_code == 200:
    for page in res.json():
        title = page['title']['rendered'].upper()
        if "CONTACT" in title or "ABOUT" in title or "TERM" in title or "DISCLAIMER" in title or "PRIVACY" in title:
            content = page['content']['raw']
            
            # Check if fix already exists
            if "Avoltium Breadcrumb Fix" not in content:
                new_content = css_fix + "\n" + content
                
                payload = {"content": new_content}
                update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{page['id']}", headers=headers, auth=auth, json=payload)
                
                if update_res.status_code == 200:
                    print(f"Successfully fixed breadcrumbs on: {title}")
                else:
                    print(f"Failed to update {title}: {update_res.text}")
            else:
                print(f"Fix already applied on: {title}")
else:
    print(f"Failed to fetch pages: {res.status_code}")
