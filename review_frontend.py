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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

print("Reviewing frontend homepage...")
try:
    response = requests.get(url, headers=headers, verify=False, timeout=10)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        titles = soup.find_all('h3', class_='entry-title')
        if not titles:
            titles = soup.find_all('h3')
            
        print(f"Found {len(titles)} article titles on the homepage.")
        
        print("Latest visible articles:")
        for i, t in enumerate(titles[:5]):
            print(f"- {t.get_text(strip=True)}")
            
    else:
        print(f"Failed to fetch homepage: {response.status_code}")
except Exception as e:
    print(f"Error fetching page: {e}")
