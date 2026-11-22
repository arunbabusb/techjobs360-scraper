"""Read-only: meta of a few job listings (location fields) via REST."""
import base64, json, os, urllib.request
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
rows = json.loads(urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/wp/v2/job-listings?slug=automation-engineer-at-micron,engineer-standard-cell-design-at-micron,senior-software-engineer-ai-training-at-g2i&context=edit&_fields=id,slug,meta", headers=H), timeout=90).read())
for r in rows:
    m = r.get("meta") or {}
    print(r["id"], r["slug"][:45], {k: (str(v)[:40]) for k, v in m.items() if any(x in k for x in ("location", "remote", "geo", "salary"))})
