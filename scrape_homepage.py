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
    response = requests.get(url, headers=headers, verify=False, timeout=15)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # In Newspaper theme, block titles are usually in h4 with class 'td-block-title' 
        # or h3 with class 'entry-title' or inside elements with 'block-title' class.
        
        block_titles = soup.find_all(class_='td-block-title')
        if not block_titles:
            # try general h3/h4 that look like section titles
            block_titles = soup.find_all(['h3', 'h4'], class_=lambda x: x and 'title' in x)
            
        print("--- Section Block Titles Found on Homepage ---")
        unique_titles = set()
        for title in block_titles:
            text = title.get_text(strip=True)
            if text and text not in unique_titles:
                unique_titles.add(text)
                print(f"- {text}")
                
        if not unique_titles:
            print("No specific td-block-titles found. Let's list all h2 and h3s to get a sense of structure:")
            for h in soup.find_all(['h2', 'h3']):
                t = h.get_text(strip=True)
                if t:
                    print(f" {h.name.upper()}: {t}")
                    
    else:
        print(f"Failed to fetch homepage. Status: {response.status_code}")
except Exception as e:
    print(f"Error: {e}")
