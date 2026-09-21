import urllib.request
import json
import base64
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
u = env.get("TECHJOBS_WP_USERNAME", "admin")
p = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{u}:{p}".encode()).decode()
headers = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts/170372", headers=headers)
with urllib.request.urlopen(req) as res:
    post = json.loads(res.read().decode())
    content = post["content"]["rendered"]
    idx = content.find("Application Limit")
    if idx != -1:
        print("=== FOUND APPLICATION LIMIT ===")
        print(content[max(0, idx - 250):idx + 1000])
    else:
        print("Not found in post 170372")
