"""Read-only: show where snippets emit JobPosting, with the lines around it."""
import base64, json, os, re, urllib.request
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
sn = json.loads(urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/code-snippets/v1/snippets", headers=H), timeout=90).read())
for x in sn:
    code = x.get("code") or ""
    if "JobPosting" in code or "job_schema" in code:
        print(f"== #{x['id']} {x.get('name')!r} active={x.get('active')} len={len(code)} modified={x.get('modified')}")
        lines = code.splitlines()
        for i, l in enumerate(lines):
            if re.search(r"JobPosting|\$job_schema|application/ld\+json|wpjm_get_job_listing_structured_data|output_structured_data", l):
                print(f"  {i+1}: {l.strip()[:150]}")
