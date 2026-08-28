import os
import requests
import json
import re
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def remove_emojis(text):
    if not text:
        return text
    # A simple regex to remove emojis and some special characters
    return re.sub(r'[^\w\s,\.\-\&]', '', text).strip()

def update_categories():
    print("Fetching categories...")
    # Get all categories
    url = f"{WP_URL}/wp-json/wp/v2/categories?per_page=100"
    response = requests.get(url, auth=auth, headers=headers)
    if response.status_code != 200:
        print(f"Error fetching categories: {response.text}")
        return

    categories = response.json()
    for cat in categories:
        old_name = cat['name']
        new_name = remove_emojis(old_name)
        
        # Also clean up the description
        old_desc = cat.get('description', '')
        new_desc = remove_emojis(old_desc)
        
        if old_name != new_name or old_desc != new_desc:
            print(f"Updating category: '{old_name}' -> '{new_name}'")
            update_url = f"{WP_URL}/wp-json/wp/v2/categories/{cat['id']}"
            data = {
                "name": new_name,
                "description": new_desc
            }
            res = requests.post(update_url, auth=auth, headers=headers, json=data)
            if res.status_code in [200, 201]:
                print(f" Successfully updated {new_name}")
            else:
                print(f" Failed to update {new_name}: {res.text}")

def create_or_update_page(title, content, slug):
    print(f"Checking for page: {title}")
    url = f"{WP_URL}/wp-json/wp/v2/pages?slug={slug}"
    response = requests.get(url, auth=auth, headers=headers)
    
    data = {
        "title": title,
        "content": content,
        "status": "publish"
    }
    
    if response.status_code == 200 and len(response.json()) > 0:
        page_id = response.json()[0]['id']
        print(f"Page exists. Updating ID {page_id}")
        update_url = f"{WP_URL}/wp-json/wp/v2/pages/{page_id}"
        res = requests.post(update_url, auth=auth, headers=headers, json=data)
        if res.status_code == 200:
            print("Successfully updated.")
        else:
            print(f"Failed to update: {res.text}")
    else:
        print("Page does not exist. Creating...")
        create_url = f"{WP_URL}/wp-json/wp/v2/pages"
        res = requests.post(create_url, auth=auth, headers=headers, json=data)
        if res.status_code == 201:
            print("Successfully created.")
        else:
            print(f"Failed to create: {res.text}")

def update_admin_bio():
    print("Updating Admin Bio...")
    url = f"{WP_URL}/wp-json/wp/v2/users/1"
    data = {
        "description": "TechJobs360 Editorial Team. We are dedicated to providing the most accurate, actionable, and original tech career insights. Our team of ex-engineers and recruiters analyzes every job posting to give you the real verdict on salaries, interview processes, and career growth.",
        "name": "TechJobs360 Editorial Team"
    }
    res = requests.post(url, auth=auth, headers=headers, json=data)
    if res.status_code == 200:
        print("Successfully updated admin bio.")
    else:
        print(f"Failed to update admin bio: {res.text}")

if __name__ == "__main__":
    update_categories()
    
    about_us_content = """
    <h2>About TechJobs360</h2>
    <p>Welcome to TechJobs360.com, India's premier destination for tech career insights, verified job postings, and actionable interview advice. Unlike standard job boards, we don't just aggregate links. We analyze every single role we post.</p>
    
    <h3>Our Mission</h3>
    <p>Our mission is to bridge the gap between fresh graduates and the complex hiring requirements of top MNCs like Amazon, TCS, Google, and Infosys. We provide deep dives into salary breakdowns (CTC vs In-Hand), actual interview patterns, and raw, unfiltered career advice.</p>
    
    <h3>Who We Are</h3>
    <p>TechJobs360 is run by a dedicated team of former software engineers, HR professionals, and tech industry veterans who have sat on both sides of the interview table.</p>
    """
    create_or_update_page("About Us", about_us_content, "about-us")
    
    editorial_content = """
    <h2>Our Editorial Guidelines</h2>
    <p>At TechJobs360, trust and accuracy are our highest priorities. Our users rely on us for career-defining information, and we take that responsibility seriously.</p>
    
    <h3>1. Originality and Value</h3>
    <p>Every job posting on our platform includes an original "TechJobs360 Verdict" or specific interview tips. We do not blindly copy-paste corporate jargon. We translate it into what it actually means for your career.</p>
    
    <h3>2. Salary Accuracy</h3>
    <p>When reporting salaries, we strive to break down the "CTC" illusion. We use current tax slabs and standard EPF deductions to give you the most accurate In-Hand salary estimates possible.</p>
    
    <h3>3. Fact-Checking</h3>
    <p>All off-campus drives and hiring events are verified through official company portals or trusted recruitment partners before being published.</p>
    """
    create_or_update_page("Editorial Guidelines", editorial_content, "editorial-guidelines")
    
    update_admin_bio()
    print("Done!")
