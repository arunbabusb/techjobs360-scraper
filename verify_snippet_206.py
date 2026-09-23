import os
import sys
import json
import urllib.request
import base64

WP_URL      = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = "***REMOVED***"

creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
headers = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

req = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets/206", headers=headers)
with urllib.request.urlopen(req) as res:
    snippet = json.loads(res.read().decode("utf-8"))

code = snippet.get("code", "")
print("Snippet ID:", snippet.get("id"))
print("Snippet Name:", snippet.get("name"))
print("Snippet Active:", snippet.get("active"))
print("Code Length:", len(code))
print("Has '.entry-content a[href*=\"calculator\"]':", '.entry-content a[href*="calculator"]' in code)
print("Has '.entry-content a[href*=\"cv-builder\"]':", '.entry-content a[href*="cv-builder"]' in code)
print("Has '.entry-content a[style*=\"059669\"]':", '.entry-content a[style*="059669"]' in code)
