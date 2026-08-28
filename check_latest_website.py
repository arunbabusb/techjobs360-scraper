# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "beautifulsoup4"
# ]
# ///
import requests
from bs4 import BeautifulSoup
import urllib3
urllib3.disable_warnings()

url = "https://www.avoltium.in/"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

try:
    print(f"Fetching {url}...")
    response = requests.get(url, headers=headers, verify=False, timeout=15)
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        print("\n--- Homepage Title ---")
        title = soup.title.string if soup.title else 'No Title'
        print(title)
        
        print("\n--- Section Titles ---")
        block_titles = soup.find_all(class_='td-block-title')
        if not block_titles:
            block_titles = soup.find_all(['h3', 'h4'], class_=lambda x: x and 'title' in x)
            
        unique_titles = set()
        for t in block_titles:
            text = t.get_text(strip=True)
            if text and text not in unique_titles:
                unique_titles.add(text)
                print(f"- {text}")
                
        print("\n--- Checking specific elements ---")
        content_lower = response.text.lower()
        print(f"Contains 'app store': {'app store' in content_lower}")
        print(f"Contains 'stay on op': {'stay on op' in content_lower}")
        print(f"Contains 'trending in mobile': {'trending in mobile' in content_lower}")
        print(f"Contains 'editor picks': {'editor picks' in content_lower}")
        
    else:
        print(f"Failed to fetch homepage. Status code: {response.status_code}")
except Exception as e:
    print(f"Error fetching website: {e}")
