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

php_test = """
$test_str = "Job \xF0\x9F\x92\xBC Briefcase \xF0\x9F\x9A\x80 Rocket";
$res = preg_replace('/[\\x{1F000}-\\x{1FFFF}]/u', '', $test_str);
$err = preg_last_error();
return "Cleaned: '{$res}', PCRE Error: {$err}";
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": php_test, "active": True}).encode("utf-8"),
    headers={"Authorization": f"Basic {creds}", "Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(req) as res:
        print("Test snippet saved:", res.status)
except Exception as e:
    print("Error:", e)
