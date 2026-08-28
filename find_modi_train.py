import os
import urllib.request
import json
import base64

WP_URL = "https://www.avoltium.in"
# Parse .env manually
try:
    with open(".env", "r") as f:
        for line in f:
            if "WP_USERNAME=" in line:
                WP_USERNAME = line.split("=")[1].strip()
            elif "WP_APP_PASSWORD=" in line:
                WP_APP_PASSWORD = line.split("=")[1].strip()
except:
    pass

auth_string = f"{WP_USERNAME}:{WP_APP_PASSWORD}"
base64_auth = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")

print("Searching for Modi train posts...")
url = f"{WP_URL}/wp-json/wp/v2/posts?search=modi+train"
req = urllib.request.Request(url)
req.add_header("Authorization", f"Basic {base64_auth}")

try:
    with urllib.request.urlopen(req) as response:
        if response.status == 200:
            posts = json.loads(response.read().decode())
            for p in posts:
                print(f"Found Post ID: {p['id']}, Title: {p['title']['rendered']}, Featured Media: {p['featured_media']}")
except Exception as e:
    print(f"Error searching posts: {e}")
