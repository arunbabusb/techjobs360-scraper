"""Set the WordPress tagline (shown under the logo). Prints the old one so it can be put back."""
import base64, json, os, sys, urllib.request
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(),
     "User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}
NEW = "Worldwide Tech Career Hub"
old = json.loads(urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/wp/v2/settings", headers=H), timeout=60).read()).get("description")
print("old tagline:", repr(old))
if old == NEW:
    print("already set"); sys.exit(0)
req = urllib.request.Request(WP + "/?rest_route=/wp/v2/settings", data=json.dumps({"description": NEW}).encode(), headers=H, method="POST")
print("new tagline:", json.loads(urllib.request.urlopen(req, timeout=60).read()).get("description"))
