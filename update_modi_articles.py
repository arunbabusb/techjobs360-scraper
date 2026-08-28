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

print("--- Updating PM Modi Articles with Official Real Photograph & Photo Credits ---")

# 1. Download official PM Modi photograph from Wikimedia Commons
img_url = "https://upload.wikimedia.org/wikipedia/commons/c/c4/Official_Photograph_of_Prime_Minister_Narendra_Modi_Portrait.png"
headers_user_agent = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
res_img = requests.get(img_url, headers=headers_user_agent, timeout=30)

if res_img.status_code == 200:
    print("Uploading official PM Modi photograph to WordPress Media Library...")
    media_headers = {
        "Content-Type": "image/png",
        "Content-Disposition": 'attachment; filename="official_pm_narendra_modi.png"'
    }
    media_res = requests.post(f"{WP_URL}/wp-json/wp/v2/media", headers=media_headers, auth=auth, data=res_img.content, timeout=30)
    
    if media_res.status_code == 201:
        media_id = media_res.json()['id']
        print(f"Successfully uploaded media ID: {media_id}")
        
        # Add caption to media
        caption_data = {
            "caption": "Official Photograph of Prime Minister Narendra Modi. Photo Credit: Prime Minister's Office (GODL-India / Wikimedia Commons)",
            "alt_text": "Prime Minister Narendra Modi"
        }
        requests.post(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", headers=headers, auth=auth, json=caption_data)
        
        # 2. Search for PM Modi posts and attach the media
        res_posts = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?search=Modi&per_page=20", auth=auth)
        if res_posts.status_code == 200:
            posts = res_posts.json()
            for p in posts:
                p_id = p['id']
                p_title = p['title']['rendered']
                
                # Attach featured media ID
                up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"featured_media": media_id})
                if up_res.status_code == 200:
                    print(f"Attached Official PM Modi Photo to [{p_id}]: {p_title}")
                else:
                    print(f"Failed to update post {p_id}: {up_res.status_code}")
else:
    print(f"Failed to download image: {res_img.status_code}")
