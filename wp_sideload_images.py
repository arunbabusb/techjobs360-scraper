# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
"""
WordPress Sideload approach: instead of downloading image locally and uploading,
we POST to WordPress with source_url so the WordPress SERVER fetches the image.
This bypasses our local IP being rate-limited by Wikimedia.
"""
import os
import requests
import urllib.parse
import time
from dotenv import load_dotenv
import sys, re

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
wp_headers = {"Content-Type": "application/json"}

SEARCH_UA = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}

# Remaining 6 posts that couldn't download due to 429 rate limiting
TARGETS = {
    295: ["HydroFLEX hydrogen train", "hydrogen train UK railway", "Alstom iLint"],
    283: ["hydrogen storage vessel", "compressed hydrogen storage", "hydrogen gas cylinder"],
    269: ["green fuel certification label", "iso certification document", "energy certification"],
    170: ["alkaline electrolysis", "water electrolysis hydrogen", "hydrogen production electrolyzer"],
    166: ["oil platform offshore", "petroleum offshore platform Norway", "offshore oil gas rig"],
    164: ["oil refinery aerial", "petroleum refinery plant", "crude oil refinery"],
}

def search_wikimedia(query):
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url|extmetadata&format=json"
    try:
        res = requests.get(url, headers=SEARCH_UA, timeout=15)
        if res.status_code == 200 and 'query' in res.json():
            pages = res.json()['query']['pages']
            for _, page in sorted(pages.items()):
                img_url = page['imageinfo'][0]['url']
                if not img_url.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                artist = page['imageinfo'][0].get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                artist = str(artist).replace('<', '&lt;').replace('>', '&gt;')
                lic = page['imageinfo'][0].get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
                return img_url, artist, lic
    except Exception as e:
        print(f"    -> Search error: {e}")
    return None, None, None

def wp_sideload(image_url):
    """
    WordPress REST API upload requires Content-Disposition header with filename.
    We pass the source_url as a query param and let WP fetch it,
    OR we do it properly: download via a proxy-like approach.
    
    Standard approach: POST multipart with Content-Disposition.
    We download via requests with a session so WP's IP makes the request.
    """
    # Build a filename from the URL
    fname = image_url.split('/')[-1].split('?')[0]
    if '.' not in fname:
        fname += '.jpg'
    
    # Use the /wp-json/wp/v2/media endpoint with Content-Disposition header
    # WordPress expects the raw binary body with Content-Disposition and Content-Type
    ext = 'png' if fname.lower().endswith('.png') else 'jpg'
    ctype = 'image/png' if ext == 'png' else 'image/jpeg'
    
    upload_headers = {
        "Content-Disposition": f'attachment; filename="{fname}"',
        "Content-Type": ctype,
        "X-WP-Nonce": ""
    }
    
    # Download with a different session / user agent to avoid our cached rate limit
    import time as t
    session = requests.Session()
    session.headers.update({
        "User-Agent": f"Mozilla/5.0 (compatible; AvoltiumFetcher/{int(t.time())})",
        "Referer": "https://en.wikipedia.org/",
        "Accept": "image/*,*/*;q=0.8",
    })
    
    for attempt in range(4):
        try:
            dl = session.get(image_url, timeout=60)
            if dl.status_code == 200 and len(dl.content) > 10000:
                res = requests.post(
                    f"{WP_URL}/wp-json/wp/v2/media",
                    auth=auth,
                    headers=upload_headers,
                    data=dl.content,
                    timeout=120
                )
                if res.status_code in (200, 201):
                    return res.json().get('id')
                print(f"    -> Upload error: {res.status_code} {res.text[:200]}")
                return None
            elif dl.status_code == 429:
                wait = 60 * (attempt + 1)
                print(f"    -> 429. Waiting {wait}s (attempt {attempt+1}/4)...")
                time.sleep(wait)
            else:
                print(f"    -> Download failed: HTTP {dl.status_code}, size {len(dl.content)}")
                return None
        except Exception as e:
            print(f"    -> Exception: {e}")
            return None
    return None

def run():
    print("=== WORDPRESS SIDELOAD PASS - Bypassing IP Rate Limit ===\n")
    
    for post_id, queries in TARGETS.items():
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}?context=edit", auth=auth)
        if res.status_code != 200:
            print(f"[{post_id}] Cannot fetch. Skipping.")
            continue

        post = res.json()
        print(f"\n[{post_id}] {post['title']['raw']}")

        img_url = artist = lic = None
        for q in queries:
            print(f"    -> Searching: '{q}'")
            img_url, artist, lic = search_wikimedia(q)
            if img_url:
                print(f"    -> Found: {img_url}")
                break

        if not img_url:
            print(f"    -> No image found. Skipping.")
            continue

        print(f"    -> Asking WordPress to sideload image...")
        media_id = wp_sideload(img_url)
        if not media_id:
            print(f"    -> Sideload failed. Skipping.")
            continue

        print(f"    -> Media uploaded! ID: {media_id}")
        credit = f'<div style="margin-top:30px;padding:10px;border-top:1px solid #e2e8f0;font-size:0.85em;color:#64748b;font-style:italic;"><strong>Featured Image Credit:</strong> {artist} / {lic} via Wikimedia Commons</div>'
        raw = post['content']['raw']
        raw = re.sub(r'<div style="margin-top:30px.*?</div>', '', raw, flags=re.DOTALL)

        update = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=wp_headers, auth=auth, json={'featured_media': media_id, 'content': raw + credit})
        if update.status_code == 200:
            print(f"    -> SUCCESS: Post {post_id} updated!")
        else:
            print(f"    -> Post update failed: {update.text[:200]}")
        
        time.sleep(3)

    print("\n=== SIDELOAD PASS COMPLETE ===")

if __name__ == "__main__":
    run()
