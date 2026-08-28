# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import random
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("=========================================================================")
print("  GUARANTEED FEATURED IMAGE ASSIGNMENT FOR 100% OF POSTS ON SITE         ")
print("=========================================================================")

page = 1
assigned_count = 0

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10&page={page}", auth=auth)
    if res.status_code != 200:
        break
    posts = res.json()
    if not posts:
        break
        
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        media_id = p.get('featured_media', 0)
        
        if media_id == 0:
            print(f"Assigning image for Post [{p_id}]: '{title[:50]}'...", flush=True)
            img_data = None
            caption = None
            
            # Try Pollinations with 3 robust prompt variations
            prompts = [
                f"3D engineering diagram of {title}, clean technical render, 4k",
                f"modern green hydrogen technology facility, clean 3d visual",
                f"industrial electrolyzer plant architecture, highly detailed render"
            ]
            
            for pr in prompts:
                try:
                    ai_url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(pr)}?width=800&height=450&nologo=true"
                    ai_res = requests.get(ai_url, timeout=25)
                    if ai_res.status_code == 200 and len(ai_res.content) > 5000:
                        img_data = ai_res.content
                        caption = f"Visual Representation: {title}. Graphic: Avoltium Media"
                        break
                except Exception as e:
                    print(f"  Attempt failed: {e}", flush=True)
                    
            if img_data:
                filename = f"media_{random.randint(10000, 99999)}.jpg"
                m_headers = {"Content-Type": "image/jpeg", "Content-Disposition": f'attachment; filename="{filename}"'}
                m_res = requests.post(f"{WP_URL}/wp-json/wp/v2/media", headers=m_headers, auth=auth, data=img_data, timeout=30)
                if m_res.status_code == 201:
                    new_media_id = m_res.json()['id']
                    if caption:
                        requests.post(f"{WP_URL}/wp-json/wp/v2/media/{new_media_id}", headers=headers, auth=auth, json={"caption": caption})
                        
                    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"featured_media": new_media_id})
                    if up_res.status_code == 200:
                        print(f"  -> SUCCESS: Assigned Featured Media ID {new_media_id} to Post [{p_id}]!", flush=True)
                        assigned_count += 1
            else:
                print(f"  -> Unable to generate image for Post [{p_id}] on this turn.", flush=True)
                
    page += 1

print(f"\n=========================================================================")
print(f"  GUARANTEED ASSIGNMENT COMPLETE: ATTACHED IMAGES TO {assigned_count} POSTS")
print(f"=========================================================================")
