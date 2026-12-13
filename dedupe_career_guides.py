"""
Trash the duplicate copies of the evergreen career guides.

WHY THERE ARE DUPLICATES
------------------------
publish_career_blog() POSTed on a fixed slug on every autopilot pass, twice a
day. WordPress does not overwrite on a slug collision: it keeps the existing
post and suffixes the new one. Each guide reached ten copies in five days, and
every copy was announced to IndexNow and to Telegram.

techjobs360_blog_engine.py now updates the canonical post in place, so no new
copies appear. This clears the ones already published.

WHAT IT WILL AND WILL NOT TOUCH
-------------------------------
Only the slugs named in GUIDES, and within those only posts whose title matches
the canonical's exactly. Nothing is inferred from slug shape.

That restraint is the point. A '-2' suffix does not mean duplicate: this site
publishes 'Technical Support Engineer 1' and 'Technical Support Engineer 2' as
technical-support-engineer-1 and technical-support-engineer-2, which are two
different jobs at the same employer. A rule that grouped on a trailing number
would have deleted a real posting.

The canonical kept is the OLDEST post on the bare slug -- the one the fixed
blog engine now updates, and the one search engines have known longest.

HOW A COPY IS RETIRED
---------------------
By drafting it, not deleting it -- the same way dedupe_job_urls.py retired 59
duplicate job URLs. Snippet 206 carries tj360_redirect_drafted_duplicates(),
which 301s any 404ing "<slug>-<n>" to the un-suffixed slug when that one is
published. So a drafted copy stops being indexed and still sends anyone
holding its link to the surviving guide, instead of to a 404.

That handler only fires on a 404 and only when the bare slug resolves to
something published, so a live post always wins. This is also why
technical-support-engineer-2 is safe: it is published, so it never reaches it.

SAFETY
------
Dry run by default. Drafting is reversible from wp-admin -- the post keeps its
content, its ID and its slug.
"""

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request

from techjobs360_pipeline import WP_URL, log, wp_headers

# Slugs the blog engine republishes. Anything not listed here is out of scope.
GUIDES = [
    "ultimate-tech-resume-guide-beat-ats-algorithms-2026",
    "in-hand-salary-vs-ctc-breakdown-india-tax-slabs-2026",
    # 14 Dec 2026: the daily article bot posted this twice (curly-apostrophe title mismatch, fixed).
    "system-design-interviews-a-beginner-s-framework-that-works",
]
MAX_SUFFIX = 40

# duplicate post id -> the canonical slug it will 301 to, filled in as families
# are resolved, so the log says where each retired URL will land.
GUIDES_BASE = {}


def _req(method, path, payload=None):
    req = urllib.request.Request(
        f"{WP_URL}/wp-json{path}",
        data=json.dumps(payload).encode("utf-8") if payload is not None else None,
        headers=wp_headers(),
        method=method,
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def _by_slug(slug):
    found = _req("GET", f"/wp/v2/posts?slug={urllib.parse.quote(slug)}"
                        f"&status=publish&_fields=id,slug,title,date_gmt")
    return found[0] if found else None


def family(base):
    """The canonical post on `base`, and the suffixed copies of it."""
    canonical = _by_slug(base)
    if not canonical:
        log(f"  [SKIP] {base}: no post on the bare slug; nothing to anchor to.")
        return None, []

    title = canonical["title"]["rendered"].strip()
    dupes = []
    for n in range(2, MAX_SUFFIX + 1):
        post = _by_slug(f"{base}-{n}")
        if not post:
            continue
        # The title is the check that this is the same guide and not a distinct
        # post that happens to sit on a suffixed slug.
        if post["title"]["rendered"].strip() != title:
            log(f"  [KEEP] {post['slug']}: different title, not a copy "
                f"({post['title']['rendered'][:48]!r}).")
            continue
        dupes.append(post)
    return canonical, dupes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually draft the copies.")
    args = ap.parse_args()

    planned = []
    for base in GUIDES:
        log(f"\n{base}")
        canonical, dupes = family(base)
        if not canonical:
            continue
        log(f"  [CANONICAL] id={canonical['id']} {canonical['date_gmt'][:16]} /{canonical['slug']}")
        for d in dupes:
            log(f"  [DUPLICATE] id={d['id']} {d['date_gmt'][:16]} /{d['slug']}")
            GUIDES_BASE[d["id"]] = canonical["slug"]
        planned += dupes

    log(f"\n{len(planned)} duplicate posts to draft.")
    if not args.apply:
        log("[DRY RUN] Nothing changed. Re-run with --apply.")
        return

    done = failed = 0
    for post in planned:
        try:
            # Draft, not delete: the slug must keep resolving to a 404 that
            # snippet 206 can redirect, and the post stays recoverable.
            _req("POST", f"/wp/v2/posts/{post['id']}", {"status": "draft"})
            log(f"  drafted {post['id']} /{post['slug']}  -> 301s to /{GUIDES_BASE[post['id']]}/")
            done += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:160]
            log(f"  [FAIL] {post['id']}: HTTP {e.code} {body}")
            failed += 1
        except Exception as e:
            log(f"  [ERR] {post['id']}: {e}")
            failed += 1
    log(f"\nDrafted {done}, failed {failed}.")


if __name__ == "__main__":
    main()
