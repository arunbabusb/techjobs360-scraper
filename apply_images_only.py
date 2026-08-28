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
import json
import urllib.parse
import time
import re
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import sys

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# Precise semantic mappings - CONTEXT AWARE. Read the title, understand the subject.
# RULES:
# - 'BriHyNergy Ships 15MW' -> Ships here means 'dispatched a product', not a boat -> PEM electrolyzer stack
# - 'Ultrapure water' -> The water quality/purity needed for electrolyzers, not a train
# - 'Can Green Hydrogen become India's Next Export Industry' -> Talks about H2 export VALUE, not shipping container
# - '27 Hydrogen trade' -> About trade/market for hydrogen, use pipeline or trading floor image
# - BOP for Well Control -> Blowout Preventer (oil & gas BOP), NOT Balance of Plant
# - BOP for Hydrogen Facilities -> Balance of Plant (pipes, pumps, utilities in a plant)
ID_TO_QUERY = {
    882: "high pressure gas compressor",           # Compressor tech for H2 storage
    686: "green hydrogen plant piping",             # Balance of Plant for H2 facilities - pumps, pipes, utilities
    613: "PEM electrolyzer stack",                  # Next-gen PEM electrolyzer architecture
    419: "PEM electrolyzer industrial",             # BriHyNergy ships = dispatches product; the product is a 15MW PEM system
    417: "offshore wind farm",                      # Clean energy deals: offshore wind is prominent in title
    415: "battery energy storage system",           # Batteries AND Hydrogen article - show the battery side, H2 everywhere else
    413: "hydrogen pipeline",                       # 27 Hydrogen trade - trading/transport of hydrogen via pipelines
    411: "water treatment facility",               # Ultrapure water for electrolyzers - deionized water, water purity equipment
    409: "hydrogen train railway",                  # Hydrogen Train article
    407: "hydrogen train station",                  # Hydrogen rail article
    405: "electrolysis water splitting",            # Green hydrogen explained - how it's produced via electrolysis
    403: "india ministry renewable energy",         # India's Green H2 Mission report - government/ministry image
    401: "india state government policy",           # Haryana Govt green hydrogen policy
    319: "IIT campus laboratory india",             # IIT Kanpur Centre of Excellence
    317: "india parliament lok sabha",              # As told to Parliament - parliament building image
    315: "electrolyzer manufacturing plant",        # Greenzo Energy builds green hydrogen manufacturing
    308: "hydrogen train Alstom",                   # India's First Hydrogen-Powered Train
    307: "hydrogen summit conference",              # Global Hydrogen & Renewable Energy Summit
    306: "learning curve technology cost",          # Energy learning curve - cost reduction graph concept
    305: "PM Modi inauguration ceremony",           # PM Modi inaugurates hydrogen train
    303: "hydrogen train railway india",            # India launches hydrogen train
    302: "hydrogen fuel cell train engine",         # How hydrogen train works - the fuel cell engine inside
    301: "hydrogen fuel cell engine",               # Science behind hydrogen train engine
    300: "hydrogen train passenger railway",        # Why India's hydrogen train is special
    298: "PM Modi flagoff train ceremony",          # PM Modi to flag off hydrogen train
    297: "Paradip Port india aerial",               # Paradip Port hydrogen jetty - use port image
    296: "hydrogen train route map india",          # First hydrogen train launch route features
    295: "green hydrogen train Jind Sonipat",       # India's hydrogen train new era
    283: "green hydrogen export industry",          # Can GH2 become India's next export - export of hydrogen gas
    282: "hydrogen train working mechanism",        # Hydrogen train working, advantages, challenges
    281: "heritage railway steam locomotive",       # Hydrogen for Heritage Project - heritage railway converted to H2
    279: "solar power india gujarat",               # Gujarat data centre + solar capacity growth - solar image
    269: "green hydrogen certification",            # Green hydrogen certification portal - certification/quality stamp
    172: "hse safety helmet industrial",            # HSEQ safety culture - proper PPE and safety culture image
    170: "electrolyzer commercial scale",           # Green Hydrogen 2025 commercial scale - commercial electrolyzer farm
    168: "blowout preventer well control",          # BOP Testing: this is OIL & GAS BOP - Blowout Preventer
    166: "drilling rig automation robotics",        # Automated drilling systems
    164: "oil price market chart",                  # Global oil markets 2026 key trends
}

