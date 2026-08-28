# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
#     "beautifulsoup4"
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

# Only posts that failed to find images in the previous run.
# Multiple fallback queries per post - tries each in order until one returns a valid image.
FALLBACKS = {
    686: ["hydrogen plant industrial piping", "natural gas pipeline", "industrial chemical plant"],
    315: ["alkaline electrolyzer", "industrial hydrogen production", "green hydrogen facility"],
    307: ["renewable energy conference", "green energy summit panel", "energy industry conference"],
    303: ["hydrogen railway locomotive", "passenger train", "indian railway locomotive"],
    302: ["fuel cell train", "hydrogen locomotive", "railway passenger train"],
    300: ["passenger hydrogen train", "railway train modern", "high speed train"],
    298: ["indian prime minister train ceremony", "train inauguration india", "railway india inauguration"],
    297: ["Paradip port india", "odisha port aerial", "indian industrial port"],
    296: ["india railway route", "modern passenger train india", "railway train station india"],
    295: ["hydrogen powered train", "green railway india", "train railway green"],
    283: ["green hydrogen gas export", "hydrogen fuel export", "hydrogen storage tank export"],
    282: ["hydrogen fuel cell vehicle", "fuel cell train mechanism", "hydrogen train technology"],
    269: ["fuel quality certification", "quality assurance laboratory", "green fuel certification label"],
    172: ["safety helmet industrial worker", "PPE equipment industrial", "worker safety industrial"],
    170: ["green hydrogen production facility", "hydrogen energy plant", "renewable energy facility"],
    166: ["offshore oil rig", "oil drilling platform", "drilling rig offshore"],
    164: ["oil refinery", "crude oil refinery aerial", "petroleum refinery"],
}

def get_wikimedia_image(query):
    print(f"    -> Searching Wikimedia for: '{query}'")
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url|extmetadata|user&format=json"
    req_headers = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}

    try:
        res = requests.get(url, headers=req_headers, timeout=15)
        if res.status_code == 200 and 'query' in res.json():
            pages = res.json()['query']['pages']
            for page_id, page in sorted(pages.items()):
                imageinfo = page['imageinfo'][0]
                img_url = imageinfo['url']
                if not img_url.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                artist = imageinfo.get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                artist = str(artist).replace('<', '&lt;').replace('>', '&gt;')
                license_short = imageinfo.get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
                print(f"    -> Found Image: {img_url}")
                return img_url, artist, license_short
    except Exception as e:
        print(f"    -> Wikimedia search failed: {e}")
    return None, None, None

def upload_image_to_wordpress(image_url):
    try:
        # Must use a browser User-Agent or Wikimedia returns 403
        browser_ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Referer": "https://commons.wikimedia.org/"}
        img_response = requests.get(image_url, headers=browser_ua, timeout=30)
        if img_response.status_code != 200:
            print(f"    -> Download failed: HTTP {img_response.status_code}")
            return None
        
        url_lower = image_url.lower()
        if url_lower.endswith('.png'):
            content_type = 'image/png'
        elif url_lower.endswith('.jpg') or url_lower.endswith('.jpeg'):
            content_type = 'image/jpeg'
        else:
            content_type = img_response.headers.get('content-type', 'image/jpeg').split(';')[0]
        
        ext = 'png' if 'png' in content_type else 'jpg'
        filename = f"benchmarked_{int(time.time())}.{ext}"
        media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
        media_headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": content_type
        }
        upload_response = requests.post(media_endpoint, auth=auth, headers=media_headers, data=img_response.content, timeout=60)
        if upload_response.status_code in (200, 201):
            return upload_response.json().get('id')
        else:
            print(f"    -> Upload HTTP error: {upload_response.status_code} {upload_response.text[:300]}")
    except Exception as e:
        print(f"    -> Upload exception: {e}")
    return None

def run_fallbacks():
    print("=== FALLBACK IMAGE SWEEP - Targeting Failed Posts ===\n")

    for post_id, query_list in FALLBACKS.items():
        print(f"\n[{post_id}] Processing fallback...")

        # Fetch current post
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}?context=edit", auth=auth)
        if res.status_code != 200:
            print(f"    -> Cannot fetch post: {res.status_code}")
            continue

        post = res.json()
        print(f"    -> Title: {post['title']['raw']}")

        img_url = artist = license_name = None
        for query in query_list:
            img_url, artist, license_name = get_wikimedia_image(query)
            if img_url:
                break

        if not img_url:
            print(f"    -> All fallbacks exhausted. Skipping image for post {post_id}.")
            continue

        media_id = upload_image_to_wordpress(img_url)
        if not media_id:
            print(f"    -> Upload failed for post {post_id}.")
            continue

        credit_html = f"""
        <div style="margin-top: 30px; padding: 10px; border-top: 1px solid #e2e8f0; font-size: 0.85em; color: #64748b; font-style: italic;">
            <strong>Featured Image Credit:</strong> {artist} / {license_name} via Wikimedia Commons
        </div>
        """
        raw_content = post['content']['raw']
        # Remove any old credit block if present to avoid duplication
        if '<strong>Featured Image Credit:</strong>' in raw_content:
            import re
            raw_content = re.sub(r'<div style="margin-top: 30px.*?</div>', '', raw_content, flags=re.DOTALL)

        payload = {
            'featured_media': media_id,
            'content': raw_content + credit_html
        }
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
        if update_res.status_code == 200:
            print(f"    -> SUCCESS: Post {post_id} now has a real image. (Media ID: {media_id})")
        else:
            print(f"    -> Update failed: {update_res.text}")

        time.sleep(2)

    print("\n=== FALLBACK SWEEP COMPLETE ===")

if __name__ == "__main__":
    run_fallbacks()
