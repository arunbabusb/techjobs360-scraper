# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os, requests, urllib.parse, time, re, sys
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
auth = (os.getenv("WP_USERNAME"), os.getenv("WP_APP_PASSWORD"))
wp_headers = {"Content-Type": "application/json"}
SEARCH_UA = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in)"}
POST_ID = 164

# Try multiple different oil market queries to avoid the same 429-triggering file
QUERIES = [
    "crude oil barrel price",
    "oil tanker ship",
    "petroleum market trading floor",
    "oil well pump jack",
    "oil pipeline infrastructure",
]

def search(q):
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(q)}&gsrnamespace=6&gsrlimit=8&prop=imageinfo&iiprop=url|extmetadata&format=json"
    res = requests.get(url, headers=SEARCH_UA, timeout=15)
    if res.status_code == 200 and 'query' in res.json():
        for _, page in sorted(res.json()['query']['pages'].items()):
            img_url = page['imageinfo'][0]['url']
            if img_url.lower().endswith(('.jpg', '.jpeg')):  # JPG only - more reliable
                artist = page['imageinfo'][0].get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
                artist = str(artist).replace('<', '&lt;').replace('>', '&gt;')
                lic = page['imageinfo'][0].get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
                return img_url, artist, lic
    return None, None, None

def try_upload(img_url, artist, lic):
    fname = img_url.split('/')[-1].split('?')[0]
    session = requests.Session()
    session.headers.update({
        "User-Agent": f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
        "Referer": "https://en.wikipedia.org/wiki/Oil_refinery",
        "Accept": "image/jpeg,image/*;q=0.9",
    })
    dl = session.get(img_url, timeout=60)
    print(f"    -> Download: HTTP {dl.status_code}, {len(dl.content)} bytes")
    if dl.status_code != 200 or len(dl.content) < 10000:
        return None

    upload_headers = {
        "Content-Disposition": f'attachment; filename="{fname}"',
        "Content-Type": "image/jpeg"
    }
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/media", auth=auth, headers=upload_headers, data=dl.content, timeout=120)
    if res.status_code in (200, 201):
        media_id = res.json().get('id')
        print(f"    -> Media uploaded! ID: {media_id}")

        post = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{POST_ID}?context=edit", auth=auth).json()
        credit = f'<div style="margin-top:30px;padding:10px;border-top:1px solid #e2e8f0;font-size:0.85em;color:#64748b;font-style:italic;"><strong>Featured Image Credit:</strong> {artist} / {lic} via Wikimedia Commons</div>'
        raw = re.sub(r'<div style="margin-top:30px.*?</div>', '', post['content']['raw'], flags=re.DOTALL)
        update = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{POST_ID}", headers=wp_headers, auth=auth, json={'featured_media': media_id, 'content': raw + credit})
        if update.status_code == 200:
            print(f"    -> SUCCESS: Post {POST_ID} updated!")
            return media_id
    print(f"    -> Upload failed: {res.status_code} {res.text[:150]}")
    return None

print(f"=== ONE LAST POST: {POST_ID} - Global Oil Markets ===\n")
for q in QUERIES:
    print(f"\nTrying query: '{q}'")
    img_url, artist, lic = search(q)
    if not img_url:
        print("    -> No JPG found.")
        continue
    print(f"    -> Found: {img_url}")
    result = try_upload(img_url, artist, lic)
    if result:
        print("\n=== DONE ===")
        break
    time.sleep(15)
else:
    print("\n=== All queries failed. Post 164 image not set. ===")
