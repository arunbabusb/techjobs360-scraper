import os
import json
import base64
import urllib.request
import re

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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

print("=== 1. Active Theme & WordPress Information ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/themes?status=active", headers=headers)
    with urllib.request.urlopen(req) as resp:
        themes = json.loads(resp.read().decode())
        for t in themes:
            print(f"Theme Name: {t.get('name')}")
            print(f"Theme Version: {t.get('version')}")
            print(f"Theme Author: {t.get('author')}")
            print(f"Stylesheet: {t.get('stylesheet')}")
            print(f"Template: {t.get('template')}")
except Exception as e:
    print("Themes API:", e)

print("\n=== 2. Inspecting Code Snippets impacting Design/Layout ===")
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=headers)
    with urllib.request.urlopen(req) as resp:
        snippets = json.loads(resp.read().decode())
        for s in snippets:
            if s.get("active"):
                print(f"Snippet [{s.get('id')}]: {s.get('name')}")
except Exception as e:
    print("Snippets API:", e)
