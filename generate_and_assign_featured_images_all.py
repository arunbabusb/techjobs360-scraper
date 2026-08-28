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
print("  GENERATING & ATTACHING FEATURED IMAGES TO ALL POSTS WITHOUT MEDIA     ")
print("=========================================================================")

page = 1
total_assigned = 0

while True:
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=20&page={page}", auth=auth)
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
            print(f"Generating image for Post [{p_id}]: '{title[:50]}'...", flush=True)
            img_data = None
            caption = None
            
            # 1. Check if news topic for Wikimedia photo
            is_news_topic = any(k in title.lower() for k in ["modi", "policy", "india", "train", "government", "haryana", "port", "deal", "ship", "shell"])
            if is_news_topic:
                wiki_url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(title)}&gsrnamespace=6&gsrlimit=1&prop=imageinfo&iiprop=url|extmetadata&format=json"
                wiki_headers = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in)"}
                try:
                    wiki_res = requests.get(wiki_url, headers=wiki_headers, timeout=10)
                    if wiki_res.status_code == 200 and 'query' in wiki_res.json():
                        pages = wiki_res.json()['query']['pages']
                        for page_id, wiki_page in pages.items():
                            info = wiki_page['imageinfo'][0]
                            if info['url'].endswith(('.jpg', '.jpeg', '.png')):
                                real_res = requests.get(info['url'], headers=wiki_headers, timeout=15)
                                if real_res.status_code == 200:
                                    img_data = real_res.content
                                    artist = info.get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                                    caption = f"Photo Credit: {artist} (Wikimedia Commons)"
                                    break
                except Exception as e:
                    pass
                    
            # 2. Fallback to AI 3D Scientific Diagram Render
            if not img_data:
                clean_prompt = f"3D scientific engineering render of {title}, modern hydrogen facility, clean 4k diagram"
                encoded = urllib.parse.quote(clean_prompt)
                ai_url = f"https://image.pollinations.ai/prompt/{encoded}?width=800&height=450&nologo=true"
                try:
                    ai_res = requests.get(ai_url, timeout=25)
                    if ai_res.status_code == 200:
                        img_data = ai_res.content
                        caption = f"Visual Representation: {title}. Render: Avoltium Media"
                except Exception as e:
                    pass
                    
            # 3. Upload to WP Media & Attach to Post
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
                        print(f"  -> SUCCESS: Attached Featured Media ID {new_media_id} to Post [{p_id}]!", flush=True)
                        total_assigned += 1
                    else:
                        print(f"  -> Failed setting featured_media on [{p_id}]: {up_res.status_code}", flush=True)
                else:
                    print(f"  -> Media upload failed: {m_res.status_code}", flush=True)
                    
    page += 1

print(f"\n=========================================================================")
print(f"  FEATURED MEDIA ATTACHMENT COMPLETE: ASSIGNED IMAGES TO {total_assigned} POSTS")
print(f"=========================================================================")
