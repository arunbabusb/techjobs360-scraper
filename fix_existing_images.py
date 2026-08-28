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

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def upload_image_to_wordpress(image_url):
    if not image_url: return None
    for attempt in range(3):
        try:
            img_response = requests.get(image_url, stream=True, timeout=20)
            if img_response.status_code != 200:
                time.sleep(5)
                continue
            content_type = img_response.headers.get('content-type', 'image/jpeg')
            ext = content_type.split('/')[-1].split(';')[0] if '/' in content_type else 'jpg'
            filename = f"ai_realistic_img_{int(time.time())}.{ext}"
            media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
            media_headers = {"Content-Disposition": f'attachment; filename="{filename}"', "Content-Type": content_type}
            upload_response = requests.post(media_endpoint, auth=auth, headers=media_headers, data=img_response.content, timeout=30)
            if upload_response.status_code in (200, 201):
                return upload_response.json().get('id')
            time.sleep(3)
        except Exception as e:
            print(f"      -> Image exception: {e}")
            time.sleep(5)
    return None

def process_posts():
    page = 1
    total_processed = 0
    
    print("Starting massive realistic image replacement...")
    while True:
        try:
            res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=100&page={page}", headers=headers, auth=auth, timeout=30)
            if res.status_code != 200: break
            posts = res.json()
            if not posts: break
                
            for post in posts:
                post_id = post['id']
                title = post['title']['rendered']
                clean_title = title.replace("&#8217;", "'").replace("&#038;", "&").split(" - ")[0]
                
                print(f"[{post_id}] Generating realistic photo for: {clean_title[:40]}...")
                
                prompt = f"Editorial documentary photography of {clean_title}, real world industrial facility, natural lighting, professional photojournalism, realistic"
                encoded_prompt = urllib.parse.quote(prompt)
                seed = random.randint(1, 1000000)
                ai_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1200&height=630&nologo=true&seed={seed}"
                
                media_id = upload_image_to_wordpress(ai_url)
                if media_id:
                    update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json={'featured_media': media_id}, timeout=30)
                    if update_res.status_code == 200:
                        print(f"  -> Successfully replaced with real photo (ID: {media_id})")
                        total_processed += 1
                    else:
                        print(f"  -> Failed to update post {post_id}")
                
                time.sleep(2) 
            page += 1
        except Exception as e:
            print(f"Error fetching page {page}: {e}")
            break
            
    print(f"\nDone! Replaced {total_processed} images with realistic photos.")

if __name__ == "__main__":
    process_posts()
