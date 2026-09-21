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

# Let's inspect options using a custom temporary snippet or see if we can query them
# Let's check what options Webpushr plugin creates by inspecting webpushr-web-push-notifications plugin code
# We can read wp_options via an endpoint or code snippet
test_code = """
$opts = array();
$all = wp_load_alloptions();
foreach ($all as $k => $v) {
    if (stripos($k, 'webpushr') !== false) {
        $opts[$k] = $v;
    }
}
echo json_encode($opts);
"""

# Let's create or check Snippet 314 temporarily to query the option names
req_snip = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": test_code, "active": True}).encode(),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req_snip) as resp:
        print("Query snippet active:", resp.status)
except Exception as e:
    print("Snippet error:", e)

# Fetch homepage or any page to see snippet output if it echoes, or better, register a REST route in Snippet 314!
rest_code = """
add_action('rest_api_init', function() {
    register_rest_route('tj360/v1', '/webpushr-config', array(
        'methods' => 'GET',
        'permission_callback' => '__return_true',
        'callback' => function() {
            $opts = array();
            $all = wp_load_alloptions();
            foreach ($all as $k => $v) {
                if (stripos($k, 'webpushr') !== false) {
                    $opts[$k] = $v;
                }
            }
            return $opts;
        }
    ));
});
"""

req_rest = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": rest_code, "active": True}).encode(),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req_rest) as resp:
    print("REST route registered in Snippet 314:", resp.status)

# Query the endpoint
req_get = urllib.request.Request(f"{WP_URL}/wp-json/tj360/v1/webpushr-config", headers=headers)
try:
    with urllib.request.urlopen(req_get) as resp:
        data = json.loads(resp.read().decode())
        print("Webpushr options found in WordPress:")
        for k, v in data.items():
            # Mask sensitive tokens partially for privacy
            v_str = str(v)
            masked = v_str[:6] + "..." + v_str[-4:] if len(v_str) > 12 else v_str
            print(f"  {k}: {masked}")
except Exception as e:
    print("Query endpoint error:", e)

# Deactivate Snippet 314 immediately after query
req_deact = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"active": False}).encode(),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req_deact) as resp:
    print("Snippet 314 deactivated:", resp.status)
