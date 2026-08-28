# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "beautifulsoup4",
#     "python-dotenv",
# ]
# ///
import os
import requests
from bs4 import BeautifulSoup
import urllib3
urllib3.disable_warnings()

url = "https://www.avoltium.in/2026/08/02/balance-of-plant-bop-strategies-for-large-scale-green-hydrogen-facilities/"
print(f"Diagnosing Single Article Page: {url}...")

res = requests.get(url, verify=False, timeout=15)
if res.status_code == 200:
    soup = BeautifulSoup(res.text, 'html.parser')
    
    # Check style tag we injected earlier
    style = soup.find('style', id='avoltium-responsive-images')
    if style:
        print("FOUND injected style tag:")
        print(style.text[:300])
        
    imgs = soup.find_all('img')
    print(f"\nTotal <img> tags on Single Post Page: {len(imgs)}")
    for img in imgs:
        src = img.get('src') or img.get('data-src') or img.get('data-img-url')
        print(f"- Image SRC: {src} | Class: {img.get('class')}")
        if src:
            try:
                img_res = requests.get(src, verify=False, timeout=5)
                print(f"  -> Status: {img_res.status_code} | Bytes: {len(img_res.content)}")
            except Exception as e:
                print(f"  -> Error pinging image: {e}")
else:
    print(f"Failed to fetch post page: {res.status_code}")
