"""Make sure the /jobs/ page actually renders the job listing.

The page body was found empty (no [jobs] shortcode), so /jobs/ showed a header
and search box with no jobs, and push alerts landing there looked broken.
Idempotent: only writes when the shortcode is missing.
"""
import base64
import json
import os
import urllib.request

WP_URL = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").strip().rstrip("/")
USER = os.getenv("TECHJOBS_WP_USERNAME", "").strip()
PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "").strip()
SHORTCODE = '[jobs per_page="25" orderby="date" order="DESC" show_filters="true" show_pagination="true"]'


def call(path, data=None, method="GET"):
    creds = base64.b64encode(f"{USER}:{PASS}".encode()).decode()
    req = urllib.request.Request(
        f"{WP_URL}/?rest_route={path}",
        data=json.dumps(data).encode() if data is not None else None,
        method=method,
        headers={"Authorization": f"Basic {creds}", "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0 (TechJobs360-JobsPageGuard)"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def main():
    if not (USER and PASS):
        print("WP credentials missing; skipping.")
        return
    pages = call("/wp/v2/pages&slug=jobs&context=edit&_fields=id,content")
    if not pages:
        print("No page with slug 'jobs' found.")
        return
    page = pages[0]
    raw = page["content"].get("raw", "")
    if "[jobs" in raw:
        print("/jobs/ already has the listing shortcode.")
        return
    call(f"/wp/v2/pages/{page['id']}", {"content": raw + "\n\n" + SHORTCODE}, "POST")
    print(f"Added listing shortcode to /jobs/ (page {page['id']}).")


if __name__ == "__main__":
    main()
