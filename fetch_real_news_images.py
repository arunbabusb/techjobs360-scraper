# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests"
# ]
# ///
import requests
import urllib.parse

def get_wikimedia_image(query):
    print(f"Searching Wikimedia Commons for: '{query}'...")
    url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit=1&prop=imageinfo&iiprop=url|extmetadata|user&format=json"
    
    headers = {"User-Agent": "AvoltiumBot/1.0 (https://www.avoltium.in; arun@avoltium.in)"}
    res = requests.get(url, headers=headers, timeout=10)
    
    if res.status_code == 200 and 'query' in res.json():
        pages = res.json()['query']['pages']
        for page_id, page in pages.items():
            imageinfo = page['imageinfo'][0]
            img_url = imageinfo['url']
            artist = imageinfo.get('extmetadata', {}).get('Artist', {}).get('value', 'Wikimedia Commons')
            license_short = imageinfo.get('extmetadata', {}).get('LicenseShortName', {}).get('value', 'CC BY-SA')
            
            print(f"Found Real Image URL: {img_url}")
            print(f"Credit: {artist} ({license_short})")
            return img_url, artist, license_short
            
    print("No Wikimedia image found.")
    return None, None, None

# Test for PM Modi
get_wikimedia_image("Narendra Modi official portrait")
