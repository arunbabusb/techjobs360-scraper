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

url = "https://www.avoltium.in/"
print(f"Diagnosing Image Loading on {url}...")

res = requests.get(url, verify=False, timeout=15)
if res.status_code == 200:
    soup = BeautifulSoup(res.text, 'html.parser')
    imgs = soup.find_all('img')
    print(f"Total <img> tags found on Homepage: {len(imgs)}")
    
    http_count = 0
    https_count = 0
    broken_count = 0
    
    for img in imgs[:10]:
        src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
        print(f"- Image SRC: {src}")
        if src:
            if src.startswith("http://"):
                http_count += 1
                print("  [WARNING] Mixed Content (HTTP URL on HTTPS site)!")
            elif src.startswith("https://"):
                https_count += 1
                
            # Ping image URL
            try:
                img_res = requests.get(src, verify=False, timeout=5)
                if img_res.status_code != 200:
                    print(f"  [ERROR] Image returned status {img_res.status_code}")
                    broken_count += 1
                else:
                    print(f"  [OK] Status 200 | Size: {len(img_res.content)} bytes")
            except Exception as e:
                print(f"  [ERROR] Exception pining image: {e}")
                broken_count += 1
    
    print(f"\nSummary: {http_count} HTTP (Mixed Content), {https_count} HTTPS, {broken_count} Broken")
else:
    print(f"Failed to load homepage: {res.status_code}")
