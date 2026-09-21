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
headers = {"Authorization": f"Basic {creds}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

# Register temporary secure read endpoint in Snippet 314
code = """
add_action('rest_api_init', function() {
    register_rest_route('tj360/v1', '/get-wp-keys', array(
        'methods' => 'GET',
        'permission_callback' => function() { return current_user_can('manage_options'); },
        'callback' => function() {
            return array(
                'key' => get_option('webpushr_private_key'),
                'token' => get_option('webpushr_auth_token')
            );
        }
    ));
});
"""

req_s = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets/314", data=json.dumps({"code": code, "active": True}).encode(), headers=headers, method="POST")
with urllib.request.urlopen(req_s) as resp:
    print("Snippet 314 enabled")

# Fetch keys
req_k = urllib.request.Request(f"{WP_URL}/wp-json/tj360/v1/get-wp-keys", headers=headers)
with urllib.request.urlopen(req_k) as resp:
    keys = json.loads(resp.read().decode())
    key = keys.get('key')
    token = keys.get('token')
    print(f"Retrieved key length: {len(key) if key else 0}, token length: {len(token) if token else 0}")

# Deactivate Snippet 314 immediately
req_d = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets/314", data=json.dumps({"active": False}).encode(), headers=headers, method="POST")
with urllib.request.urlopen(req_d) as resp:
    print("Snippet 314 deactivated")

# Update .env
if key and token:
    env_content = ""
    with open(".env", "r", encoding="utf-8") as f:
        env_content = f.read()
    
    if "WEBPUSHR_KEY" not in env_content:
        with open(".env", "a", encoding="utf-8") as f:
            f.write(f"\nWEBPUSHR_KEY={key}\nWEBPUSHR_AUTH_TOKEN={token}\n")
        print("Keys appended to .env successfully!")
    else:
        print("Keys already present in .env")
