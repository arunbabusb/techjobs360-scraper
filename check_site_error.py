# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests"
# ]
# ///
import requests
import urllib3
urllib3.disable_warnings()

url = "https://www.avoltium.in/"
print("Checking site status...")
try:
    response = requests.get(url, verify=False, timeout=10)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 500:
        print("Confirmed HTTP 500 Critical Error on frontend.")
except Exception as e:
    print(f"Error connecting: {e}")
