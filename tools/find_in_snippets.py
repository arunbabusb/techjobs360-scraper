"""Read-only: which live snippets mention a pattern, with the matching lines."""
import base64, json, os, re, urllib.request
PATS = [os.getenv("FIND_PAT", r"subscribe-alert|subscribe_alert|register_rest_route|tj360_subscribers|update_option\( *'tj360_(sub|alert)")]
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
sn = json.loads(urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/code-snippets/v1/snippets", headers=H), timeout=90).read())
for x in sn:
    lines = (x.get("code") or "").splitlines()
    hits = [(i + 1, l.strip()[:160]) for i, l in enumerate(lines) if any(re.search(p, l, re.I) for p in PATS)]
    if hits:
        print(f"== #{x['id']} {x.get('name')!r} active={x.get('active')}")
        for i, l in hits[:8]:
            print(f"  {i}: {l}")
