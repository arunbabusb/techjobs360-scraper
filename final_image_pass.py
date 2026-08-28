# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import urllib.parse
import time
from dotenv import load_dotenv
import sys

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# Only the final stragglers: 429 rate limited or exhausted fallbacks
FINAL_TARGETS = {
    295: ["HydroFLEX hydrogen train", "hydrogen train UK", "Alstom iLint train"],
    283: ["green hydrogen production tank", "hydrogen gas storage", "green energy pipeline"],
    269: ["quality assurance laboratory", "industrial testing lab", "certification stamp"],
    172: ["construction worker helmet", "industrial worker safety", "safety signage factory"],
    170: ["hydrogen electrolysis plant", "green hydrogen electrolyzer farm", "renewable hydrogen"],
    166: ["oil drilling platform", "offshore petroleum platform", "oil rig platform"],
    164: ["petroleum refinery tower", "oil refinery distillation", "crude oil processing plant"],
}

BROWSER_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://commons.wikimedia.org/"
}
SEARCH_UA = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}

def get_wikimedia_image(query):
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

def download_with_retry(image_url, retries=3):
    for attempt in range(retries):
        try:
            res = requests.get(image_url, headers=BROWSER_UA, timeout=30)
            if res.status_code == 200:
                return res.content, res.headers.get('content-type', 'image/jpeg')
            elif res.status_code == 429:
                wait = 30 * (attempt + 1)
                print(f"    -> 429 rate limited. Waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"    -> Download HTTP {res.status_code}. Stopping.")
                return None, None
        except Exception as e:
            print(f"    -> Download exception: {e}")
            return None, None
    return None, None

def upload_to_wp(img_data, content_type, image_url):
    url_lower = image_url.lower()
    if url_lower.endswith('.png'):
        content_type = 'image/png'
    elif url_lower.endswith(('.jpg', '.jpeg')):
        content_type = 'image/jpeg'
    ext = 'png' if 'png' in content_type else 'jpg'
    filename = f"benchmarked_{int(time.time())}.{ext}"
    media_headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": content_type
    }
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/media", auth=auth, headers=media_headers, data=img_data, timeout=60)
    if res.status_code in (200, 201):
        return res.json().get('id')
    print(f"    -> Upload failed: {res.status_code} {res.text[:200]}")
    return None

def run_final_pass():
    print("=== FINAL TARGETED PASS - Stragglers Only ===\n")
    for post_id, queries in FINAL_TARGETS.items():
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}?context=edit", auth=auth)
        if res.status_code != 200:
            print(f"[{post_id}] Cannot fetch post.")
            continue
        post = res.json()
        print(f"\n[{post_id}] {post['title']['raw']}")

        img_url = artist = lic = None
        for q in queries:
            print(f"    -> Searching: '{q}'")
            img_url, artist, lic = get_wikimedia_image(q)
            if img_url:
                print(f"    -> Found: {img_url}")
                break

        if not img_url:
            print(f"    -> No image found. Skipping.")
            continue

        img_data, ctype = download_with_retry(img_url)
        if not img_data:
            print(f"    -> Download failed after retries. Skipping.")
            continue

        media_id = upload_to_wp(img_data, ctype, img_url)
        if not media_id:
            continue

        credit = f'<div style="margin-top:30px;padding:10px;border-top:1px solid #e2e8f0;font-size:0.85em;color:#64748b;font-style:italic;"><strong>Featured Image Credit:</strong> {artist} / {lic} via Wikimedia Commons</div>'
        import re
        raw = post['content']['raw']
        raw = re.sub(r'<div style="margin-top:30px.*?</div>', '', raw, flags=re.DOTALL)
        payload = {'featured_media': media_id, 'content': raw + credit}
        update = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
        if update.status_code == 200:
            print(f"    -> SUCCESS: Post {post_id} updated. (Media ID: {media_id})")
        else:
            print(f"    -> Update failed: {update.text[:200]}")

        time.sleep(10)  # Generous delay between posts to avoid 429

    print("\n=== FINAL PASS COMPLETE ===")

if __name__ == "__main__":
    run_final_pass()
