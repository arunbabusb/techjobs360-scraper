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
import urllib.parse
import time
import random
import sys

# Force unbuffered output so we can see logs instantly
sys.stdout.reconfigure(line_buffering=True)

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def upload_image_to_wordpress(image_url):
    if not image_url:
        return None
        
    max_retries = 3
    for attempt in range(max_retries):
        try:
            img_response = requests.get(image_url, stream=True, timeout=20)
            if img_response.status_code != 200:
                print(f"      -> Image generation returned {img_response.status_code}. Retrying...")
                time.sleep(5)
                continue
                
            content_type = img_response.headers.get('content-type', 'image/jpeg')
            ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
            ext = ext.split(';')[0]  
            filename = f"ai_backfill_v2_{int(time.time())}.{ext}"

            media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
            media_headers = {
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Type": content_type
            }
            
            upload_response = requests.post(
                media_endpoint,
                auth=auth,
                headers=media_headers,
                data=img_response.content,
                timeout=30
            )
            
            if upload_response.status_code in (200, 201):
                return upload_response.json().get('id')
            else:
                print(f"      -> Upload failed. Status: {upload_response.status_code}. Retrying...")
                time.sleep(3)
        except requests.exceptions.Timeout:
            print(f"      -> Image gen timed out (Attempt {attempt+1}/{max_retries}). Retrying in 10s...")
            time.sleep(10)
        except Exception as e:
            print(f"      -> Exception: {e}")
            time.sleep(5)
    return None

def rewrite_article_content(title, old_content):
    prompt = f"""
    You are an expert engineering editor for Avoltium.in, a premium global Green Hydrogen consulting and news platform.
    We are upgrading our old, short news articles into massive, highly technical, deep-dive SEO articles.
    
    Original Headline: {title}
    Old Short Content (for context): {old_content[:1500]}
    
    Instructions:
    1. Completely rewrite the article to be massive, in-depth, and strictly over 1000 words.
    2. Focus heavily on technical implications, engineering challenges, electrolyzer technology, Balance of Plant, policies, and market impact.
    3. Format the article in clean HTML for WordPress. Use exactly this structure:
       <h2>Catchy SEO Title Here</h2>
       <p>Introduction paragraph...</p>
       <h3>Technical Breakdown</h3>
       <p>Deep dive text...</p>
       <h3>Market & Economic Impact</h3>
       <p>Text...</p>
       <h3>Future Outlook</h3>
       <p>Text...</p>
    4. Do not include markdown code block backticks.
    5. Write a completely new, catchy, professional SEO title formatted as an <h2> at the very top.
    """
    
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    try:
        response = requests.post(api_url, json=payload, headers=headers, timeout=60)
        if response.status_code == 200:
            content = response.json()['candidates'][0]['content']['parts'][0]['text']
            if content.startswith("```html"): content = content[7:]
            if content.endswith("```"): content = content[:-3]
            return content.strip()
    except Exception as e:
        print(f"      -> Failed to rewrite content: {e}")
    return ""

def process_posts():
    page = 1
    total_processed = 0
    
    print("Starting massive content rewrite and image generation for existing posts...")
    while True:
        try:
            res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth, timeout=30)
            if res.status_code != 200:
                break
                
            posts = res.json()
            if not posts:
                break
                
            for post in posts:
                post_id = post['id']
                title = post['title']['rendered']
                clean_title = title.replace("&#8217;", "'").replace("&#038;", "&")
                old_content = post['content']['rendered']
                
                print(f"\n[{post_id}] Processing: {clean_title[:50]}...")
                payload = {}
                
                # 1. Rewrite Content
                print("    -> Rewriting content to 1000+ words...")
                new_content = rewrite_article_content(clean_title, old_content)
                if new_content and len(new_content) > len(old_content):
                    payload['content'] = new_content
                else:
                    print("    -> Content rewrite failed or was shorter than original.")
                
                # 2. Generate Image
                print("    -> Generating AI image...")
                encoded_prompt = urllib.parse.quote(f"High quality cinematic photorealistic photo of {clean_title}, green energy, hydrogen infrastructure, engineering, futuristic, ultra detailed, 8k")
                seed = random.randint(1, 1000000)
                ai_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true&seed={seed}"
                media_id = upload_image_to_wordpress(ai_url)
                
                if media_id:
                    payload['featured_media'] = media_id
                    print(f"    -> AI Image attached (ID: {media_id})")
                
                # 3. Update WP
                if payload:
                    update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload, timeout=30)
                    if update_res.status_code == 200:
                        print(f"    -> [{post_id}] Successfully updated in WordPress!")
                    else:
                        print(f"    -> [{post_id}] Failed to update. {update_res.text}")
                        
                total_processed += 1
                time.sleep(4) 
                
            page += 1
        except Exception as e:
            print(f"Failed to fetch posts page {page}: {e}")
            break
        
    print(f"\nMassive rewrite complete! Processed {total_processed} total posts.")

if __name__ == "__main__":
    process_posts()
