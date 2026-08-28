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

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
NEWS_CATEGORY_ID = 50

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def upload_image_to_wordpress(image_url):
    try:
        img_response = requests.get(image_url, stream=True, timeout=15)
        if img_response.status_code != 200:
            return None
            
        content_type = img_response.headers.get('content-type', 'image/jpeg')
        ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
        ext = ext.split(';')[0]  
        filename = f"ai_backfill_{int(time.time())}.{ext}"

        media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
        media_headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": content_type
        }
        
        upload_response = requests.post(
            media_endpoint,
            auth=auth,
            headers=media_headers,
            data=img_response.content
        )
        
        if upload_response.status_code in (200, 201):
            return upload_response.json().get('id')
    except Exception as e:
        print(f"Failed to upload image: {e}")
    return None

def process_posts():
    page = 1
    total_processed = 0
    
    print("Starting backfill process...")
    while True:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth)
        if res.status_code != 200:
            break
            
        posts = res.json()
        if not posts:
            break
            
        for post in posts:
            post_id = post['id']
            title = post['title']['rendered']
            # Clean up HTML entities in title if any
            clean_title = title.replace("&#8217;", "'").replace("&#038;", "&")
            categories = post['categories']
            featured_media = post['featured_media']
            
            needs_update = False
            payload = {}
            
            # 1. Check if we need to move the post
            if NEWS_CATEGORY_ID not in categories:
                payload['categories'] = [NEWS_CATEGORY_ID]
                needs_update = True
                print(f"[{post_id}] Moving to News category...")
                
            # 2. Check if we need to generate an AI image
            if featured_media == 0:
                print(f"[{post_id}] Generating AI image for: {clean_title[:50]}...")
                encoded_prompt = urllib.parse.quote(f"High quality cinematic photo of {clean_title}, green energy, hydrogen, engineering, futuristic")
                ai_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true"
                media_id = upload_image_to_wordpress(ai_url)
                
                if media_id:
                    payload['featured_media'] = media_id
                    needs_update = True
                else:
                    print(f"[{post_id}] Failed to get AI image.")
            
            if needs_update:
                update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
                if update_res.status_code == 200:
                    print(f"[{post_id}] Successfully updated!")
                else:
                    print(f"[{post_id}] Failed to update. {update_res.text}")
                    
            total_processed += 1
            time.sleep(1) # Prevent overloading WP server
            
        page += 1
        
    print(f"\nBackfill complete! Processed {total_processed} total posts.")

if __name__ == "__main__":
    process_posts()
