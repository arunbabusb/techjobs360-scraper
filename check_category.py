# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
# ]
# ///
import requests
import urllib3
urllib3.disable_warnings()

url = "https://www.avoltium.in/category/technical-articles/"
print("Checking Technical Articles Category Page...")
try:
    response = requests.get(url, verify=False, timeout=10)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print("Successfully accessed category page.")
    else:
        print("Failed to access category page.")
except Exception as e:
    print(f"Error fetching page: {e}")
