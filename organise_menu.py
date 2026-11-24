"""
Rebuild the primary header menu into an SEO-sensible hierarchy.

WHY THIS EXISTS
---------------
The header grew one flat item at a time and ended up as nine sibling links,
three of which are calculators. That spends a third of the site's most valuable
internal links on tools that earn no job traffic, while the company categories
that do earn it — amazon-jobs, tcs-jobs, google-jobs, infosys-jobs — are not
linked from the nav at all.

Three specific problems this fixes:

1. Emoji sit inside the anchor text ("\N{HOUSE BUILDING} Home"). Anchor text is a
   ranking signal on the site's most-crawled links; a decorative glyph inside it
   is noise, and it can render badly in Google sitelinks. Icons belong in CSS.
2. The menu is flat, so it communicates no parent/child structure. Grouping the
   eight role categories under one "Tech Jobs" parent is what tells a crawler
   the site is organised by role.
3. Ordering reflects build order, not demand. Remote (53 posts) sat level with
   Bangalore (21) as the only city, while Hyderabad had no link at all.

TARGET_MENU below is the whole specification; everything else is plumbing.

SAFETY
------
Dry run by default. Nothing is written unless --apply is passed, and even then
the existing menu is dumped to stdout first so the previous state can be
rebuilt by hand if needed. The script only ever touches menu items and the two
hub pages it creates; it never edits posts, categories or job listings.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from techjobs360_pipeline import WP_URL, log, wp_headers

MENU_LOCATION = os.getenv("TECHJOBS_MENU_LOCATION", "primary")

# Hub pages the menu needs as parents. A dropdown parent that links nowhere is a
# dead end for a crawler and ranks for nothing itself, so each gets a real
# landing page with enough copy to stand on its own.
HUB_PAGES = {
    "jobs-by-city": {
        "title": "Tech Jobs by City in India",
        "content": (
            "<p>Browse current software and IT openings by the city you want to work in. "
            "India's technology hiring is concentrated in a handful of metros, and each "
            "has a different mix: Bengaluru is dominated by product companies and "
            "engineering centres, Hyderabad by large cloud and enterprise campuses, "
            "Pune and Chennai by services and platform engineering, and Delhi NCR by "
            "consulting and fintech.</p>"
            "<p>Every listing on this site links directly to the employer's own "
            "application page. We do not run an intermediate application form, and we "
            "do not publish a salary range unless the employer stated one, so what you "
            "see on a listing is what the company actually published.</p>"
            "<p>Pick a city below to see roles currently open there. Listings are "
            "refreshed daily from company career sites, and roles that close are "
            "retired rather than left up.</p>"
        ),
    },
    "salary-tools": {
        "title": "Salary Calculators and Career Tools",
        "content": (
            "<p>Free tools for working out what an offer is actually worth in India, and "
            "for getting your application past the first filter.</p>"
            "<p>The <strong>in-hand salary calculator</strong> converts a CTC figure into "
            "monthly take-home under the current financial year's tax slabs, accounting "
            "for the standard deduction, EPF and professional tax. The <strong>CTC hike "
            "calculator</strong> compares a new offer against your current package in "
            "real terms, including the portion of CTC that is variable pay or stock "
            "rather than guaranteed cash. The <strong>ATS CV builder</strong> produces a "
            "resume in a layout applicant tracking systems can parse, which is where a "
            "large share of applications are silently rejected.</p>"
            "<p>All three run in your browser. Nothing you enter is stored or sent to "
            "us.</p>"
        ),
    },
}

# The menu, top level down. `url` is either a category slug (resolved to its
# archive link), a hub page key, or a literal path.
#
# Order is by search demand and content depth, not by when each section was
# built: role categories first, then the location and employer cuts that carry
# the highest-volume Indian queries, and tools last.
TARGET_MENU = [
    {"title": "Tech Jobs", "cat": "software-engineering", "children": [
        {"title": "Software Engineering Jobs", "cat": "software-engineering"},
        {"title": "Data Science & AI Jobs", "cat": "data-science-ai"},
        {"title": "Backend Developer Jobs", "cat": "backend-developer"},
        {"title": "Full Stack Developer Jobs", "cat": "full-stack-developer"},
        {"title": "Cloud & DevOps Jobs", "cat": "cloud-devops"},
        {"title": "Frontend Developer Jobs", "cat": "frontend-developer"},
        {"title": "QA & Automation Jobs", "cat": "qa-automation-testing"},
        {"title": "Android & Mobile Jobs", "cat": "android-mobile-developer"},
    ]},
    {"title": "Remote Jobs", "cat": "remote-tech-jobs", "children": [
        {"title": "Remote Tech Jobs (India)", "cat": "remote-tech-jobs"},
        {"title": "Worldwide Remote Jobs", "cat": "worldwide-remote-jobs"},
    ]},
    {"title": "MNC Jobs", "cat": "mnc-tech-jobs", "children": [
        {"title": "Amazon Jobs", "cat": "amazon-jobs"},
        {"title": "TCS Jobs", "cat": "tcs-jobs"},
        {"title": "Google Jobs", "cat": "google-jobs"},
        {"title": "Infosys Jobs", "cat": "infosys-jobs"},
        {"title": "Cisco Jobs", "cat": "cisco-jobs"},
        {"title": "Cognizant Jobs", "cat": "cognizant-jobs"},
        {"title": "Oracle Jobs", "cat": "oracle-jobs"},
        {"title": "Off-Campus Drives 2026", "cat": "off-campus-drives-2026"},
    ]},
    {"title": "Jobs by City", "hub": "jobs-by-city", "children": [
        {"title": "Bangalore Tech Jobs", "cat": "bangalore-tech-jobs"},
        {"title": "Hyderabad Tech Jobs", "cat": "hyderabad-tech-jobs"},
    ]},
    {"title": "Salary & Tools", "hub": "salary-tools", "children": [
        {"title": "In-Hand Salary Calculator", "path": "/in-hand-salary-calculator/"},
        {"title": "CTC Hike Calculator", "path": "/tech-salary-calculator/"},
        {"title": "ATS CV Builder", "path": "/cv-builder/"},
        {"title": "Remote Income Calculator", "path": "/remote-income-calculator/"},
        {"title": "Notice Period Calculator", "path": "/notice-period-calculator/"},
        {"title": "Gratuity Calculator", "path": "/gratuity-calculator/"},
    ]},
    {"title": "Career Guide", "cat": "career-guide"},
]


def _req(method, path, payload=None):
    url = f"{WP_URL}/wp-json{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=45) as res:
        body = res.read()
    return json.loads(body) if body else None


def _get_all(path):
    """Paginate a collection endpoint."""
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


def load_categories():
    """slug -> (id, link, count) for every post category."""
    cats = _get_all("/wp/v2/categories")
    return {c["slug"]: (c["id"], c["link"], c["count"]) for c in cats}


def find_menu():
    """The menu assigned to MENU_LOCATION, else the first menu on the site."""
    menus = _get_all("/wp/v2/menus")
    if not menus:
        raise SystemExit("No menus found. Is the REST menus endpoint available?")
    for m in menus:
        if MENU_LOCATION in (m.get("locations") or []):
            return m
    log(f"No menu assigned to location '{MENU_LOCATION}'; falling back to '{menus[0]['name']}'.")
    return menus[0]


def ensure_hub_page(key, spec, apply_changes):
    """Return the page id for a hub, creating it if absent."""
    found = _req("GET", f"/wp/v2/pages?slug={urllib.parse.quote(key)}&status=publish,draft")
    if found:
        log(f"  hub page '{key}' already exists (id {found[0]['id']}).")
        return found[0]["id"], found[0]["link"]
    if not apply_changes:
        log(f"  [dry run] would create hub page '{key}' — {spec['title']}")
        return None, f"{WP_URL}/{key}/"
    page = _req("POST", "/wp/v2/pages", {
        "title": spec["title"],
        "slug": key,
        "content": spec["content"],
        "status": "publish",
    })
    log(f"  created hub page '{key}' (id {page['id']}).")
    return page["id"], page["link"]


def resolve(node, cats, hubs):
    """Turn one TARGET_MENU node into the fields a menu item needs."""
    if "cat" in node:
        if node["cat"] not in cats:
            return None, f"category '{node['cat']}' does not exist"
        cid, link, count = cats[node["cat"]]
        if count == 0:
            return None, f"category '{node['cat']}' has no posts"
        return {"type": "taxonomy", "object": "category", "object_id": cid, "url": link}, None
    if "hub" in node:
        pid, link = hubs[node["hub"]]
        if pid is None:
            return {"type": "custom", "url": link}, None
        return {"type": "post_type", "object": "page", "object_id": pid, "url": link}, None
    return {"type": "custom", "url": WP_URL.rstrip("/") + node["path"]}, None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true",
                    help="Actually rewrite the menu. Without this, only reports.")
    args = ap.parse_args()

    if not os.getenv("TECHJOBS_WP_APP_PASSWORD"):
        raise SystemExit("TECHJOBS_WP_APP_PASSWORD is not set — cannot authenticate.")

    menu = find_menu()
    log(f"Target menu: '{menu['name']}' (id {menu['id']}), locations={menu.get('locations')}")

    existing = _get_all(f"/wp/v2/menu-items?menus={menu['id']}")
    existing.sort(key=lambda i: (i.get("parent") or 0, i.get("menu_order") or 0))
    log(f"\nCurrent menu — {len(existing)} items (recorded here so it can be rebuilt):")
    for i in existing:
        indent = "    " if i.get("parent") else "  "
        log(f"{indent}[{i['id']}] {i['title']['rendered']!r} -> {i.get('url')}")

    cats = load_categories()
    log(f"\nResolved {len(cats)} post categories.")

    log("\nHub pages:")
    hubs = {k: ensure_hub_page(k, v, args.apply) for k, v in HUB_PAGES.items()}

    # Resolve everything before writing anything, so a bad slug cannot leave the
    # menu half-rebuilt.
    plan, skipped = [], []
    for order, node in enumerate(TARGET_MENU, start=1):
        fields, why = resolve(node, cats, hubs)
        if why:
            skipped.append((node["title"], why))
            continue
        kids = []
        for korder, child in enumerate(node.get("children", []), start=1):
            kfields, kwhy = resolve(child, cats, hubs)
            if kwhy:
                skipped.append((child["title"], kwhy))
                continue
            kids.append((child["title"], kfields, korder))
        plan.append((node["title"], fields, order, kids))

    log("\nPlanned menu:")
    for title, fields, order, kids in plan:
        log(f"  {order}. {title}  ->  {fields['url']}")
        for ktitle, kfields, korder in kids:
            log(f"       {korder}. {ktitle}  ->  {kfields['url']}")
    if skipped:
        log("\nSkipped (nothing to link to):")
        for title, why in skipped:
            log(f"  - {title}: {why}")

    if not args.apply:
        log("\n[DRY RUN] Nothing was changed. Re-run with --apply to rewrite the menu.")
        return

    log("\nDeleting existing menu items...")
    for i in existing:
        try:
            _req("DELETE", f"/wp/v2/menu-items/{i['id']}?force=true")
        except urllib.error.HTTPError as e:
            log(f"  could not delete item {i['id']} (HTTP {e.code}); continuing.")

    log("Creating new menu items...")
    for title, fields, order, kids in plan:
        parent = _req("POST", "/wp/v2/menu-items", dict(
            fields, title=title, menus=menu["id"], menu_order=order, status="publish"))
        log(f"  + {title} (id {parent['id']})")
        for ktitle, kfields, korder in kids:
            _req("POST", "/wp/v2/menu-items", dict(
                kfields, title=ktitle, menus=menu["id"], parent=parent["id"],
                menu_order=korder, status="publish"))
            log(f"      + {ktitle}")

    log("\nDone. Clear the LiteSpeed cache so visitors see the new header.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:400]
        log(f"WordPress returned HTTP {e.code}: {body}")
        sys.exit(1)
