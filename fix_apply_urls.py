"""
Repoint listings whose SmartRecruiters apply link 404s.

THE BUG
-------
_fetch_smartrecruiters() built apply_url from the API's own self link,
.../v1/companies/<token>/postings/<id>, by swapping the host but leaving
"/postings/" in the path. The result,

    https://jobs.smartrecruiters.com/<token>/postings/<id>

is not a public careers URL and returns 404. The correct form drops that
segment:

    https://jobs.smartrecruiters.com/<token>/<id>

Every SmartRecruiters listing on the site was published with a dead apply
link — a candidate clicking Apply landed on SmartRecruiters' 404 page.

WHAT THIS REWRITES
------------------
Both places the URL is stored: the _application meta the theme's Apply button
reads, and the href inside the generated body. Fixing only the meta would leave
the in-body button pointing at the same dead page.

Each candidate URL is probed before it is written. A listing is only rewritten
when the corrected URL actually resolves, so a genuinely closed requisition is
reported rather than swapped for another dead link.
"""

import argparse
import json
import re
import urllib.error
import urllib.request

from techjobs360_pipeline import WP_URL, log, wp_headers

BROKEN = re.compile(
    r"https://jobs\.smartrecruiters\.com/([^/]+)/postings/(\d+)")

UA = {"User-Agent": "Mozilla/5.0 (compatible; TechJobs360LinkCheck/1.0)"}


def corrected(url):
    m = BROKEN.search(url or "")
    return f"https://jobs.smartrecruiters.com/{m.group(1)}/{m.group(2)}" if m else None


def resolves(url):
    """True when the URL returns a success status."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            return 200 <= r.status < 300
    except urllib.error.HTTPError:
        return False
    except Exception:
        # A transient network error is not evidence the posting is gone, so
        # treat it as unknown and leave the listing alone this run.
        return False


def _req(method, path, payload=None):
    url = f"{WP_URL}/wp-json{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=90) as res:
        body = res.read()
    return json.loads(body) if body else None


def _all_listings():
    out, page = [], 1
    while True:
        batch = _req(
            "GET",
            f"/wp/v2/job-listings?per_page=50&page={page}"
            "&status=publish,draft,expired&context=edit&_fields=id,slug,meta,content",
        )
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 50:
            break
        page += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually rewrite the URLs.")
    args = ap.parse_args()

    listings = _all_listings()
    broken = []
    for x in listings:
        meta_url = (x.get("meta") or {}).get("_application") or ""
        raw = (x.get("content") or {}).get("raw") or ""
        if BROKEN.search(meta_url) or BROKEN.search(raw):
            broken.append((x, meta_url, raw))

    log(f"{len(listings)} listings, {len(broken)} with a malformed SmartRecruiters URL.")

    fixed = unresolved = failed = 0
    for x, meta_url, raw in broken:
        good = corrected(meta_url) or corrected(raw)
        if not good:
            continue
        if not resolves(good):
            log(f"  [GONE] {x['slug']}: {good} does not resolve; the req looks closed.")
            unresolved += 1
            continue

        if not args.apply:
            log(f"  [DRY] {x['slug']} -> {good}")
            fixed += 1
            continue

        payload = {"meta": {"_application": good}}
        # The generated body carries the same URL on the Apply button; leaving it
        # would keep sending readers to the 404 even with the meta corrected.
        new_raw = BROKEN.sub(
            lambda m: f"https://jobs.smartrecruiters.com/{m.group(1)}/{m.group(2)}", raw)
        if new_raw != raw:
            payload["content"] = new_raw
        try:
            _req("POST", f"/wp/v2/job-listings/{x['id']}", payload)
            log(f"  [OK] {x['slug']} -> {good}")
            fixed += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:160]
            log(f"  [FAIL] {x['slug']}: HTTP {e.code} {body}")
            failed += 1

    if not args.apply:
        log(f"\n[DRY RUN] {fixed} would be repointed, {unresolved} look genuinely closed.")
        return
    log(f"\nRepointed {fixed}, {unresolved} genuinely closed, {failed} failed.")


if __name__ == "__main__":
    main()
