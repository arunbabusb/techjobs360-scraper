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
import urllib.parse
import time
import sys
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def ask_gemini(prompt):
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    retries = 3
    while retries > 0:
        try:
            response = requests.post(api_url, json=payload, headers=headers, timeout=60)
            if response.status_code == 200:
                content = response.json()['candidates'][0]['content']['parts'][0]['text']
                if content.startswith("```json"): content = content[7:]
                if content.endswith("```"): content = content[:-3]
                return content.strip()
            elif response.status_code == 429:
                print(f"Gemini API Error: 429 Rate Limit. Sleeping for 60 seconds...")
                time.sleep(60)
                retries -= 1
            else:
                print(f"Gemini API Error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"Gemini request failed: {e}")
            return None
    return None

def get_wikimedia_image(query):
    print(f"    -> Searching Wikimedia for: '{query}'")
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=3&prop=imageinfo&iiprop=url|extmetadata|user&format=json"
    
    req_headers = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}
    try:
        res = requests.get(url, headers=req_headers, timeout=10)
        if res.status_code == 200 and 'query' in res.json():
            pages = res.json()['query']['pages']
            # Just grab the first result
            for page_id, page in pages.items():
                imageinfo = page['imageinfo'][0]
                img_url = imageinfo['url']
                artist = imageinfo.get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                artist = str(artist).replace('<', '&lt;').replace('>', '&gt;')
                license_short = imageinfo.get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
                print(f"    -> Found Image: {img_url}")
                return img_url, artist, license_short
    except Exception as e:
        print(f"    -> Wikimedia search failed: {e}")
    
    print("    -> No Wikimedia image found.")
    return None, None, None

def upload_image_to_wordpress(image_url):
    try:
        img_response = requests.get(image_url, stream=True, timeout=20)
        if img_response.status_code != 200:
            return None
            
        content_type = img_response.headers.get('content-type', 'image/jpeg')
        ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
        ext = ext.split(';')[0]  
        filename = f"benchmarked_{int(time.time())}.{ext}"

        media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
        media_headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": content_type
        }
        
        upload_response = requests.post(media_endpoint, auth=auth, headers=media_headers, data=img_response.content, timeout=30)
        if upload_response.status_code in (200, 201):
            return upload_response.json().get('id')
    except Exception as e:
        print(f"    -> Upload failed: {e}")
    return None

def process_posts():
    print("=== STARTING SEMANTIC CONTENT & IMAGE BENCHMARKING ===")
    page = 1
    processed = 0
    
    while True:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10&page={page}", auth=auth)
        if res.status_code != 200:
            break
            
        posts = res.json()
        if not posts:
            break
            
        for post in posts:
            post_id = post['id']
            title = post['title']['rendered']
            old_content = post['content']['rendered']
            print(f"\n[{post_id}] {title}")
            
            prompt = f"""
            You are the Chief Engineer at Avoltium.in. You must strictly rewrite this technical article and extract the semantic image subject.
            
            RULES FOR CONTENT:
            1. NO AI FLUFF. Do not use generic intros (e.g. "In today's world", "Delving into", "Beacon of hope").
            2. Write like an experienced human engineer briefing their team. Keep sentences punchy, direct, and factual.
            3. Use standard industry terminology (BOP, CAPEX, PEM, AWE, LCOH).
            4. Retain existing HTML structure (<h2>, <p>).
            
            RULES FOR IMAGE SEARCH QUERY:
            1. Understand the actual meaning of the article. Do NOT use literal idioms. 
            2. If it says "company ships product", the query should be the physical product (e.g., "alkaline electrolyzer"). Never "ship" or "boat".
            3. For BOP -> use "balance of plant industrial" or "industrial pipes". For electrolyzers -> "electrolyzer". For government/policy -> "government building" or "policy signing". For trains -> "hydrogen train".
            4. Keep the query 1-4 words max, highly optimized for Wikipedia/Wikimedia searches.
            
            ARTICLE HEADLINE: {title}
            ORIGINAL CONTENT: {old_content[:1500]}
            
            Respond ONLY with a JSON object in this exact format:
            {{
                "search_query": "your precise literal semantic search query",
                "rewritten_content": "your fluff-free HTML content"
            }}
            """
            
            json_str = ask_gemini(prompt)
            if not json_str:
                print("    -> Gemini failed to process.")
                continue
                
            try:
                data = json.loads(json_str)
                search_query = data.get('search_query', '')
                new_content = data.get('rewritten_content', '')
            except Exception as e:
                print(f"    -> JSON Parsing failed: {e}")
                continue
                
            if not new_content or not search_query:
                print("    -> Invalid Gemini output.")
                continue
                
            print(f"    -> Semantic Query: '{search_query}'")
            
            # Fetch Image
            img_url, artist, license_name = get_wikimedia_image(search_query)
            media_id = None
            if img_url:
                media_id = upload_image_to_wordpress(img_url)
                
            payload = {}
            if media_id:
                payload['featured_media'] = media_id
                print(f"    -> Attached real featured image! (ID: {media_id})")
                
                # Append credit block
                credit_html = f"""
                <div style="margin-top: 30px; padding: 10px; border-top: 1px solid #e2e8f0; font-size: 0.85em; color: #64748b; font-style: italic;">
                    <strong>Featured Image Credit:</strong> {artist} / {license_name} via Wikimedia Commons
                </div>
                """
                new_content += credit_html
                
            payload['content'] = new_content
            
            # Update WP
            update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
            if update_res.status_code == 200:
                print(f"    -> SUCCESS: Post {post_id} benchmarked and updated.")
                processed += 1
            else:
                print(f"    -> Failed to update post: {update_res.text}")
                
            time.sleep(3) # API limits
            
        page += 1
        
    print(f"\n=== SWEEP COMPLETE: Benchmarked {processed} posts ===")

if __name__ == "__main__":
    process_posts()
