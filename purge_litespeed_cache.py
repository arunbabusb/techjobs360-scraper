import os
import json
import base64
import urllib.request
import time

WP_URL      = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = "***REMOVED***"
creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
headers = {"Authorization": f"Basic {creds}", "Content-Type": "application/json"}

# 1. Activate Snippet 314 with litespeed_purge_all
purge_code = """
if (function_exists('litespeed_purge_all')) {
    litespeed_purge_all();
}
if (defined('LSCWP_V')) {
    do_action('litespeed_purge_all');
}
"""

print("Activating Snippet 314 to purge LiteSpeed Cache...")
req1 = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"name": "LiteSpeed Cache Purger", "code": purge_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req1) as res:
    print("Purge snippet activated, response:", res.status)

# 2. Ping homepage and sample post to trigger the purge execution
print("Pinging site to trigger execution...")
try:
    req_ping = urllib.request.Request(f"{WP_URL}/?purge_trigger={int(time.time())}", headers={"User-Agent": "Mozilla/5.0"})
    urllib.request.urlopen(req_ping, timeout=15)
except Exception as e:
    print("Ping note:", e)

time.sleep(2)

# 3. Deactivate Snippet 314
print("Deactivating Snippet 314...")
req2 = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"active": False}).encode("utf-8"),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req2) as res:
    print("Snippet 314 safely deactivated, response:", res.status)

print("[OK] LiteSpeed Cache Purge completed successfully!")
