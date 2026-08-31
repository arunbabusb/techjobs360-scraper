"""
Repair what the post archives show: category names and card images.

THREE PROBLEMS, ALL VISIBLE ON /category/<slug>/
------------------------------------------------
1. Four category names are double-escaped, so the archive H1 reads
   "Category: Data Science &amp AI". The ampersand was escaped once when the
   term was created and again on the way out, and the trailing semicolon was
   lost in between. Stored names are plain text; WordPress escapes on output,
   so the fix is to store the bare character.

2. Most posts have no featured image, so JobScout falls back to a grey tile
   showing the title's first letter — the plain "T" and "V" squares down the
   archive.

3. The posts that do have one carry a 128x128 company logo with no intermediate
   sizes registered, which the archive card scales up to full width. That is the
   blown-up, soft TATA wordmark: not a big logo, a small one stretched.

2 and 3 have the same fix, a 512x512 monogram at the size the card actually
requests, reusing the tiles already generated for the job listings.

WHERE THE COMPANY COMES FROM
----------------------------
Posts expose no custom meta over REST — nothing in the codebase calls
register_meta(), so _company_name was silently dropped on every write. The
company is therefore parsed from the title, which older posts carry as
"<role> at <company>". Posts whose title has no company are left alone rather
than given a wrong or placeholder tile.
"""

import argparse
import html as html_mod
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import company_logos
from techjobs360_pipeline import WP_URL, log, wp_headers

# Names as they should read. Keyed by slug so a re-run is idempotent and does
# not depend on the current mangled spelling.
CATEGORY_NAMES = {
    "data-science-ai": "Data Science & AI",
    "cloud-devops": "Cloud & DevOps",
    "android-mobile-developer": "Android & Mobile Developer",
    "qa-automation-testing": "QA & Testing",
}

TITLE_COMPANY = re.compile(r"\s+at\s+(.+?)\s*$", re.IGNORECASE)

# Below this, the archive card upscales the image and it goes soft.
MIN_USABLE_PX = 300


def _req(method, path, payload=None):
    url = f"{WP_URL}/wp-json{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=60) as res:
        body = res.read()
    return json.loads(body) if body else None


def _get_all(path):
    out, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = _req("GET", f"{path}{sep}per_page=100&page={page}")
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def fix_categories(apply_changes):
    cats = _get_all("/wp/v2/categories?_fields=id,name,slug")
    by_slug = {c["slug"]: c for c in cats}
    changed = 0
    for slug, want in CATEGORY_NAMES.items():
        c = by_slug.get(slug)
        if not c:
            log(f"  category '{slug}' not found; skipping.")
            continue
        # The stored name is what matters. Compare against it directly: the
        # REST response gives it back escaped, so unescape before deciding.
        current = html_mod.unescape(html_mod.unescape(c["name"]))
        if current == want and "&amp" not in c["name"]:
            continue
        log(f"  {slug}: {c['name']!r} -> {want!r}")
        changed += 1
        if apply_changes:
            _req("POST", f"/wp/v2/categories/{c['id']}", {"name": want})
    log(f"  {changed} category name(s) {'fixed' if apply_changes else 'to fix'}.")


def company_from_title(title):
    t = html_mod.unescape(title or "").strip()
    m = TITLE_COMPANY.search(t)
    if not m:
        return None
    name = m.group(1).strip(" .-–—")
    # "... at a Glance", "... at scale" are prose, not employers.
    if len(name) < 2 or name.lower() in {"a glance", "scale", "work", "home"}:
        return None
    return name


def _media_width(media_id, cache):
    if media_id in cache:
        return cache[media_id]
    try:
        m = _req("GET", f"/wp/v2/media/{media_id}?_fields=media_details")
        w = ((m or {}).get("media_details") or {}).get("width") or 0
    except urllib.error.HTTPError:
        w = 0
    cache[media_id] = w
    return w


def fix_post_images(apply_changes, replace_small, limit):
    posts = _get_all("/wp/v2/posts?_fields=id,title,slug,featured_media")
    widths, logo_cache = {}, {}
    todo, skipped_no_company, kept = [], 0, 0

    for p in posts:
        company = company_from_title(p["title"]["rendered"])
        current = p.get("featured_media") or 0

        if current:
            if not replace_small:
                kept += 1
                continue
            if _media_width(current, widths) >= MIN_USABLE_PX:
                kept += 1
                continue

        if not company:
            skipped_no_company += 1
            continue
        todo.append((p, company, current))

    log(f"  {len(posts)} posts: {len(todo)} to give a tile, {kept} left as they are, "
        f"{skipped_no_company} skipped (no company in the title).")
    if limit:
        todo = todo[:limit]

    if not apply_changes:
        for p, company, cur in todo[:8]:
            why = "upscaled" if cur else "no image"
            log(f"    [DRY] {company_logos.initials(company):>3} {company[:30]:32} "
                f"({why})  {p['slug'][:44]}")
        if len(todo) > 8:
            log(f"    ... and {len(todo) - 8} more")
        return

    done = failed = 0
    for p, company, _cur in todo:
        try:
            media_id = company_logos.upload_logo(company, logo_cache)
            _req("POST", f"/wp/v2/posts/{p['id']}", {"featured_media": media_id})
            done += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:140]
            log(f"    [FAIL] {p['slug']}: HTTP {e.code} {body}")
            failed += 1
    log(f"  Assigned {done} tiles, {failed} failed.")


def report_widgets():
    """Say whether the leftover [tj360_sidebar_filters] text is reachable."""
    try:
        widgets = _req("GET", "/wp/v2/widgets")
    except urllib.error.HTTPError as e:
        log(f"  widgets endpoint returned HTTP {e.code}: the shortcode has to be "
            f"removed by hand in Appearance -> Widgets.")
        return
    hits = [w for w in (widgets or [])
            if "tj360_sidebar_filters" in json.dumps(w.get("instance") or {})]
    log(f"  {len(hits)} widget(s) contain the unregistered shortcode:")
    for w in hits:
        log(f"    id={w.get('id')} sidebar={w.get('sidebar')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually write changes.")
    ap.add_argument("--replace-small", action="store_true",
                    help=f"Also replace featured images narrower than {MIN_USABLE_PX}px, "
                         "which the archive card upscales into a soft, oversized logo.")
    ap.add_argument("--limit", type=int, default=None, help="Cap posts touched.")
    args = ap.parse_args()

    log("Category names:")
    fix_categories(args.apply)
    log("\nPost card images:")
    fix_post_images(args.apply, args.replace_small, args.limit)
    log("\nLeftover sidebar shortcode:")
    report_widgets()

    if not args.apply:
        log("\n[DRY RUN] Nothing changed. Re-run with --apply.")


if __name__ == "__main__":
    main()
