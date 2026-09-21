import os
import sys
import requests
import json
from bs4 import BeautifulSoup
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

def audit_nav():
    print(f"Fetching HTML from {WP_URL}...")
    r = requests.get(WP_URL)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Find all nav links
    nav_links = []
    for nav in soup.find_all(['nav', 'header', 'div'], class_=lambda c: c and ('menu' in c or 'header' in c or 'nav' in c)):
        for a in nav.find_all('a', href=True):
            text = a.get_text(strip=True)
            href = a['href']
            if href and (href.startswith('http') or href.startswith('/')):
                nav_links.append((text, href))
                
    print(f"Found {len(nav_links)} navigation links:")
    seen = set()
    for text, href in nav_links:
        if href in seen: continue
        seen.add(href)
        
        full_url = href if href.startswith('http') else WP_URL + href
        try:
            res = requests.get(full_url, timeout=8)
            status = res.status_code
            is_404 = (status == 404) or ('404' in res.text and len(res.text) < 15000) or ('Nothing Found' in res.text)
            flag = "❌ BROKEN" if is_404 else "✅ OK"
            print(f"{flag} [{status}] {text} -> {full_url} (Final: {res.url})")
        except Exception as e:
            print(f"❌ ERROR {text} -> {full_url} : {e}")

if __name__ == "__main__":
    audit_nav()
