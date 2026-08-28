# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "feedparser",
# ]
# ///
import os
import requests
import feedparser
from dotenv import load_dotenv
import time
import json
import base64

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def ask_gemini(prompt):
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7}
    }
    try:
        res = requests.post(api_url, json=payload, headers={"Content-Type": "application/json"})
        if res.status_code == 200:
            return res.json()['candidates'][0]['content']['parts'][0]['text'].strip()
    except Exception as e:
        print(f"Gemini Error: {e}")
    return ""

def generate_news_article(title, summary):
    prompt = f"""
    Act as a senior tech journalist for TechJobs360.
    I have a news piece about the Indian IT sector or Global Tech:
    Title: {title}
    Summary: {summary}
    
    Write a 600-word original news article. 
    Focus on what this news means for software engineers, freshers (2026 batch), or job seekers.
    Do NOT copy the summary. Use it as a seed to generate original analytical journalism.
    Format the output as clean HTML without any markdown formatting blocks (no ```html).
    Use <h2> and <h3> tags for subheadings.
    Add a final section called <h3>TechJobs360 Takeaway</h3> at the end.
    """
    astra_fix = """<style>
    @media (max-width: 768px) {
        .ast-container { padding-left: 10px !important; padding-right: 10px !important; }
        .ast-separate-container .ast-article-single, .ast-separate-container .ast-article-post {
            padding: 15px !important; margin: 0 !important;
        }
    }
    </style>
    """
    return astra_fix + ask_gemini(prompt)

def get_or_create_news_category():
    url = f"{WP_URL}/wp-json/wp/v2/categories?search=Tech News"
    res = requests.get(url, auth=auth, headers=headers)
    cats = res.json()
    if cats:
        return cats[0]['id']
    else:
        # Create it
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/categories", auth=auth, headers=headers, json={"name": "Tech News"})
        return res.json()['id']

def run_tech_news_bot():
    print("Fetching Google News for TechJobs360...")
    queries = [
        '("TCS" OR "Infosys" OR "Wipro") AND ("hiring" OR "fresher" OR "NQT")',
        '("Amazon" OR "Google" OR "Microsoft") AND ("layoffs" OR "hiring" OR "India")',
        '"software engineer" AND "salary" AND "India"'
    ]
    
    news_cat_id = get_or_create_news_category()
    
    import urllib.parse
    for q in queries:
        encoded_q = urllib.parse.quote(q)
        url = f'https://news.google.com/rss/search?q={encoded_q}&hl=en-IN&gl=IN&ceid=IN:en'
        feed = feedparser.parse(url)
        
        for entry in feed.entries[:2]: # Get top 2 for each query
            print(f"Processing: {entry.title.encode('ascii', 'ignore').decode('ascii')}")
            
            # Check if post already exists by title
            search_res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?search={entry.title}", auth=auth)
            if search_res.status_code == 200 and len(search_res.json()) > 0:
                print(" Already published. Skipping.")
                continue
                
            content = generate_news_article(entry.title, entry.get('summary', ''))
            if not content:
                continue
                
            payload = {
                "title": entry.title.split(" - ")[0], # Clean source name
                "content": content,
                "status": "publish",
                "categories": [news_cat_id]
            }
            
            post_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", auth=auth, headers=headers, json=payload)
            if post_res.status_code in [200, 201]:
                print(f" Published: {payload['title']}")
            else:
                print(f" Failed to publish: {post_res.text}")
            
            time.sleep(5)

if __name__ == "__main__":
    run_tech_news_bot()
