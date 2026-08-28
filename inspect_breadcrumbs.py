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

url = "https://www.avoltium.in/contact-us/"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

try:
    response = requests.get(url, headers=headers, verify=False, timeout=10)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find breadcrumb container
        breadcrumbs = soup.find(class_='entry-crumbs')
        if breadcrumbs:
            print("Breadcrumbs found:")
            print(breadcrumbs.prettify())
        else:
            breadcrumbs = soup.find(class_='td-category-header')
            if breadcrumbs:
                print("Category header found:")
                print(breadcrumbs.prettify())
            else:
                print("Could not find standard tagDiv breadcrumb classes.")
                
        # Find title
        title = soup.find('h1', class_='entry-title')
        if title:
            print("\nTitle found:")
            print(title.prettify())
            
except Exception as e:
    print(f"Error: {e}")
