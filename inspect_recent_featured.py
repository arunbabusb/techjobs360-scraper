import urllib.request
import json
import base64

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

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=15&_embed=1", headers=headers)
with urllib.request.urlopen(req) as res:
    posts = json.loads(res.read().decode())
    for p in posts:
        pid = p["id"]
        title = p["title"]["rendered"]
        embedded = p.get("_embedded", {})
        fm = embedded.get("wp:featuredmedia", [])
        src = fm[0].get("source_url", "NONE") if fm else "NONE"
        fname = src.split("/")[-1] if src != "NONE" else "NONE"
        print(f"Post {pid}: {title[:40]} | {fname}")
