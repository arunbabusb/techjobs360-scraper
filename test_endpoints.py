# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests"
# ]
# ///
import requests
import urllib3
urllib3.disable_warnings()

endpoints = [
    "https://avoltium.in/",
    "https://www.avoltium.in/",
    "https://www.avoltium.in/wp-json/"
]

for url in endpoints:
    print(f"Testing {url}...")
    try:
        res = requests.get(url, verify=False, timeout=8)
        print(f"  -> Status: {res.status_code}")
    except Exception as e:
        print(f"  -> Timed out / Error: {e}")
