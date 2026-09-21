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

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

# Deactivate Snippet 311 (Typography overwrite) so JobScout theme styles render natively
req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/311",
    data=json.dumps({"active": False}).encode("utf-8"),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req) as resp:
        print("Snippet 311 Deactivated Successfully:", resp.status)
except Exception as e:
    print("Error deactivating 311:", e)
