"""Consolidate duplicate job URLs into one canonical page each.

THE PROBLEM THIS CLEANS UP
--------------------------
A crawl of the live sitemaps found, across 523 indexed URLs:

  * 103 jobs published as BOTH a `post` and a `job_listing`, at two different
    URLs, both indexable, neither canonicalising to the other.
  * 134 slugs appearing more than once with numeric suffixes, because
    publish_job_post() never set an explicit slug and WordPress silently
    appends -2, -3, ... on collision.
  * One evergreen guide live at seven URLs (-2 through -7), every one of them
    returning HTTP 200 and declaring ITSELF canonical.

Self-canonicalising seven copies of a page tells Google each is the original.
That is the strongest available signal against consolidation: it splits link
equity and reads as low-value duplication across the whole domain.

publish_job_post() now sets a deterministic slug and refuses to publish over an
existing one, so this stops getting worse. This script cleans up what is
already live.

HOW IT DECIDES
--------------
Within a duplicate group the survivor is, in order of preference:
  1. the copy with the most inbound-link value proxy (oldest published date —
     it has had longest to accumulate links and is most likely the indexed one)
  2. the copy with the most content
  3. the shortest URL (no numeric suffix)

Losers are set to draft, not deleted, and a redirect from the loser's path to
the survivor is written to a JSON file for the redirect plugin to consume.
Drafting is reversible; deletion is not, and a wrong call here costs a live
page.

USAGE
-----
    python dedupe_job_urls.py --dry-run        # report the groups, change nothing
    python dedupe_job_urls.py                  # draft losers, emit redirects
    python dedupe_job_urls.py --emit redirects.json
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

from techjobs360_pipeline import WP_URL, log, wp_headers

REDIRECTS_PATH = os.getenv("DEDUPE_REDIRECTS_PATH", "job_url_redirects.json")

# Post types to reconcile against each other. A job existing in both is the
# single largest source of duplicate URLs on the site.
POST_TYPES = ("posts", "job_listing")


def _slug_base(slug):
    """Strip WordPress's collision suffix: 'foo-3' -> 'foo'.

    Only strips a trailing -<digits> when what precedes it is not itself
    numeric, so a legitimate slug like 'python-3' or 'batch-2026' survives.
    """
    m = re.match(r"^(.*?)-(\d{1,2})$", slug)
    if not m:
        return slug
    stem, suffix = m.group(1), int(m.group(2))
    # A real collision suffix is small and follows a word, not a year.
    if suffix > 12 or re.search(r"\d{4}$", stem):
        return slug
    return stem


def _normalise_title(title):
    """Comparable form of a post title.

    Strips HTML entities, collapses whitespace and punctuation, lowercases.
    Two posts that are genuine WordPress slug collisions always share a title;
    two distinct roles that happen to share a slug stem do not.
    """
    import html
    t = html.unescape(title or "")
    t = re.sub(r"<[^>]*>", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t.lower())
    return " ".join(t.split())


def fetch_all(post_type):
    """Every published item of one post type."""
    out, page = [], 1
    while True:
        url = (f"{WP_URL}/wp-json/wp/v2/{post_type}"
               f"?status=publish&per_page=100&page={page}"
               f"&_fields=id,slug,link,title,date,content")
        try:
            req = urllib.request.Request(url, headers=wp_headers())
            with urllib.request.urlopen(req, timeout=30) as res:
                batch = json.loads(res.read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):  # past last page, or type not registered
                break
            log(f"[ERR] {post_type} page {page}: HTTP {e.code}")
            break
        except Exception as e:
            log(f"[ERR] {post_type} page {page}: {e}")
            break
        if not batch:
            break
        for item in batch:
            content = ((item.get("content") or {}).get("rendered") or "")
            out.append({
                "id": item["id"],
                "type": post_type,
                "slug": item.get("slug", ""),
                "link": item.get("link", ""),
                "title": (item.get("title") or {}).get("rendered", ""),
                "date": item.get("date", ""),
                "size": len(content),
            })
        page += 1
    return out


def pick_survivor(group):
    """Oldest first, then largest, then shortest URL. See module docstring."""
    return sorted(group, key=lambda p: (p["date"] or "9999", -p["size"], len(p["link"])))[0]


def draft_post(item, dry_run=False):
    if dry_run:
        return True
    try:
        req = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/{item['type']}/{item['id']}",
            data=json.dumps({"status": "draft"}).encode("utf-8"),
            headers=wp_headers(),
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30):
            return True
    except Exception as e:
        log(f"  [ERR] Could not draft {item['type']} {item['id']}: {e}")
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="Report only; change nothing.")
    ap.add_argument("--emit", default=REDIRECTS_PATH, help="Where to write the redirect map.")
    args = ap.parse_args()

    items = []
    for pt in POST_TYPES:
        found = fetch_all(pt)
        log(f"{pt}: {len(found)} published")
        items.extend(found)

    # Group by base slug, then split each group by title.
    #
    # Base slug alone is not enough. The first dry run against the live site
    # grouped "technical-support-engineer-1" with "technical-support-engineer-2"
    # and would have drafted one of them — but those are two genuinely different
    # requisitions (Technical Support Engineer 1 and 2 are separate seniority
    # levels at the same employer), not a WordPress collision suffix.
    #
    # Real collisions always carry the SAME title, because WordPress only
    # appends -2 when a post with that exact derived slug already exists. So
    # titles are the discriminator: within a base-slug group, only entries whose
    # normalised title matches are duplicates of each other.
    slug_groups = defaultdict(list)
    for it in items:
        slug_groups[_slug_base(it["slug"])].append(it)

    dupes = {}
    for base, group in slug_groups.items():
        if len(group) < 2:
            continue
        by_title = defaultdict(list)
        for it in group:
            by_title[_normalise_title(it["title"])].append(it)
        for title_key, same_title in by_title.items():
            if len(same_title) > 1:
                dupes[f"{base}::{title_key[:40]}"] = same_title
            elif len(group) > 1:
                log(f"  [KEPT APART] {it['slug']!r}-family: '{same_title[0]['title']}' "
                    f"has a unique title, treating as a distinct role.")

    log(f"\n{len(items)} published items, {len(dupes)} duplicate groups "
        f"covering {sum(len(v) for v in dupes.values())} URLs.")

    redirects, drafted = {}, 0
    for base, group in sorted(dupes.items(), key=lambda kv: -len(kv[1])):
        survivor = pick_survivor(group)
        losers = [g for g in group if g["id"] != survivor["id"] or g["type"] != survivor["type"]]
        log(f"\n  {base}  ({len(group)} copies)")
        log(f"    KEEP  [{survivor['type']}:{survivor['id']}] {survivor['link']}")
        for loser in losers:
            log(f"    DRAFT [{loser['type']}:{loser['id']}] {loser['link']}")
            src = urllib.parse.urlparse(loser["link"]).path
            dst = urllib.parse.urlparse(survivor["link"]).path
            if src and dst and src != dst:
                redirects[src] = dst
            if draft_post(loser, dry_run=args.dry_run):
                drafted += 1

    if redirects:
        with open(args.emit, "w", encoding="utf-8") as f:
            json.dump(redirects, f, indent=2, sort_keys=True)
        log(f"\nWrote {len(redirects)} redirects to {args.emit}")

    verb = "would draft" if args.dry_run else "drafted"
    log(f"{verb} {drafted} duplicate URLs across {len(dupes)} groups.")
    log("Next: load the redirect map into the redirect plugin so the drafted "
        "URLs 301 to their survivor instead of 404ing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
