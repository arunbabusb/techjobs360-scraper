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

# Dump LiteSpeed options
php_code = r"""
global $wpdb;
$rows = $wpdb->get_results("SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'litespeed%' LIMIT 50");
$res = [];
foreach ($rows as $r) {
    $res[$r->option_name] = $r->option_value;
}
echo json_encode($res);
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

with urllib.request.urlopen(req) as r:
    print(f"Update snippet 314: {r.status}")

# Trigger snippet 314 execution by visiting a page or REST
test_req = urllib.request.Request(f"{WP_URL}/wp-json/tj360/v1/enrich-job", headers=headers)
# Or let's see how snippet 314 can be executed or read
