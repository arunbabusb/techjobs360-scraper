import json
import base64
import urllib.request

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "User-Agent": "Mozilla/5.0"
}

# Fetch pages with "job" or "post" in title
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/pages?search=post", headers=headers)
with urllib.request.urlopen(req) as resp:
    pages = json.loads(resp.read().decode())
    print(f"Found {len(pages)} matching pages:")
    for p in pages:
        print(f"ID: {p['id']}, Title: {p['title']['rendered']}, Link: {p['link']}")
