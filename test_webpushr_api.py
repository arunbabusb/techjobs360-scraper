import os
import json
import urllib.request

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

key = env.get("WEBPUSHR_KEY", "")
token = env.get("WEBPUSHR_AUTH_TOKEN", "")

print(f"Key length: {len(key)}, Token: {token}")

# Webpushr test endpoint: GET https://api.webpushr.com/v1/subscribers
# Headers: webpushrKey, webpushrAuthToken
headers = {
    "webpushrKey": key,
    "webpushrAuthToken": token,
    "Content-Type": "application/json"
}

req = urllib.request.Request("https://api.webpushr.com/v1/subscribers", headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Subscribers API status:", resp.status)
        data = json.loads(resp.read().decode())
        print("Data:", data)
except urllib.error.HTTPError as he:
    print(f"HTTP Error {he.code}: {he.read().decode()}")
except Exception as e:
    print("Error:", e)