FLUFF_PHRASES = [
    "in today's rapidly evolving",
    "in today's world",
    "delving into",
    "beacon of hope",
    "as we look to the future",
    "it is important to note",
    "a significant milestone",
    "stands as a testament",
    "in conclusion,",
    "to sum up,",
    "ultimately,"
]

def remove_ai_fluff(html_content):
    soup = BeautifulSoup(html_content, "html.parser")
    for p in soup.find_all("p"):
        text_lower = p.get_text().lower()
        # If the paragraph contains known AI cliches, remove it.
        # Especially if it's the very first or very last paragraph and contains these words.
        for fluff in FLUFF_PHRASES:
            if fluff in text_lower:
                p.decompose()
                break
    return str(soup)

def get_wikimedia_image(query):
    print(f"    -> Searching Wikimedia for: '{query}'")
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url|extmetadata|user&format=json"
    req_headers = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}
    
    try:
        res = requests.get(url, headers=req_headers, timeout=15)
        if res.status_code == 200 and 'query' in res.json():
            pages = res.json()['query']['pages']
            for page_id, page in pages.items():
                imageinfo = page['imageinfo'][0]
                img_url = imageinfo['url']
                
                # Filter out pdf, webm, etc.
                if not img_url.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                    
                artist = imageinfo.get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                artist = str(artist).replace('<', '&lt;').replace('>', '&gt;')
                license_short = imageinfo.get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
                print(f"    -> Found Image: {img_url}")
                return img_url, artist, license_short
    except Exception as e:
        print(f"    -> Wikimedia search failed: {e}")
    
    print("    -> No valid Wikimedia image found.")
    return None, None, None

def upload_image_to_wordpress(image_url):
    try:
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
            print(f"    -> Upload HTTP error: {upload_response.status_code}")
    except Exception as e:
        print(f"    -> Upload exception: {e}")
    return None
        print(f"    -> Upload failed: {e}")
    return None

def process_posts():
    print("=== STARTING SEMANTIC IMAGE SWEEP (Bypassing Gemini Quota) ===")
    
    for post_id, query in ID_TO_QUERY.items():
        print(f"\n[{post_id}] Processing...")
        
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}?context=edit", auth=auth)
        if res.status_code != 200:
            print(f"    -> Failed to fetch post: {res.status_code}")
            continue
            
        post = res.json()
        title = post['title']['raw']
        old_content = post['content']['raw']
        print(f"    -> Title: {title}")
        
        new_content = remove_ai_fluff(old_content)
        
        img_url, artist, license_name = get_wikimedia_image(query)
        media_id = None
        if img_url:
            media_id = upload_image_to_wordpress(img_url)
            
        payload = {'content': new_content}
        if media_id:
            payload['featured_media'] = media_id
            print(f"    -> Attached real featured image! (ID: {media_id})")
            
            credit_html = f"""
            <div style="margin-top: 30px; padding: 10px; border-top: 1px solid #e2e8f0; font-size: 0.85em; color: #64748b; font-style: italic;">
                <strong>Featured Image Credit:</strong> {artist} / {license_name} via Wikimedia Commons
            </div>
            """
            payload['content'] = new_content + credit_html
            
        update_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", headers=headers, auth=auth, json=payload)
        if update_res.status_code == 200:
            print(f"    -> SUCCESS: Post {post_id} updated.")
        else:
            print(f"    -> Failed to update post: {update_res.text}")
            
        time.sleep(2)

    print("\n=== SWEEP COMPLETE ===")

if __name__ == "__main__":
    process_posts()
