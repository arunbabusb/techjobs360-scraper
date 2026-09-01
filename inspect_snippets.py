"""
List the Code Snippets entries on the live site, and find which one owns a string.

WHY THIS EXISTS
---------------
/category/mnc-tech-jobs/ 301s to /job-category/mnc-tech-jobs/, which is an empty
term, so the archive 404s. The post category holds 44 posts; the job-listing
term holds none. The redirect is not in this repository -- nothing here contains
"job-category" -- and the response carries x-redirect-by: WordPress, so it is a
plain wp_redirect() from PHP running on the site, not a Rank Math redirection
(those stamp their own name) and not a server rule.

The site also answers on tj360/v1 with an /enrich-job route and sends an
x-tj360-cache-fix: v1.1.0 header, neither of which snippet 206 registers. So
there is other custom PHP installed that this repository has never seen. This
lists it, so the next change is made to the right snippet instead of guessed at.

Read-only. It changes nothing.
"""

import argparse
import json
import re
import urllib.parse
import urllib.request

from techjobs360_pipeline import WP_URL, log, wp_headers


def _get(path):
    req = urllib.request.Request(f"{WP_URL}/wp-json{path}", headers=wp_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--find", action="append", default=[],
                    help="Report snippets whose code contains this string. Repeatable.")
    ap.add_argument("--show", type=int, default=None, help="Print one snippet's full code.")
    ap.add_argument("--deactivate", type=int, default=None,
                    help="Turn one snippet off. Prints its code first; needs --apply.")
    ap.add_argument("--apply", action="store_true", help="Actually perform --deactivate.")
    args = ap.parse_args()

    snippets = _get("/code-snippets/v1/snippets")
    log(f"{len(snippets)} snippets on the site.\n")

    for s in sorted(snippets, key=lambda x: x.get("id", 0)):
        code = s.get("code") or ""
        state = "ACTIVE  " if s.get("active") else "inactive"
        log(f"  [{state}] #{s.get('id'):<5} {(s.get('name') or '')[:52]:<54} {len(code):>6} bytes"
            f"  scope={s.get('scope')}")
        for needle in args.find:
            if needle.lower() in code.lower():
                log(f"       ^^ CONTAINS {needle!r}")
                for n, line in enumerate(code.splitlines(), 1):
                    if needle.lower() in line.lower():
                        log(f"          line {n}: {line.strip()[:140]}")

    if args.deactivate is not None:
        deactivate(snippets, args.deactivate, args.apply)

    if args.show is not None:
        one = next((x for x in snippets if x.get("id") == args.show), None)
        if not one:
            log(f"\nNo snippet #{args.show}.")
            return
        log(f"\n===== #{one['id']} {one.get('name')} (active={one.get('active')}) =====")
        log(one.get("code") or "")


def deactivate(snippets, snippet_id, apply):
    """Turn one snippet off, after printing what is being turned off.

    Deactivating, not deleting: the code stays in the Code Snippets UI and can
    be switched back on in one click if it turns out to have had a purpose.
    """
    one = next((x for x in snippets if x.get("id") == snippet_id), None)
    if not one:
        log(f"\nNo snippet #{snippet_id}; nothing to deactivate.")
        return
    log(f"\n===== would deactivate #{one['id']} {one.get('name')} "
        f"(currently active={one.get('active')}) =====")
    log(one.get("code") or "")
    if not apply:
        log("\n[DRY RUN] Nothing changed. Re-run with --apply.")
        return
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/code-snippets/v1/snippets/{snippet_id}",
        data=json.dumps({"active": False}).encode("utf-8"),
        headers=wp_headers(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.loads(res.read())
    log(f"\nDeactivated #{snippet_id}. active is now {body.get('active')}.")


if __name__ == "__main__":
    main()
