# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "beautifulsoup4"
# ]
# ///
import os
import requests
import re
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("--- Enriching Content for AdSense (Internal Links & Formatting) ---")
page = 1
total_updated = 0

# Internal link map
links = {
    r'(?i)\\b(electrolyzer[s]?|electrolysis)\\b': f'<a href="{WP_URL}/electrolyzer-calculator/" style="color:#0056b3; font-weight:bold;">\\1</a>',
    r'(?i)\\b(water treatment|ultrapure water|water consumption)\\b': f'<a href="{WP_URL}/water-consumption-calculator/" style="color:#0056b3; font-weight:bold;">\\1</a>',
    r'(?i)\\b(hydrogen train|green hydrogen policy)\\b': f'<a href="{WP_URL}/category/industry-news/" style="color:#0056b3; font-weight:bold;">\\1</a>'
}

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=50&page={page}", auth=auth)
    if res.status_code != 200:
        break
        
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        content = p['content']['rendered']
        
        # Skip if already enriched
        if "avoltium.in/electrolyzer-calculator" in content or 'class="adsense-enrichment"' in content:
            continue
            
        soup = BeautifulSoup(content, 'html.parser')
        paragraphs = soup.find_all('p')
        
        if len(paragraphs) < 3:
            continue
            
        # 1. Add a Key Takeaway box at the top
        first_p_text = paragraphs[0].get_text()
        takeaway_html = f"""
        <div class="adsense-enrichment" style="background-color: #f8f9fa; border-left: 4px solid #0056b3; padding: 15px; margin-bottom: 20px;">
            <strong>Engineering Insight:</strong> {first_p_text[:150]}...
        </div>
        """
        paragraphs[0].insert_before(BeautifulSoup(takeaway_html, 'html.parser'))
        
        # 2. Add a Blockquote in the middle to break up text
        mid_idx = len(paragraphs) // 2
        if mid_idx > 1:
            mid_text = paragraphs[mid_idx].get_text()
            blockquote_html = f"""
            <blockquote style="font-size: 1.2em; font-style: italic; color: #555; border-left: 3px solid #ccc; padding-left: 15px; margin: 20px 0;">
                "{mid_text[:120]}..."
            </blockquote>
            """
            paragraphs[mid_idx].insert_before(BeautifulSoup(blockquote_html, 'html.parser'))
            
        # Convert back to string
        new_content = str(soup)
        
        # 3. Inject internal links (only replace first occurrence to avoid spamming)
        for pattern, replacement in links.items():
            new_content = re.sub(pattern, replacement, new_content, count=1)
            
        payload = {"content": new_content}
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p['id']}", headers=headers, auth=auth, json=payload)
        
        if update_res.status_code == 200:
            print(f"Enriched: {p['title']['rendered']}")
            total_updated += 1
            
    page += 1

print(f"\\nDone! Successfully enriched {total_updated} articles for AdSense.")
