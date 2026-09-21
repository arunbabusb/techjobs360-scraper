import os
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

WP_URL = env.get("TECHJOBS_WP_URL")
WP_USER = env.get("TECHJOBS_WP_USERNAME")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10", headers={"Authorization": f"Basic {creds}"})
with urllib.request.urlopen(req) as resp:
    posts = json.loads(resp.read().decode())
    for p in posts:
        media_id = p.get("featured_media", 0)
        media_url = ""
        if media_id:
            try:
                m_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", headers={"Authorization": f"Basic {creds}"})
                with urllib.request.urlopen(m_req) as m_resp:
                    m_data = json.loads(m_resp.read().decode())
                    media_url = m_data.get("source_url", "")
            except Exception as e:
                media_url = f"Error fetching media: {e}"
        print(f"ID: {p['id']} | Title: {p['title']['rendered'][:50]} | Media ID: {media_id} | URL: {media_url}")
