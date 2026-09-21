import os
import json
import base64
import urllib.request

env = {}
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASSWORD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
headers = {
    "Authorization": f"Basic {creds}",
    "User-Agent": "Mozilla/5.0"
}

# 1. Purge via Code Snippet API execution or REST trigger if available
purge_code = r"""
if (function_exists('litespeed_purge_all')) {
    litespeed_purge_all();
}
do_action('litespeed_purge_all');
"""
# Or update Snippet 314 if it exists, or test via an endpoint
req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": purge_code, "active": True}).encode("utf-8"),
    headers={"Authorization": f"Basic {creds}", "Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(req, timeout=10) as res:
        print(f"Snippet 314 Purge execution: {res.status}")
except Exception as e:
    print(f"Snippet 314 purge: {e}")

# Also send purge headers
purge_req = urllib.request.Request(WP_URL, headers={"X-LiteSpeed-Purge": "*", "User-Agent": "Mozilla/5.0"})
try:
    with urllib.request.urlopen(purge_req, timeout=10) as res:
        print(f"Direct LiteSpeed Purge Header: {res.status}")
except Exception as e:
    print(f"Header purge: {e}")
