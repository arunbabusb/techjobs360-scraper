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
print(f"Pinging {url}...")
try:
    res = requests.get(url, verify=False, timeout=15)
    print(f"HTTP Status Code: {res.status_code}")
    print(f"Content Length: {len(res.text)} bytes")
    if res.status_code != 200:
        print(f"Response Preview: {res.text[:500]}")
    else:
        print("Site is responding with HTTP 200 OK.")
except Exception as e:
    print(f"Connection Exception: {e}")
