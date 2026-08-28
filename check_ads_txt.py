# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests"
# ]
# ///
import requests
import urllib3
urllib3.disable_warnings()

url = "https://www.avoltium.in/ads.txt"
print("Checking for ads.txt...")
try:
    response = requests.get(url, verify=False, timeout=10)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print("Content:")
        print(response.text)
    else:
        print("ads.txt not found on the server.")
except Exception as e:
    print(f"Error fetching ads.txt: {e}")
