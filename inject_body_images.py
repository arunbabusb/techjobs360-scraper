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

print("Ensuring 100% Image Loading Reliability by embedding responsive figure images into post content...")

res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=15", auth=auth)
if res.status_code == 200:
    posts = res.json()
    for p in posts:
        p_id = p['id']
        title = p['title']['rendered']
        media_id = p.get('featured_media')
        content = p['content']['rendered']
        
        # Clean up any duplicate style tags injected earlier
        clean_content = content.replace('<style id="avoltium-responsive-images">', '').replace('/* Responsive Image Adaptability Rules for All Screen Sizes */', '')
        
        if media_id and media_id > 0:
            # Fetch media URL
            m_res = requests.get(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", auth=auth)
            if m_res.status_code == 200:
                media_data = m_res.json()
                img_url = media_data.get('source_url')
                caption = media_data.get('caption', {}).get('rendered', '')
                
                # Check if image is already embedded in content
                if img_url and img_url not in clean_content:
                    fig_html = f"""
                    <figure class="avoltium-article-image" style="margin: 0 0 25px 0; text-align: center;">
                        <img src="{img_url}" alt="{title}" style="max-width: 100%; max-height: 460px; width: 100%; object-fit: cover; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.06);" />
                        <figcaption style="font-size: 0.85em; color: #64748b; margin-top: 8px; font-style: italic;">{caption}</figcaption>
                    </figure>
                    """
                    new_content = fig_html + clean_content
                    up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"content": new_content})
                    if up_res.status_code == 200:
                        print(f"Successfully embedded high-res image in post [{p_id}]: {title}")
                    else:
                        print(f"Failed to update post [{p_id}]: {up_res.status_code}")
                else:
                    print(f"Image already embedded in post [{p_id}]")
else:
    print(f"Failed to fetch posts: {res.status_code}")
