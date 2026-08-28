# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import json
import base64
from dotenv import load_dotenv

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
        "generationConfig": {"temperature": 0.8}
    }
    try:
        res = requests.post(api_url, json=payload, headers={"Content-Type": "application/json"})
        if res.status_code == 200:
            return res.json()['candidates'][0]['content']['parts'][0]['text'].strip()
        else:
            print(f"Gemini API returned {res.status_code}: {res.text}")
    except Exception as e:
        print(f"Gemini Request Exception: {e}")
    return ""

def generate_discover_article():
    print("Generating highly-engaging Discover article...")
    
    prompt = """
    You are an elite career strategist and tech influencer.
    Write a highly engaging, controversial, or extremely data-driven article (around 800 words) designed specifically for Google Discover.
    Target audience: Indian software engineers, freshers, and tech workers.
    
    Choose ONE of these topics and write about it:
    1. The brutal reality of surviving on a 3.5 LPA package in Bangalore in 2026.
    2. Why learning React in 2026 is a mistake if you want a high-paying job.
    3. The secret reason why Amazon is hiring so many Cloud Support Associates in India.
    4. Top 3 skills that will actually get you hired at TCS/Infosys off-campus this year.
    
    Requirements:
    - Output MUST be a JSON object with 'title' (catchy, emotional, click-worthy but NOT clickbait) and 'content' (HTML formatted).
    - Content must use inline CSS for a premium look. Use <h2>, <ul>, and <blockquote>.
    - Write it in the first-person perspective of an industry insider.
    - Do NOT include any markdown formatting blocks like ```json in the output. Just raw JSON.
    """
    
    response = ask_gemini(prompt)
    if not response:
        return None
        
    try:
        # Clean potential markdown
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
            
        data = json.loads(response.strip())
        
        astra_fix = """<style>
        @media (max-width: 768px) {
            .ast-container { padding-left: 10px !important; padding-right: 10px !important; }
            .ast-separate-container .ast-article-single, .ast-separate-container .ast-article-post {
                padding: 15px !important; margin: 0 !important;
            }
        }
        </style>
        """
        data['content'] = astra_fix + data['content']
        return data
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        print("Raw response was:")
        print(response)
        return None

def get_or_create_category(name):
    url = f"{WP_URL}/wp-json/wp/v2/categories?search={name}"
    res = requests.get(url, auth=auth, headers=headers)
    cats = res.json()
    if cats:
        return cats[0]['id']
    else:
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/categories", auth=auth, headers=headers, json={"name": name})
        return res.json()['id']

def run_discover_bot():
    article = generate_discover_article()
    if not article:
        print("Failed to generate article.")
        return
        
    cat_id = get_or_create_category("Career Guide")
    
    payload = {
        "title": article['title'],
        "content": article['content'],
        "status": "publish",
        "categories": [cat_id]
    }
    
    post_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", auth=auth, headers=headers, json=payload)
    if post_res.status_code in [200, 201]:
        print(f" Successfully published Discover Article: {payload['title']}")
    else:
        print(f" Failed to publish: {post_res.text}")

if __name__ == "__main__":
    run_discover_bot()
