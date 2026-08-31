"""
Repair job listings whose body opens with raw CSS as visible text.

Listings published before the inlining fix carry a <style> block that WP Job
Manager's wp_kses_post() pass strips at render time, keeping the CSS as body
copy. This rewrites each affected listing's stored content through
listing_styles.inline(), which removes the stylesheet and carries the same
design as per-element style attributes.

Dry run by default. Only listings that still need it are rewritten, so the
script is safe to re-run and does nothing on a second pass.
"""

import argparse
import json
import urllib.error
import urllib.request

import listing_styles
from techjobs360_pipeline import WP_URL, log, wp_headers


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
            "&status=publish,draft,expired&context=edit&_fields=id,slug,content",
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
    ap.add_argument("--apply", action="store_true", help="Actually rewrite the bodies.")
    ap.add_argument("--limit", type=int, default=None, help="Cap listings rewritten.")
    args = ap.parse_args()

    listings = _all_listings()
    # context=edit returns the stored body under 'raw'; that is what must be
    # rewritten. 'rendered' has already been through the filters that mangle it.
    affected = []
    for x in listings:
        raw = (x.get("content") or {}).get("raw") or ""
        if listing_styles.needs_fix(raw):
            affected.append((x, raw))

    log(f"{len(listings)} listings, {len(affected)} carrying a stylesheet.")
    if args.limit:
        affected = affected[:args.limit]

    if not args.apply:
        for x, raw in affected[:5]:
            fixed = listing_styles.inline(raw)
            log(f"  {x['slug']}: {len(raw)} -> {len(fixed)} chars")
        if len(affected) > 5:
            log(f"  ... and {len(affected) - 5} more")
        log("\n[DRY RUN] Nothing changed. Re-run with --apply.")
        return

    done = failed = 0
    for x, raw in affected:
        fixed = listing_styles.inline(raw)
        if listing_styles.needs_fix(fixed):
            # Refuse to write a body that is still broken rather than logging a
            # success that is not one.
            log(f"  [SKIP] {x['slug']}: still carries CSS after inlining.")
            failed += 1
            continue
        try:
            _req("POST", f"/wp/v2/job-listings/{x['id']}", {"content": fixed})
            done += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:160]
            log(f"  [FAIL] {x['slug']}: HTTP {e.code} {body}")
            failed += 1

    log(f"\nRepaired {done}, failed {failed}.")


if __name__ == "__main__":
    main()
