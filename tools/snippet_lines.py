"""Read-only: print a line range of one snippet. Env SNIP_ID, SNIP_FROM, SNIP_TO."""
import base64, json, os, urllib.request
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
sid, a, b = os.getenv("SNIP_ID", "206"), int(os.getenv("SNIP_FROM", "1500")), int(os.getenv("SNIP_TO", "1545"))
x = json.loads(urllib.request.urlopen(urllib.request.Request(f"{WP}/wp-json/code-snippets/v1/snippets/{sid}", headers=H), timeout=90).read())
for i, l in enumerate((x.get("code") or "").splitlines()[a - 1:b], a):
    print(f"L{i}: {l.rstrip()[:200]}")
