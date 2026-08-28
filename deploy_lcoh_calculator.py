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

def deploy_calculator():
    # Fetch all pages
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?per_page=100", headers=headers, auth=auth)
    if res.status_code != 200:
        print("Failed to fetch pages:", res.text)
        return

    pages = res.json()
    
    # Read the HTML file
    try:
        with open("widgets/lcoh_calculator.html", "r", encoding="utf-8") as f:
            html_content = f.read()
    except Exception as e:
        print("Failed to read HTML file:", e)
        return

    # Find the target page
    target_page = None
    for page in pages:
        title = page['title']['rendered'].lower()
        if 'lcoh' in title or 'levelized cost' in title:
            target_page = page
            break
            
    wrapped_content = f"<!-- wp:html -->\n{html_content}\n<!-- /wp:html -->"
            
    if target_page:
        print(f"Found target page: {target_page['title']['rendered']} (ID: {target_page['id']}). Updating...")
        payload = {"content": wrapped_content}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages/{target_page['id']}", headers=headers, auth=auth, json=payload)
        if update_res.status_code == 200:
            print("Successfully updated the LCOH calculator HTML on the page!")
            print(f"Check it out at: {target_page['link']}")
        else:
            print("Failed to update page:", update_res.text)
    else:
        print("Page 'LCOH Calculator' not found. Creating it now...")
        payload = {
            "title": "LCOH Calculator",
            "content": wrapped_content,
            "status": "publish"
        }
        create_res = requests.post(f"{WP_URL}/wp-json/wp/v2/pages", headers=headers, auth=auth, json=payload)
        if create_res.status_code == 201:
            new_page = create_res.json()
            print("Successfully created and published the LCOH calculator page!")
            print(f"Check it out at: {new_page['link']}")
        else:
            print("Failed to create page:", create_res.text)

if __name__ == "__main__":
    deploy_calculator()
