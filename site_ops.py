"""Site health report and small, reversible repairs for techjobs360.com.

WHY THIS EXISTS
---------------
The weekly growth review (and anyone checking the site) needs numbers that only
an authenticated run can see: which plugins and snippets are active, which of
them print JobPosting markup, how many listings are broken. The cloud review
cannot reach the site directly, so this runs in GitHub Actions and commits
stats/site_stats.json for it to read.

TASKS
-----
    python site_ops.py report            # write stats/site_stats.json, change nothing
    python site_ops.py fix-locations     # listings whose location is ':' or empty
    python site_ops.py parent-core       # put discipline categories under Core Engineering
    python site_ops.py single-jobposting # one JobPosting block per job page
    python site_ops.py fix-salary-claims # remove the invented default salary from job pages
    python site_ops.py check-secrets     # which GitHub secrets are set, and do the WordPress ones work
    python site_ops.py find-tag          # which snippet / plugin prints the Google Analytics tag
    python site_ops.py draft-off-topic   # draft non-engineering roles published in the last 3 days
    python site_ops.py stale-imports     # draft recent imports whose employer posted them 45+ days ago
    python site_ops.py push-check        # read-only: which page Webpushr push notifications open, and why
    python site_ops.py push-fix          # the daily job alert opens the first job in it, not /jobs/
    python site_ops.py ads-check         # read-only: does the AdSense code reach visitors (stats/ads_check.json)
    python site_ops.py new-jobs          # read-only: newest 60 listings for the weekly brand post (stats/new_jobs.json)
    python site_ops.py apify-status      # read-only: how the Apify importer reads its token, its recent log (stats/apify_status.json)
    python site_ops.py apify-sync        # copy GitHub secret APIFY_API_KEY into the Apify importer, after Apify accepts it
    python site_ops.py ad-css-fix        # let AdSense size its ad units (4 edits to snippet 206's CSS, backed up first)
    python site_ops.py ad-css-undo       # put snippet 206 back from backups/snippet_206_before_ad_css_fix.php
    python site_ops.py speed-fixes       # snippet "TJ360 - mobile speed": no Font Awesome kit, banner not lazy, job page fits phones
    python site_ops.py speed-fixes-off   # switch that snippet off
    python site_ops.py heading-font      # snippet "TJ360 - heading font fix": headings in the system font, real bold
    python site_ops.py heading-font-off  # switch that snippet off
    add --dry-run to any repair to see what it would do

fix-locations
    A batch of 29 listings published on 2 Oct carries ':' as _job_location,
    which Google rejects (jobLocation is a required JobPosting property). The
    job body has a spec grid with a Location row; that value is used when it is
    a real place, otherwise "India" (every source this site ingests is India or
    India-remote). Only listings whose location is ':' or blank are touched.

parent-core
    Arun decided on 2026-10-18 to keep core engineering roles in their own
    section. The site already has discipline categories (Civil & Structural,
    Electrical & Electronics, Process & Manufacturing, Energy & Renewables) and
    a "Core Engineering" category (403) that only Mechanical sits under. Giving
    the four top-level disciplines parent 403 groups every core role under
    Core Engineering in the /jobs/ category filter without re-tagging a single
    job. Undo: set parent 0.

single-jobposting
    Every job page printed two different JobPosting blocks: snippet 206's in
    the head (has jobLocation, validThrough, applicantLocationRequirements)
    and WP Job Manager core's in the body (no jobLocation, a REQUIRED
    property, because the listings carry no geolocation data). Google: the
    markup "must only be used on pages that contain a single job posting".
    This adds one small Code Snippets entry that turns off WPJM core's block
    with its documented filter, and purges cached job pages once so the change
    reaches visitors. Undo: deactivate the snippet in Code Snippets.

fix-salary-claims
    Until 2026-10-18 the pipeline printed "₹8,00,000 – ₹24,00,000 PA (Market
    Standard CTC)" as the salary of every job whose source gave none, and said
    that band "is highly competitive". Those figures were invented. This
    replaces them on existing posts and listings with "Not disclosed by
    employer" and an honest sentence. Only that exact invented text changes.
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from techjobs360_pipeline import ATS_NON_TECH as OFF_TOPIC_TERMS, WP_URL, log, wp_headers

STATS_PATH = os.getenv("SITE_STATS_PATH", "stats/site_stats.json")
CORE_PARENT = 403
CORE_DISCIPLINES = [812, 779, 810, 791]  # Process & Manufacturing, Electrical & Electronics, Civil & Structural, Energy & Renewables
BAD_LOCATIONS = {"", ":", "-", "n/a", "na"}
SCHEMA_NEEDLES = ["JobPosting", "ld+json", "wpjm_output_job_listing_structured_data", "wpjm_get_job_listing_structured_data"]


def _req(method, path, body=None, timeout=60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"{WP_URL}/wp-json{path}", data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        total = res.headers.get("X-WP-Total")
        return json.loads(res.read() or b"null"), total


def _get_all(path, max_pages=20):
    out = []
    sep = "&" if "?" in path else "?"
    for page in range(1, max_pages + 1):
        try:
            items, _ = _req("GET", f"{path}{sep}per_page=100&page={page}")
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            raise
        if not items:
            break
        out.extend(items)
        if len(items) < 100:
            break
    return out


def _fetch_page(url):
    req = urllib.request.Request(url, headers={"User-Agent": wp_headers()["User-Agent"]})
    with urllib.request.urlopen(req, timeout=45) as res:
        return res.read().decode("utf-8", "replace")


def _jobposting_blocks(page_html):
    blocks = []
    body_at = page_html.find("<body")
    for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page_html, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes if isinstance(nodes, list) else []:
            if isinstance(node, dict) and node.get("@type") == "JobPosting":
                blocks.append({
                    "where": "body" if body_at != -1 and m.start() > body_at else "head",
                    "keys": sorted(node.keys()),
                    "description_chars": len(node.get("description") or ""),
                    "has_validThrough": "validThrough" in node,
                    "has_identifier": "identifier" in node,
                    "has_baseSalary": "baseSalary" in node,
                })
    return blocks


def report(_args):
    now = datetime.now(timezone.utc)
    stats = {"generated_at": now.isoformat(timespec="seconds")}

    _, total_jobs = _req("GET", "/wp/v2/job-listings?per_page=1&_fields=id")
    _, total_posts = _req("GET", "/wp/v2/posts?per_page=1&_fields=id")
    stats["totals"] = {"job_listings": int(total_jobs or 0), "posts": int(total_posts or 0)}

    since = (now - timedelta(days=15)).strftime("%Y-%m-%dT%H:%M:%S")
    recent = _get_all(f"/wp/v2/job-listings?after={since}&_fields=id,date")
    per_day = {}
    for j in recent:
        per_day[j["date"][:10]] = per_day.get(j["date"][:10], 0) + 1
    stats["jobs_per_day"] = dict(sorted(per_day.items()))

    listings = _get_all("/wp/v2/job-listings?_fields=id,meta")
    stats["broken_locations"] = sum(
        1 for j in listings if str((j.get("meta") or {}).get("_job_location") or "").strip().lower() in BAD_LOCATIONS)

    stats["invented_salary_pages"] = {r: _invented_salary_count(r) for r in ("posts", "job-listings")}

    cats = _get_all("/wp/v2/job-categories?_fields=id,name,parent,count")
    stats["core_categories"] = [
        {"id": c["id"], "name": html.unescape(c["name"]), "parent": c["parent"], "count": c["count"]}
        for c in cats if c["id"] == CORE_PARENT or c["id"] in CORE_DISCIPLINES]

    try:
        plugins, _ = _req("GET", "/wp/v2/plugins?_fields=plugin,name,status,version")
        stats["active_plugins"] = sorted(f"{p['name']} {p['version']}" for p in plugins if p.get("status") == "active")
    except urllib.error.HTTPError as e:
        stats["active_plugins"] = f"unavailable (HTTP {e.code})"

    try:
        snippets, _ = _req("GET", "/code-snippets/v1/snippets")
        found = []
        for s in snippets:
            code = s.get("code") or ""
            hits = []
            for n, line in enumerate(code.splitlines(), 1):
                if any(k.lower() in line.lower() for k in SCHEMA_NEEDLES):
                    hits.append(f"{n}: {line.strip()[:140]}")
            if hits:
                found.append({"id": s.get("id"), "name": s.get("name"), "active": bool(s.get("active")), "lines": hits[:12]})
        stats["snippets_touching_jobposting"] = found
        stats["active_snippets"] = sorted(f"#{s.get('id')} {s.get('name')}" for s in snippets if s.get("active"))
    except urllib.error.HTTPError as e:
        stats["snippets_touching_jobposting"] = f"unavailable (HTTP {e.code})"

    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=3&_fields=id,link")
    pages = []
    for j in newest or []:
        try:
            pages.append({"id": j["id"], "jobposting_blocks": _jobposting_blocks(_fetch_page(j["link"]))})
        except Exception as e:  # report, don't fail the whole run
            pages.append({"id": j["id"], "error": str(e)[:120]})
    stats["job_page_schema"] = pages

    for path in ["/", "/jobs/", "/category/mnc-tech-jobs/", "/category/remote-tech-jobs/", "/job-category/core-engineering/", "/sitemap_index.xml"]:
        try:
            req = urllib.request.Request(f"{WP_URL}{path}", headers={"User-Agent": wp_headers()["User-Agent"]})
            with urllib.request.urlopen(req, timeout=45) as res:
                stats.setdefault("page_status", {})[path] = res.status
        except urllib.error.HTTPError as e:
            stats.setdefault("page_status", {})[path] = e.code
        except Exception as e:
            stats.setdefault("page_status", {})[path] = f"error: {str(e)[:60]}"

    os.makedirs(os.path.dirname(STATS_PATH), exist_ok=True)
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    log(f"Wrote {STATS_PATH}: {stats['totals']}, broken locations {stats['broken_locations']}")


def _location_from_content(content_html):
    text = html.unescape(re.sub(r"<[^>]+>", "\n", content_html or ""))
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i, line in enumerate(lines[:-1]):
        if line.lower().rstrip(":") == "location":
            cand = lines[i + 1].strip(" :|-")
            if len(cand) >= 3 and cand.lower() not in BAD_LOCATIONS and not cand.lower().startswith("http"):
                return cand[:120]
    m = re.search(r"Location:\s*([^\n<]{3,120})", text)
    if m and m.group(1).strip(" :|-").lower() not in BAD_LOCATIONS:
        return m.group(1).strip(" :|-")
    return None


def fix_locations(args):
    listings = _get_all("/wp/v2/job-listings?_fields=id,meta,content&context=edit")
    bad = [j for j in listings if str((j.get("meta") or {}).get("_job_location") or "").strip().lower() in BAD_LOCATIONS]
    log(f"{len(bad)} listings with a blank or ':' location.")
    fixed = 0
    for j in bad:
        raw = (j.get("content") or {}).get("raw") or (j.get("content") or {}).get("rendered") or ""
        loc = _location_from_content(raw) or "India"
        log(f"  #{j['id']}: -> {loc}")
        if args.dry_run:
            continue
        _req("POST", f"/wp/v2/job-listings/{j['id']}", {"meta": {"_job_location": loc}})
        fixed += 1
    log(f"{'Would fix' if args.dry_run else 'Fixed'} {len(bad) if args.dry_run else fixed} listings.")


def parent_core(args):
    for term_id in CORE_DISCIPLINES:
        term, _ = _req("GET", f"/wp/v2/job-categories/{term_id}?_fields=id,name,parent")
        name = html.unescape(term["name"])
        if term["parent"] == CORE_PARENT:
            log(f"  {name} ({term_id}) already under Core Engineering.")
            continue
        if term["parent"] not in (0, None):
            log(f"  {name} ({term_id}) has parent {term['parent']}; leaving it alone.")
            continue
        log(f"  {name} ({term_id}): parent 0 -> {CORE_PARENT}{' (dry run)' if args.dry_run else ''}")
        if not args.dry_run:
            _req("POST", f"/wp/v2/job-categories/{term_id}", {"parent": CORE_PARENT})


SINGLE_JOBPOSTING_NAME = "TJ360 - one JobPosting per job page"
SINGLE_JOBPOSTING_CODE = """/**
 * One JobPosting block per job page.
 *
 * Google: JobPosting markup "must only be used on pages that contain a single
 * job posting". Snippet 206 prints the complete block (with jobLocation, which
 * WP Job Manager core omits when a listing has no geolocation data), so WP Job
 * Manager core's own block is turned off here. Added 2026-10-18 by site_ops.py.
 * Undo: deactivate this snippet.
 */
add_filter( 'wpjm_output_job_listing_structured_data', '__return_false' );

// Purge cached job pages once, so visitors and Google get the single block.
add_action( 'init', function () {
    if ( get_option( 'tj360_single_jobposting_purged' ) ) {
        return;
    }
    update_option( 'tj360_single_jobposting_purged', gmdate( 'c' ), false );
    do_action( 'litespeed_purge_posttype', 'job_listing' );
}, 99 );
"""


def single_jobposting(args):
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == SINGLE_JOBPOSTING_NAME), None)
    if existing and existing.get("active") and (existing.get("code") or "").strip() == SINGLE_JOBPOSTING_CODE.strip():
        log(f"Snippet #{existing['id']} already active; nothing to do.")
        return
    if args.dry_run:
        log(f"[DRY RUN] would {'update' if existing else 'create'} and activate '{SINGLE_JOBPOSTING_NAME}'.")
        return
    body = {"name": SINGLE_JOBPOSTING_NAME, "code": SINGLE_JOBPOSTING_CODE, "scope": "global", "active": True,
            "desc": "Turns off WP Job Manager core JobPosting markup so each job page has one block (snippet 206's)."}
    path = f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets"
    saved, _ = _req("POST", path, body)
    log(f"Snippet #{saved.get('id')} saved, active={saved.get('active')}.")
    if not saved.get("active"):
        _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
        log("Activated.")


INVENTED_SALARY = re.compile(r"₹8,00,000 (?:–|&#8211;|&ndash;|-) ₹24,00,000 PA \(Market Standard CTC\)")
INVENTED_SENTENCE = re.compile(
    r"The compensation band \(₹8,00,000 (?:–|&#8211;|&ndash;|-) ₹24,00,000 PA \(Market Standard CTC\)\) is highly "
    r"competitive for the .{0,120}? technology corridor, providing strong financial upside through annual "
    r"appraisals, bonuses, and skill acquisition\.", re.S)
HONEST_SENTENCE = ("The employer has not published a salary for this role, so confirm the CTC with the "
                   "recruiter before you accept an offer.")
NOT_DISCLOSED = "Not disclosed by employer"


def _invented_salary_count(route):
    """Pages whose content still carries the invented default salary (exact text).

    WordPress search matches the three words anywhere on the page, so it is
    only a pre-filter; the regex decides.
    """
    items = _get_all(f"/wp/v2/{route}?search=Market%20Standard%20CTC&_fields=id,content&context=edit")
    return sum(1 for it in items if INVENTED_SALARY.search((it.get("content") or {}).get("raw") or ""))


def fix_salary_claims(args):
    import time
    for route in ("posts", "job-listings"):
        items = _get_all(f"/wp/v2/{route}?search=Market%20Standard%20CTC&_fields=id,content&context=edit")
        changed = 0
        for it in items:
            raw = (it.get("content") or {}).get("raw") or ""
            new = INVENTED_SENTENCE.sub(HONEST_SENTENCE, raw)
            new = INVENTED_SALARY.sub(NOT_DISCLOSED, new)
            if new == raw:
                continue
            changed += 1
            if args.dry_run:
                continue
            try:
                _req("POST", f"/wp/v2/{route}/{it['id']}", {"content": new}, timeout=90)
            except Exception as e:
                log(f"  [ERR] {route} #{it['id']}: {e}")
            time.sleep(0.5)
        log(f"{route}: {len(items)} matched the search, {'would change' if args.dry_run else 'changed'} {changed}.")


SECRET_NAMES = ["TECHJOBS_WP_URL", "TECHJOBS_WP_USERNAME", "TECHJOBS_WP_APP_PASSWORD", 
                "APIFY_API_KEY", "INDEXNOW_KEY", "GEMINI_API_KEY", "GOOGLE_SA_JSON"]


def check_secrets(_args):
    """Report which secrets reach the workflow (never their values) and test the WordPress ones alone.

    Reads the environment directly, NOT techjobs360_pipeline's values, which
    fall back to credentials written in the code. This is the check that has to
    pass before those fallbacks are removed.
    """
    import base64
    present = {n: bool(os.getenv(n, "").strip()) for n in SECRET_NAMES}
    result = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "present": present}
    url = os.getenv("TECHJOBS_WP_URL", "").strip().rstrip("/")
    user = os.getenv("TECHJOBS_WP_USERNAME", "").strip()
    pw = os.getenv("TECHJOBS_WP_APP_PASSWORD", "").strip()
    if url and user and pw:
        auth = base64.b64encode(f"{user}:{pw}".encode()).decode()
        req = urllib.request.Request(f"{url}/wp-json/wp/v2/users/me?context=edit&_fields=roles",
                                     headers={"Authorization": f"Basic {auth}", "User-Agent": wp_headers()["User-Agent"]})
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                roles = json.loads(res.read()).get("roles", [])
                result["wordpress_auth"] = "ok" if roles else "ok (no roles returned)"
                result["wordpress_roles"] = roles
        except urllib.error.HTTPError as e:
            result["wordpress_auth"] = f"failed (HTTP {e.code})"
        except Exception as e:
            result["wordpress_auth"] = f"failed ({type(e).__name__})"
    else:
        result["wordpress_auth"] = "not tested: URL, username or app password secret missing"
    path = os.path.join(os.path.dirname(STATS_PATH), "secrets_check.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    log(f"Wrote {path}: wordpress_auth={result['wordpress_auth']}, "
        f"missing={[n for n, ok in present.items() if not ok]}")


ANALYTICS_NEEDLES = ["gtag", "googletagmanager", "G-9MJ0ER1DPK", "G-2R8EWSYTRV", "google_gtagjs", "analytics"]


def find_tag(_args):
    """Where the site's Google Analytics tag comes from: snippets, plugins and theme settings (names only)."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    out["snippets"] = []
    for sn in snippets:
        code = sn.get("code") or ""
        hits = [f"{n}: {line.strip()[:140]}" for n, line in enumerate(code.splitlines(), 1)
                if any(k.lower() in line.lower() for k in ANALYTICS_NEEDLES)]
        if hits:
            out["snippets"].append({"id": sn.get("id"), "name": sn.get("name"), "active": bool(sn.get("active")), "lines": hits[:15]})
    try:
        plugins, _ = _req("GET", "/wp/v2/plugins?_fields=plugin,name,status")
        out["plugins_all"] = sorted(f"{p['name']} [{p['status']}]" for p in plugins)
    except urllib.error.HTTPError as e:
        out["plugins_all"] = f"unavailable (HTTP {e.code})"
    try:  # Rank Math exposes its settings to admins on this route in recent versions
        rm, _ = _req("GET", "/rankmath/v1/getSettings")
        out["rank_math_analytics_keys"] = sorted(k for k in (rm or {}) if "analytic" in k.lower() or "gtag" in k.lower())
    except Exception as e:
        out["rank_math_analytics_keys"] = f"unavailable ({type(e).__name__})"
    # What visitors actually get: every measurement ID in the live HTML, with
    # the tag around it (its id/src says which plugin printed it).
    out["live_pages"] = {}
    for page in ["/", "/jobs/"]:
        url = f"{WP_URL}{page}?tj360nocache={int(datetime.now(timezone.utc).timestamp())}"
        try:
            body = _fetch_page(url)
        except Exception as e:
            out["live_pages"][page] = f"error: {type(e).__name__}"
            continue
        found = {}
        for m in re.finditer(r"\b(G-[A-Z0-9]{6,}|GTM-[A-Z0-9]{4,}|UA-\d+-\d+|ca-pub-\d+)\b", body):
            ctx = body[max(0, m.start() - 220):m.end() + 60].replace("\n", " ")
            found.setdefault(m.group(1), [])
            if len(found[m.group(1)]) < 3:
                found[m.group(1)].append(ctx)
        out["live_pages"][page] = found
    path = os.path.join(os.path.dirname(STATS_PATH), "analytics_tag.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: {len(out['snippets'])} snippets mention analytics")


def diagnose(_args):
    """Read-only: nav menu links that go nowhere, and why job-category pages 404."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        items = _get_all("/wp/v2/menu-items?_fields=id,title,url,menus,parent,status&context=edit")
        menus = {m["id"]: m.get("name") for m in _get_all("/wp/v2/menus?_fields=id,name,locations")}
        out["menu_links_to_hash"] = [
            {"id": i["id"], "title": html.unescape((i.get("title") or {}).get("raw") or (i.get("title") or {}).get("rendered") or ""),
             "url": i.get("url"), "menu": menus.get(i.get("menus")), "parent": i.get("parent")}
            for i in items if (i.get("url") or "").strip() in ("#", "", "http://#", "https://#")]
        out["menus"] = _get_all("/wp/v2/menus?_fields=id,name,locations")
    except urllib.error.HTTPError as e:
        out["menu_links_to_hash"] = f"unavailable (HTTP {e.code})"
    try:
        tax, _ = _req("GET", "/wp/v2/taxonomies/job_listing_category?context=edit")
        out["job_listing_category"] = {k: tax.get(k) for k in ("name", "slug", "rest_base", "visibility", "rewrite", "hierarchical", "types")}
    except urllib.error.HTTPError as e:
        out["job_listing_category"] = f"unavailable (HTTP {e.code})"
    try:
        cat = _get_all("/wp/v2/job-categories?slug=core-engineering&_fields=id,link,count")
        out["core_engineering_term"] = cat
        if cat and cat[0].get("link"):
            try:
                with urllib.request.urlopen(urllib.request.Request(cat[0]["link"] + "?tj360nocache=1",
                        headers={"User-Agent": wp_headers()["User-Agent"]}), timeout=45) as r:
                    out["core_engineering_link_status"] = r.status
            except urllib.error.HTTPError as e:
                out["core_engineering_link_status"] = e.code
    except urllib.error.HTTPError as e:
        out["core_engineering_term"] = f"unavailable (HTTP {e.code})"
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    needles = ("job_listing_category", "job-category", "is_tax", "register_taxonomy_job_listing_category_args", "404")
    out["active_snippets_touching_categories"] = [
        {"id": sn.get("id"), "name": sn.get("name"),
         "lines": [f"{n}: {l.strip()[:140]}" for n, l in enumerate((sn.get("code") or "").splitlines(), 1)
                   if any(k in l for k in needles)][:12]}
        for sn in snippets if sn.get("active") and any(k in (sn.get("code") or "") for k in needles)]
    path = os.path.join(os.path.dirname(STATS_PATH), "diagnose.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}")


PUBLIC_CATEGORIES_NAME = "TJ360 - public job category pages"
PUBLIC_CATEGORIES_CODE = r"""
// Job category archives (e.g. /job-category/core-engineering/) were registered
// as not public, so every category page returned 404. Arun asked on 2026-10-19
// for them to work. Undo: deactivate this snippet.
add_filter( 'register_taxonomy_job_listing_category_args', function ( $args ) {
    $args['public']             = true;
    $args['publicly_queryable'] = true;
    $args['show_in_nav_menus']  = true;
    $args['rewrite']            = array( 'slug' => 'job-category', 'hierarchical' => true, 'with_front' => false );
    return $args;
} );
add_action( 'init', function () {
    if ( get_option( 'tj360_public_categories_flushed' ) ) { return; }
    update_option( 'tj360_public_categories_flushed', gmdate( 'c' ), false );
    flush_rewrite_rules( false );
    do_action( 'litespeed_purge_all' );
}, 99 );
"""


def employer_fixes(args):
    """Post a Job page featured image (it rendered an empty black box), and public job-category pages."""
    import article_cards
    pages = _get_all("/wp/v2/pages?slug=post-a-job&_fields=id,featured_media")
    if pages and not pages[0].get("featured_media") and not args.dry_run:
        png = article_cards.render_card("Post a Job — Hire Top Tech Talent", "For Employers")
        media_id = article_cards.upload(png, "post-a-job-card", "Post a Job — Hire Top Tech Talent", "Post a job on TechJobs360")
        _req("POST", f"/wp/v2/pages/{pages[0]['id']}", {"featured_media": media_id})
        log(f"Page #{pages[0]['id']} featured image -> media #{media_id}.")
    else:
        log(f"Post a Job page: {pages[:1]} (no change).")
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == PUBLIC_CATEGORIES_NAME), None)
    if args.dry_run or (existing and existing.get("active")):
        log(f"Public categories snippet: {'exists' if existing else 'would create'}.")
        return
    body = {"name": PUBLIC_CATEGORIES_NAME, "code": PUBLIC_CATEGORIES_CODE, "scope": "global", "active": True,
            "desc": "Makes job category archive pages public (they returned 404)."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} saved and active.")


STALE_MAX_DAYS = int(os.getenv("TJ360_MAX_JOB_AGE_DAYS", "45"))


def _linkedin_id(text):
    m = re.search(r"linkedin\.com/jobs/view/[^?\s\"']*?(\d{8,})", text or "")
    return m.group(1) if m else None


def stale_imports(args):
    """Draft listings imported in the last 14 days whose employer posting date is over 45 days old.

    The WordPress "TJ360 Apify Importer" plugin asks LinkedIn for jobs from the
    last 24 hours, but the actor ignores that for keyword searches, so openings
    posted months earlier arrive and show as "Posted on <today>". This reads the
    original postedAt from the recent Apify runs and drafts those listings.
    Undo: publish the listing again.
    """
    from techjobs360_pipeline import apify_key
    h = {"Authorization": f"Bearer {apify_key()}"}

    def apify(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
            return json.loads(r.read())

    posted_by_id, posted_by_title = {}, {}
    runs = apify("https://api.apify.com/v2/actor-runs?status=SUCCEEDED&desc=true&limit=20")["data"]["items"]
    for run in runs:
        items = apify(f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items"
                      "?clean=true&fields=title,companyName,link,applyUrl,postedAt&limit=1000")
        for it in items:
            if not it.get("postedAt"):
                continue
            for u in (it.get("link"), it.get("applyUrl")):
                jid = _linkedin_id(u)
                if jid:
                    posted_by_id[jid] = it["postedAt"]
            key = (html.unescape(it.get("title") or "").strip().lower(), (it.get("companyName") or "").strip().lower())
            posted_by_title[key] = it["postedAt"]

    # Dates read from the importer's own Apify account (its key isn't in this
    # repo's secrets yet), keyed by LinkedIn job id.
    extra = os.path.join(os.path.dirname(STATS_PATH), "linkedin_posted.json")
    if os.path.exists(extra):
        for jid, posted in json.load(open(extra, encoding="utf-8")).get("posted", {}).items():
            posted_by_id.setdefault(jid, posted)

    since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
    listings = _get_all(f"/wp/v2/job-listings?after={since}&_fields=id,title,link,meta,content&context=edit")
    now = datetime.now(timezone.utc)
    report = {"checked_at": now.isoformat(timespec="seconds"), "max_days": STALE_MAX_DAYS,
              "apify_runs": len(runs), "apify_dated_jobs": len(posted_by_title), "dated_ids": len(posted_by_id),
              "listings_checked": len(listings), "matched": 0, "stale": [], "dry_run": bool(args.dry_run)}
    for j in listings:
        meta = j.get("meta") or {}
        title = html.unescape((j.get("title") or {}).get("raw") or (j.get("title") or {}).get("rendered") or "").strip()
        company = str(meta.get("_company_name") or "").strip().lower()
        blob = " ".join([str(meta.get("_application") or ""), (j.get("content") or {}).get("raw") or ""])
        posted = posted_by_id.get(_linkedin_id(blob) or "") or posted_by_title.get((title.lower(), company))
        if not posted:
            continue
        report["matched"] += 1
        try:
            age = (now - datetime.strptime(posted[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)).days
        except ValueError:
            continue
        if age <= STALE_MAX_DAYS:
            continue
        report["stale"].append({"id": j["id"], "title": title, "company": company, "posted": posted[:10], "age_days": age})
        if not args.dry_run:
            _req("POST", f"/wp/v2/job-listings/{j['id']}", {"status": "draft"})
    report["apify_actors_seen"] = sorted({r.get("actId") for r in runs})
    sample = next((j for j in listings if " at " not in html.unescape((j.get("title") or {}).get("rendered") or "").lower()), None)
    if sample:
        report["sample_import_meta"] = {k: str(v)[:80] for k, v in (sample.get("meta") or {}).items() if v not in ("", None, [], {})}
    log(f"Checked {len(listings)} recent listings, matched {report['matched']} to Apify, "
        f"{'would draft' if args.dry_run else 'drafted'} {len(report['stale'])} older than {STALE_MAX_DAYS} days.")
    path = os.path.join(os.path.dirname(STATS_PATH), "stale_imports.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)



def _remote_platforms_snippet():
    """PHP for the Worldwide Remote Jobs page: company filter, platform strip, one archive."""
    try:
        plats = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai_platforms.json"), encoding="utf-8"))
    except Exception:
        plats = []
    def q(v):
        return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"
    rows = ",\n        ".join(
        f"array( 'name' => {q(p['name'])}, 'url' => {q(p['url'])}, 'blurb' => {q(p.get('blurb', ''))}, "
        f"'feed' => {'true' if p.get('jobs_feed') else 'false'}, "
        f"'referral' => {'true' if p.get('referral', True) else 'false'} )" for p in plats)
    return r"""
function tj360_remote_platforms() {
    return array(
        """ + rows + r"""
    );
}
function tj360_is_remote_term( $term ) {
    return $term && isset( $term->slug ) && 'worldwide-remote-jobs' === $term->slug;
}
/* Jobs live in WP Job Manager; the old post category forwards to the job category (same jobs, same layout). */
add_action( 'template_redirect', function () {
    if ( is_admin() || ! is_category( 'worldwide-remote-jobs' ) ) { return; }
    $t = get_term_by( 'slug', 'worldwide-remote-jobs', 'job_listing_category' );
    if ( ! $t ) { return; }
    $url = get_term_link( $t );
    if ( is_wp_error( $url ) ) { return; }
    if ( ! empty( $_GET['company'] ) ) { $url = add_query_arg( 'company', rawurlencode( wp_unslash( $_GET['company'] ) ), $url ); }
    wp_safe_redirect( $url, 301 );
    exit;
}, 5 );
/* ?company=Mercor shows that company's roles only. */
add_action( 'pre_get_posts', function ( $q ) {
    if ( is_admin() || ! $q->is_main_query() || empty( $_GET['company'] ) ) { return; }
    if ( ! ( $q->is_category() || $q->is_tax( 'job_listing_category' ) ) ) { return; }
    $mq   = (array) $q->get( 'meta_query' );
    $mq[] = array( 'key' => '_company_name', 'value' => sanitize_text_field( wp_unslash( $_GET['company'] ) ) );
    $q->set( 'meta_query', $mq );
} );
add_action( 'tj360c_after_filters', function ( $term ) {
    if ( ! tj360_is_remote_term( $term ) ) { return; }
    $cur  = isset( $_GET['company'] ) ? sanitize_text_field( wp_unslash( $_GET['company'] ) ) : '';
    $base = get_term_link( $term );
    echo '<nav class="tj360c-filters tj360-co" aria-label="Companies"><span class="tj360-co-label">Company</span>';
    echo '<a class="tj360c-filter' . ( '' === $cur ? ' is-current' : '' ) . '" href="' . esc_url( $base ) . '">All companies</a>';
    foreach ( tj360_remote_platforms() as $p ) {
        $lid  = function_exists( 'tj360_real_logo_id' ) ? tj360_real_logo_id( $p['name'] ) : 0;
        $icon = $lid ? wp_get_attachment_image( $lid, array( 22, 22 ), false, array( 'class' => 'tj360-co-logo', 'alt' => '', 'loading' => 'lazy' ) ) : '';
        if ( $p['feed'] ) {
            echo '<a class="tj360c-filter' . ( $cur === $p['name'] ? ' is-current' : '' ) . '" href="' . esc_url( add_query_arg( 'company', $p['name'], $base ) ) . '">' . $icon . esc_html( $p['name'] ) . '</a>';
        } else {
            echo '<a class="tj360c-filter" href="' . esc_url( $p['url'] ) . '" rel="sponsored nofollow noopener" target="_blank">' . $icon . esc_html( $p['name'] ) . ' &#8599;</a>';
        }
    }
    echo '</nav>';
    if ( is_paged() || '' !== $cur ) { return; }
    echo '<section class="tj360-plat"><h2>Platforms hiring remote AI experts</h2><div class="tj360-plat-row">';
    foreach ( tj360_remote_platforms() as $p ) {
        if ( empty( $p['referral'] ) ) { continue; }
        $logo = function_exists( 'tj360_real_logo_id' ) ? tj360_real_logo_id( $p['name'] ) : 0;
        echo '<div class="tj360-plat-card"><div class="tj360-plat-top">';
        echo $logo ? wp_get_attachment_image( $logo, array( 40, 40 ), false, array( 'alt' => $p['name'] . ' logo', 'loading' => 'lazy' ) ) : '';
        echo '<strong>' . esc_html( $p['name'] ) . '</strong></div><p>' . esc_html( wp_trim_words( $p['blurb'], 40 ) ) . '</p>';
        echo '<a class="tj360-plat-btn" href="' . esc_url( $p['url'] ) . '" rel="sponsored nofollow noopener" target="_blank">Join ' . esc_html( $p['name'] ) . '</a></div>';
    }
    echo '</div><p class="tj360-plat-note">Referral links: TechJobs360 may earn a referral bonus if you join through them. It costs you nothing.</p></section>';
    echo '<style>.tj360-co{margin-top:-6px}.tj360-co .tj360c-filter{display:inline-flex;align-items:center;gap:8px}.tj360-co-logo{width:22px!important;height:22px!important;object-fit:contain;border-radius:5px;background:#fff}.tj360-co-label{font-size:13px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:#64748b;margin-right:6px;align-self:center}'
       . '.tj360-plat{margin:18px 0 22px;padding:18px;border:1px solid #e2e8f0;border-radius:14px;background:#faf5ff}'
       . '.tj360-plat h2{font-size:19px!important;margin:0 0 12px!important;color:#0f172a!important}'
       . '.tj360-plat-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}'
       . '.tj360-plat-card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px;display:flex;flex-direction:column}'
       . '.tj360-plat-top{display:flex;align-items:center;gap:10px;margin-bottom:6px}.tj360-plat-top img{width:40px;height:40px;object-fit:contain;border-radius:8px}'
       . '.tj360-plat-top strong{font-size:16px;color:#0f172a}.tj360-plat-card p{font-size:14px;line-height:1.5;color:#475569;margin:0 0 10px;flex:1}'
       . '.tj360-plat-btn{display:inline-block;text-align:center;background:#6d28d9;color:#fff!important;border-radius:10px;padding:9px 12px;font-weight:600;text-decoration:none!important}'
       . '.tj360-plat-note{font-size:12.5px;color:#64748b;margin:10px 0 0}</style>';
} );
"""


SITE_FIXES = {
    # Sideways scroll on laptops (Arun, 22 Nov 2026). Three menu links sit
    # about 100,000 px to the right (a hidden menu parked off-screen), which
    # made every page 101,074 px wide. Clip horizontal overflow at the page
    # edge; "clip" (unlike "hidden") keeps sticky headers working.
    "TJ360 - no sideways scroll": r"""
add_action( 'wp_head', function () {
    echo '<style id="tj360-no-x-scroll">html,body{overflow-x:clip;max-width:100%}@supports not (overflow:clip){html,body{overflow-x:hidden}}</style>';
}, 99 );
""",

    # Phone menu was 15 links long (Arun, 22 Nov 2026: "don't give the policies
    # to the mobile menu, it is over crowded"). The phone menu keeps the job
    # sections plus About, Contact and Post Jobs; the policy pages move to one
    # small line at the foot of every page, on phone and desktop alike. Stage 3
    # of the job page redesign: the desktop top bar keeps only About and Contact.
    "TJ360 - slim phone menu, policy links in footer": r"""
add_action( 'wp_head', function () {
    echo '<style id="tj360-slim-menu">'
       . '.mobile-menu li:has(> a[href*="privacy-policy"]),.mobile-menu li:has(> a[href*="terms-"]),'
       . '.mobile-menu li:has(> a[href*="/disclaimer"]),.mobile-menu li:has(> a[href*="cookie-policy"]),'
       . '.mobile-menu li:has(> a[href*="copyright-policy"]),.mobile-menu li:has(> a[href*="grievance-officer"]){display:none!important}'
       . '.secondary-nav li:has(> a[href*="privacy-policy"]),.secondary-nav li:has(> a[href*="terms-"]),'
       . '.secondary-nav li:has(> a[href*="/disclaimer"]),.secondary-nav li:has(> a[href*="cookie-policy"]),'
       . '.secondary-nav li:has(> a[href*="copyright-policy"]),.secondary-nav li:has(> a[href*="grievance-officer"]){display:none!important}'
       . '.tj360-legal{display:flex!important;flex-wrap:wrap!important;justify-content:center;gap:2px 0;background:#0f172a;color:#cbd5e1;padding:14px 16px 18px;text-align:center;font-size:13px;line-height:1.9}'
       . '.tj360-legal a{color:#e2e8f0;text-decoration:none;margin:0 8px;white-space:nowrap}'
       . '.tj360-legal a:hover{text-decoration:underline}'
       . '</style>';
}, 99 );
add_action( 'wp_footer', function () {
    $links = array(
        'about-us' => 'About', 'contact' => 'Contact', 'privacy-policy' => 'Privacy',
        'terms-of-service' => 'Terms', 'disclaimer' => 'Disclaimer', 'cookie-policy' => 'Cookies',
        'copyright-policy' => 'Copyright', 'grievance-officer' => 'Grievance Officer',
        'editorial-standards' => 'Editorial standards',
    );
    echo '<nav class="tj360-legal" aria-label="Policies">';
    foreach ( $links as $slug => $label ) {
        echo '<a href="' . esc_url( home_url( '/' . $slug . '/' ) ) . '">' . esc_html( $label ) . '</a>';
    }
    echo '</nav>';
}, 5 );
""",

    # Job page redesign (Arun, 22 Nov 2026: "like the Greenhouse job board:
    # bullets, fonts, neat and clean"; mobile first). Stage 1 was a preview on
    # ?newlook=1; stage 2 (live) is every job page.
    # Calm background, one 860 px card, no banner, a top block with logo,
    # company, one meta line and an Apply button, Greenhouse-style headings,
    # roomier bullets, and the job text before the ads.
    "TJ360 - job page new look": r"""
if ( ! function_exists( 'tj360_newlook_on' ) ) {
    function tj360_newlook_on() {
        // Stage 2 (Arun, 22 Nov 2026: "stage 1 looks good on mobile"): every
        // job page. ?oldlook=1 shows the previous design for comparison.
        return is_singular( 'job_listing' ) && ! isset( $_GET['oldlook'] );
    }
}
add_filter( 'body_class', function ( $classes ) {
    if ( tj360_newlook_on() ) { $classes[] = 'tj360-newlook'; }
    return $classes;
} );
if ( ! function_exists( 'tj360_job_hero' ) ) {
    function tj360_job_hero() {
        global $post;
        $company = function_exists( 'get_the_company_name' ) ? get_the_company_name( $post ) : '';
        // The company's real logo (tj360-logo-<company>, as on the job cards), not
        // the dark 1200 px Discover card that is the listing's featured image.
        $logo = '';
        if ( function_exists( 'tj360_real_logo_id' ) ) {
            $rid = tj360_real_logo_id( $company );
            if ( $rid ) { $logo = wp_get_attachment_image_url( $rid, 'medium' ); }
        }
        if ( ! $logo && function_exists( 'tj360_is_real_logo_file' ) && has_post_thumbnail( $post ) && tj360_is_real_logo_file( get_post_thumbnail_id( $post ) ) ) {
            $logo = get_the_post_thumbnail_url( $post, 'thumbnail' );
        }
        $bits    = array();
        $seen    = array();
        $add     = function ( $text ) use ( &$bits, &$seen ) {
            $text = trim( wp_strip_all_tags( (string) $text ) );
            $key  = strtolower( $text );
            if ( '' !== $text && ! isset( $seen[ $key ] ) ) { $seen[ $key ] = 1; $bits[] = esc_html( $text ); }
        };
        if ( function_exists( 'get_the_job_location' ) ) { $add( get_the_job_location( $post ) ); }
        if ( function_exists( 'wpjm_get_the_job_types' ) ) {
            foreach ( (array) wpjm_get_the_job_types( $post ) as $t ) { if ( is_object( $t ) ) { $add( ucfirst( $t->name ) ); } }
        }
        $salary = get_post_meta( $post->ID, '_job_salary', true );
        if ( $salary ) { $add( $salary ); }
        $add( 'Posted ' . human_time_diff( get_post_time( 'U', true, $post ), time() ) . ' ago' );
        $href = '#tj-apply';
        if ( function_exists( 'get_the_job_application_method' ) ) {
            $m = get_the_job_application_method( $post );
            if ( $m && ! empty( $m->url ) ) { $href = $m->url; }
        }
        $initial = $company ? strtoupper( mb_substr( $company, 0, 2 ) ) : 'TJ';
        echo '<div class="tj-hero">';
        echo $logo ? '<img class="tj-hero-logo" src="' . esc_url( $logo ) . '" alt="' . esc_attr( $company ) . ' logo" width="56" height="56">'
                   : '<span class="tj-hero-logo tj-ini">' . esc_html( $initial ) . '</span>';
        echo '<div class="tj-hero-txt"><div class="tj-hero-co">' . esc_html( $company ) . '</div>';
        echo '<div class="tj-hero-meta">' . implode( ' &middot; ', $bits ) . '</div></div>';
        $ext = ( 0 === strpos( $href, 'http' ) );
        echo '<a class="tj-apply-top" href="' . esc_url( $href ) . '"' . ( $ext ? ' target="_blank" rel="noopener nofollow"' : '' ) . '>Apply now</a>';
        echo '</div>';
    }
}
add_action( 'wp', function () {
    if ( ! tj360_newlook_on() ) { return; }
    remove_action( 'single_job_listing_start', 'job_listing_meta_display', 20 );
    remove_action( 'single_job_listing_start', 'job_listing_company_display', 30 );
    add_action( 'single_job_listing_start', 'tj360_job_hero', 5 );
    add_action( 'single_job_listing_end', function () { echo '<div id="tj-apply"></div>'; }, 1 );
    // A heading repeated right under itself ("About the role" / "About the Role") is dropped.
    add_filter( 'the_job_description', function ( $html ) {
        return preg_replace( '~(<h2[^>]*>\s*([^<]+?)\s*</h2>)\s*<h3[^>]*>\s*\2\s*</h3>~i', '$1', $html );
    }, 20 );
} );
add_action( 'wp_head', function () {
    if ( ! tj360_newlook_on() ) { return; }
    echo '<style id="tj360-newlook">'
    . 'body.tj360-newlook{background:#f4f6f8!important}'
    . 'body.tj360-newlook #content>header.entry-header{display:none!important}'
    . 'body.tj360-newlook .site-main>article{max-width:860px;margin:24px auto 40px;background:#fff;border:1px solid #e5e7eb;border-radius:18px;padding:32px 36px;box-shadow:0 1px 3px rgba(15,23,42,.05)}'
    . 'body.tj360-newlook .entry-header h1.entry-title{font-size:clamp(24px,5.6vw,36px)!important;line-height:1.2!important;font-weight:800!important;color:#0f172a!important;letter-spacing:-.01em;margin:0 0 6px!important}'
    . 'body.tj360-newlook .entry-header .job-type{display:none!important}'
    . 'body.tj360-newlook .entry-content{display:flex;flex-direction:column}'
    . 'body.tj360-newlook .entry-content>*{order:9}'
    . 'body.tj360-newlook .entry-content>.tj360-human-meta{order:1;font-size:13px;color:#64748b;margin:0 0 4px}'
    . 'body.tj360-newlook .entry-content>.single_job_listing{order:2}'
    . 'body.tj360-newlook .entry-content>.tj360-share-bar{order:3;margin-top:24px}'
    . 'body.tj360-newlook .entry-content>.tj360-alert-card{order:4}'
    . 'body.tj360-newlook .entry-content>.tj360-ad-slot-leaderboard{order:5}'
    . 'body.tj360-newlook .entry-content>.tj360-similar-roles{order:6}'
    . 'body.tj360-newlook .entry-content>.tj360-ad-slot-footer{order:7}'
    . '.tj-hero{display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding:14px 0 20px;margin:0 0 24px;border-bottom:1px solid #eef0f3}'
    . '.tj-hero-logo{width:56px;height:56px;border-radius:12px;object-fit:contain;border:1px solid #e5e7eb;background:#fff;flex:0 0 56px}'
    . '.tj-ini{display:flex;align-items:center;justify-content:center;font-weight:800;color:#0f172a;background:#f1f5f9}'
    . '.tj-hero-txt{flex:1 1 240px;min-width:0}'
    . '.tj-hero-co{font-weight:700;font-size:17px;color:#0f172a}'
    . '.tj-hero-meta{font-size:14px;color:#64748b;margin-top:2px;line-height:1.5}'
    . '.tj-apply-top{display:inline-flex;align-items:center;justify-content:center;background:#16a34a;color:#fff!important;font-weight:700;font-size:16px;padding:12px 24px;border-radius:12px;text-decoration:none!important;white-space:nowrap}'
    . '.tj-apply-top:hover{background:#15803d}'
    . 'body.tj360-newlook .job_description{max-width:740px}'
    . 'body.tj360-newlook .job_description h2,body.tj360-newlook .job_description h3,body.tj360-newlook .job_description h4{font-size:14px!important;line-height:1.4!important;text-transform:uppercase;letter-spacing:.06em;font-weight:800!important;color:#0f172a!important;margin:30px 0 10px!important;padding:0!important;border:0!important}'
    . 'body.tj360-newlook .job_description p,body.tj360-newlook .job_description li{font-size:17px!important;line-height:1.7!important;color:#1f2937!important;font-weight:400!important}'
    . 'body.tj360-newlook .job_description strong,body.tj360-newlook .job_description b{font-weight:700!important;color:#0f172a}'
    . 'body.tj360-newlook .job_description ul,body.tj360-newlook .job_description ol{margin:0 0 18px!important;padding-left:22px!important}'
    . 'body.tj360-newlook .job_description li{margin:7px 0!important;padding-left:2px}'
    . 'body.tj360-newlook .job_description li::marker{color:#16a34a}'
    . 'body.tj360-newlook .job_description .tj360-ai-job>p:first-of-type{font-size:14px!important;font-size:14px;line-height:1.55;color:#475569;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:10px 12px}'
    . 'body.tj360-newlook .job_application{margin-top:28px}'
    . 'body.tj360-newlook .job_application .application_button,body.tj360-newlook .job_application a.button{background:#16a34a!important;color:#fff!important;border:0!important;border-radius:12px!important;padding:14px 26px!important;font-weight:700!important;font-size:16px!important;min-width:220px}'
    . '@media(max-width:640px){'
    . 'body.tj360-newlook .site-main>article{margin:0 0 24px;border-radius:0;border-left:0;border-right:0;padding:20px 16px}'
    . '.tj-apply-top{width:100%;padding:15px;font-size:17px}'
    . 'body.tj360-newlook .job_description p,body.tj360-newlook .job_description li{font-size:16.5px!important}'
    . 'body.tj360-newlook .job_application .application_button,body.tj360-newlook .job_application a.button{width:100%}'
    . '}'
    . '</style>';
}, 99 );
""",

    # Google for Jobs data (Arun, 22 Nov 2026, stage 4). Snippet #206 writes
    # the job page's JobPosting block with fixed values: "Full time" for every
    # job, directApply true (people apply on the employer's site), our own
    # logo as the employer's, a 2,000-character text description, remote jobs
    # given a street address, and no pay. This rewrites that block as the page
    # is sent, from the job's own data. #206 itself is not edited; switching
    # this snippet off restores the old block (?oldschema=1 shows it on one page).
    # "Before you apply" panel on job pages (Arun, 15 Dec 2026). He saw a
    # LinkedIn job showing "Only hires in Mexico. You're in India." and asked
    # for the same honesty on TechJobs360, so remote seekers do not waste
    # applications on roles they cannot take.
    #
    # Stage 1 (this snippet) uses only data the job already carries: the
    # employer's salary line and the posting age. Stages 2-4 add the country
    # and timezone chips, which need an extraction pass at import time and
    # client-side matching (the pages are edge-cached, so the visitor's own
    # country can only be resolved in the browser, via /cdn-cgi/trace).
    #
    # The panel never guesses. When the employer did not state something it
    # says so, rather than implying a match. Undo: ?oldlook=1.
    "TJ360 - before you apply panel": r"""
if ( ! function_exists( 'tj360_elig_on' ) ) {
    function tj360_elig_on() {
        return is_singular( 'job_listing' ) && ! isset( $_GET['oldlook'] );
    }
}
if ( ! function_exists( 'tj360_elig_chip' ) ) {
    function tj360_elig_chip( $title, $detail, $label, $tone ) {
        $tones = array(
            'ok'   => '#16a34a',
            'warn' => '#b45309',
            'bad'  => '#dc2626',
            'none' => '#94a3b8',
        );
        $c = isset( $tones[ $tone ] ) ? $tones[ $tone ] : $tones['none'];
        return '<div class="tj-elig-item">'
             . '<div class="tj-elig-txt">'
             . '<div class="tj-elig-t">' . esc_html( $title ) . '</div>'
             . '<div class="tj-elig-d">' . esc_html( $detail ) . '</div>'
             . '</div>'
             . '<span class="tj-elig-chip"><i style="background:' . esc_attr( $c ) . '"></i>'
             . esc_html( $label ) . '</span></div>';
    }
}
// Countries this site's jobs actually come from. Name => ISO code, display name.
// Two-letter codes are deliberately NOT matched: "in", "us" and "no" appear in
// ordinary prose and would fire on almost every job.
if ( ! function_exists( 'tj360_country_table' ) ) {
    function tj360_country_table() {
        return array(
            'united states of america' => array( 'US', 'the United States' ),
            'united states' => array( 'US', 'the United States' ),
            'usa'           => array( 'US', 'the United States' ),
            'canada'        => array( 'CA', 'Canada' ),
            'mexico'        => array( 'MX', 'Mexico' ),
            'brazil'        => array( 'BR', 'Brazil' ),
            'argentina'     => array( 'AR', 'Argentina' ),
            'colombia'      => array( 'CO', 'Colombia' ),
            'chile'         => array( 'CL', 'Chile' ),
            'costa rica'    => array( 'CR', 'Costa Rica' ),
            'united kingdom'=> array( 'GB', 'the United Kingdom' ),
            'england'       => array( 'GB', 'the United Kingdom' ),
            'ireland'       => array( 'IE', 'Ireland' ),
            'germany'       => array( 'DE', 'Germany' ),
            'france'        => array( 'FR', 'France' ),
            'spain'         => array( 'ES', 'Spain' ),
            'portugal'      => array( 'PT', 'Portugal' ),
            'netherlands'   => array( 'NL', 'the Netherlands' ),
            'belgium'       => array( 'BE', 'Belgium' ),
            'poland'        => array( 'PL', 'Poland' ),
            'romania'       => array( 'RO', 'Romania' ),
            'ukraine'       => array( 'UA', 'Ukraine' ),
            'sweden'        => array( 'SE', 'Sweden' ),
            'norway'        => array( 'NO', 'Norway' ),
            'denmark'       => array( 'DK', 'Denmark' ),
            'finland'       => array( 'FI', 'Finland' ),
            'italy'         => array( 'IT', 'Italy' ),
            'switzerland'   => array( 'CH', 'Switzerland' ),
            'austria'       => array( 'AT', 'Austria' ),
            'czech republic'=> array( 'CZ', 'the Czech Republic' ),
            'hungary'       => array( 'HU', 'Hungary' ),
            'greece'        => array( 'GR', 'Greece' ),
            'turkey'        => array( 'TR', 'Turkey' ),
            'israel'        => array( 'IL', 'Israel' ),
            'united arab emirates' => array( 'AE', 'the United Arab Emirates' ),
            'saudi arabia'  => array( 'SA', 'Saudi Arabia' ),
            'qatar'         => array( 'QA', 'Qatar' ),
            'egypt'         => array( 'EG', 'Egypt' ),
            'nigeria'       => array( 'NG', 'Nigeria' ),
            'kenya'         => array( 'KE', 'Kenya' ),
            'south africa'  => array( 'ZA', 'South Africa' ),
            'india'         => array( 'IN', 'India' ),
            'pakistan'      => array( 'PK', 'Pakistan' ),
            'bangladesh'    => array( 'BD', 'Bangladesh' ),
            'sri lanka'     => array( 'LK', 'Sri Lanka' ),
            'singapore'     => array( 'SG', 'Singapore' ),
            'malaysia'      => array( 'MY', 'Malaysia' ),
            'indonesia'     => array( 'ID', 'Indonesia' ),
            'philippines'   => array( 'PH', 'the Philippines' ),
            'thailand'      => array( 'TH', 'Thailand' ),
            'vietnam'       => array( 'VN', 'Vietnam' ),
            'china'         => array( 'CN', 'China' ),
            'hong kong'     => array( 'HK', 'Hong Kong' ),
            'japan'         => array( 'JP', 'Japan' ),
            'south korea'   => array( 'KR', 'South Korea' ),
            'taiwan'        => array( 'TW', 'Taiwan' ),
            'australia'     => array( 'AU', 'Australia' ),
            'new zealand'   => array( 'NZ', 'New Zealand' ),
        );
    }
}
// Where must the applicant be? Reads the location field and title directly, and
// the description only where the employer spelled out a requirement. Returns an
// empty list when nothing is stated, so the page can say so instead of guessing.
if ( ! function_exists( 'tj360_job_eligibility' ) ) {
    function tj360_job_eligibility( $post ) {
        $loc = '';
        if ( function_exists( 'get_the_job_location' ) ) {
            $loc = wp_strip_all_tags( (string) get_the_job_location( $post, false ) );
        }
        if ( '' === trim( $loc ) ) { $loc = (string) get_post_meta( $post->ID, '_job_location', true ); }
        // The importer sometimes keeps only "Remote" in the location field and
        // drops the country, but the slug still carries the source title
        // ("front-end-architect-remote-in-mexico-aguascalientes-mx"), so read
        // that too. Hyphens become spaces so word boundaries still work.
        $slug   = str_replace( '-', ' ', (string) $post->post_name );
        $strong = strtolower( $loc . ' || ' . get_the_title( $post ) . ' || ' . $slug );
        $desc   = strtolower( wp_strip_all_tags( (string) $post->post_content ) );
        if ( strlen( $desc ) > 20000 ) { $desc = substr( $desc, 0, 20000 ); }

        $table = tj360_country_table();
        $hits  = array();
        $stated = false;

        foreach ( $table as $name => $meta ) {
            if ( preg_match( '~\b' . preg_quote( $name, '~' ) . '\b~', $strong ) ) {
                $hits[ $meta[0] ] = $meta[1];
            }
        }
        // A two-letter code at the end of a location or slug ("Aguascalientes, MX")
        // is a country. Codes are only trusted in that trailing position, never
        // loose in prose, where "in", "us" and "no" are ordinary words.
        $tail_codes = array();
        if ( preg_match( '~[, ]\s*([a-z]{2})\s*$~', strtolower( trim( $loc ) ), $tm ) ) {
            $tail_codes[] = strtoupper( $tm[1] );
        }
        if ( preg_match( '~\s([a-z]{2})$~', strtolower( trim( $slug ) ), $sm ) ) {
            $tail_codes[] = strtoupper( $sm[1] );
        }
        if ( $tail_codes ) {
            foreach ( $table as $meta ) {
                if ( in_array( $meta[0], $tail_codes, true ) ) { $hits[ $meta[0] ] = $meta[1]; }
            }
        }
        $phrases = '(?:must be located in|must be based in|must reside in|must live in|must be a resident of'
                 . '|only hiring in|only hires in|only open to candidates in|only open to applicants in'
                 . '|candidates must be located in|candidates must reside in|applicants must reside in'
                 . '|legally authori[sz]ed to work in|authori[sz]ed to work in|eligible to work in'
                 . '|work authori[sz]ation in|residents of|open only to|based anywhere in)';
        if ( preg_match_all( '~' . $phrases . '\s+([a-z .,\x27-]{3,45})~', $desc, $m ) ) {
            foreach ( $m[1] as $tail ) {
                foreach ( $table as $name => $meta ) {
                    if ( preg_match( '~\b' . preg_quote( $name, '~' ) . '\b~', $tail ) ) {
                        $hits[ $meta[0] ] = $meta[1];
                        $stated = true;
                    }
                }
            }
        }
        $remote = ( '1' === (string) get_post_meta( $post->ID, '_remote_position', true ) )
                  || (bool) preg_match( '~\bremote\b~', $strong );
        return array(
            'codes'  => array_keys( $hits ),
            'names'  => array_values( $hits ),
            'remote' => $remote,
            'stated' => $stated,
        );
    }
}
add_action( 'single_job_listing_start', function () {
    if ( ! tj360_elig_on() ) { return; }
    global $post;
    $out = '';

    // 1. Where you must be. The reason this panel exists: a remote role that
    //    quietly hires in one country only wastes an application.
    $e     = tj360_job_eligibility( $post );
    $names = $e['names'];
    if ( empty( $names ) ) {
        $out .= tj360_elig_chip(
            'Location and work permits',
            'The employer did not say which country you must be in. Check the listing before applying.',
            'Not stated', 'none'
        );
    } else {
        if ( count( $names ) > 3 ) {
            $list = implode( ', ', array_slice( $names, 0, 3 ) ) . ' and others';
        } else {
            $list = implode( ' or ', $names );
        }
        if ( $e['remote'] && count( $names ) <= 3 ) {
            $label  = ( 1 === count( $names ) ) ? $names[0] . ' only' : 'Limited countries';
            $out   .= tj360_elig_chip(
                'Location and work permits',
                'Remote, but this employer only hires in ' . $list . '.',
                $label, 'warn'
            );
        } elseif ( $e['remote'] ) {
            $out .= tj360_elig_chip( 'Location and work permits', 'Remote within ' . $list . '.', 'Limited countries', 'warn' );
        } else {
            $out .= tj360_elig_chip( 'Location and work permits', 'Based in ' . $list . '.', $list, 'none' );
        }
    }

    // 2. Salary, as the employer stated it.
    $salary = trim( (string) get_post_meta( $post->ID, '_job_salary', true ) );
    $blank  = array( '', 'not disclosed by employer', 'not disclosed', 'not specified', 'not stated', 'n/a', '-', 'tbd' );
    if ( in_array( strtolower( $salary ), $blank, true ) ) {
        $out .= tj360_elig_chip( 'Salary', 'The employer did not state a salary.', 'Not listed', 'none' );
    } else {
        $out .= tj360_elig_chip( 'Salary', $salary, 'Listed', 'ok' );
    }

    // 3. How fresh the posting is.
    $posted = (int) get_post_time( 'U', true, $post );
    $days   = (int) floor( ( time() - $posted ) / DAY_IN_SECONDS );
    if ( $days <= 0 ) {
        $label = 'Listed today'; $detail = 'Added to TechJobs360 today.'; $tone = 'ok';
    } elseif ( 1 === $days ) {
        $label = 'Listed'; $detail = 'Added yesterday.'; $tone = 'ok';
    } elseif ( $days <= 7 ) {
        $label = 'Listed'; $detail = sprintf( 'Added %d days ago.', $days ); $tone = 'ok';
    } elseif ( $days <= 30 ) {
        $label = 'Older post'; $detail = sprintf( 'Added %d days ago.', $days ); $tone = 'warn';
    } else {
        $label = 'May have closed';
        $detail = sprintf( 'Added %d days ago. Check the employer page before applying.', $days );
        $tone = 'warn';
    }
    $out .= tj360_elig_chip( 'Hiring activity', $detail, $label, $tone );

    echo '<section class="tj-elig" id="tj-elig" data-countries="' . esc_attr( implode( ',', $e['codes'] ) ) . '"'
       . ' data-remote="' . ( $e['remote'] ? '1' : '0' ) . '">'
       . '<h2 class="tj-elig-h">Before you apply</h2>'
       . '<div class="tj-elig-grid">' . $out . '</div>'
       . '</section>';
}, 6 );
add_action( 'wp_head', function () {
    if ( ! tj360_elig_on() ) { return; }
    echo '<style id="tj360-elig">'
       . '.tj-elig{margin:18px 0 22px;padding:16px 18px;border:1px solid #e2e8f0;border-radius:12px;background:#f8fafc}'
       . '.tj-elig-h{font-size:17px!important;font-weight:700!important;color:#0f172a!important;margin:0 0 12px!important;padding:0!important;border:0!important}'
       . '.tj-elig-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px 28px}'
       . '@media(max-width:782px){.tj-elig-grid{grid-template-columns:1fr}.tj-elig{padding:14px}}'
       . '.tj-elig-item{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}'
       . '.tj-elig-t{font-size:14.5px;font-weight:700;color:#1f2937;line-height:1.3}'
       . '.tj-elig-d{font-size:13.5px;color:#475569;line-height:1.45;margin-top:2px;overflow-wrap:anywhere}'
       . '.tj-elig-chip{flex:0 0 auto;display:inline-flex;align-items:center;gap:6px;white-space:nowrap;'
       . 'background:#fff;border:1px solid #e2e8f0;border-radius:999px;padding:4px 10px;font-size:12.5px;'
       . 'font-weight:600;color:#334155}'
       . '.tj-elig-chip i{width:7px;height:7px;border-radius:50%;display:inline-block}'
       . '</style>';
}, 99 );
""",

    "TJ360 - accurate JobPosting data": r"""
if ( ! function_exists( 'tj360_jp_on' ) ) {
    function tj360_jp_on() {
        // Live on every job page (Google's Rich Results Test passed on the preview, 22 Nov 2026).
        return is_singular( 'job_listing' ) && ! isset( $_GET['oldschema'] );
    }
    function tj360_jp_countries( $text ) {
        $map = array( 'india' => array( 'IN', 'India' ), 'united states' => array( 'US', 'United States' ), 'usa' => array( 'US', 'United States' ),
            'united kingdom' => array( 'GB', 'United Kingdom' ), 'canada' => array( 'CA', 'Canada' ), 'australia' => array( 'AU', 'Australia' ),
            'germany' => array( 'DE', 'Germany' ), 'singapore' => array( 'SG', 'Singapore' ), 'portugal' => array( 'PT', 'Portugal' ),
            'brazil' => array( 'BR', 'Brazil' ), 'philippines' => array( 'PH', 'Philippines' ), 'mexico' => array( 'MX', 'Mexico' ),
            'netherlands' => array( 'NL', 'Netherlands' ), 'france' => array( 'FR', 'France' ), 'spain' => array( 'ES', 'Spain' ),
            'ireland' => array( 'IE', 'Ireland' ), 'japan' => array( 'JP', 'Japan' ), 'united arab emirates' => array( 'AE', 'United Arab Emirates' ),
            'dubai' => array( 'AE', 'United Arab Emirates' ), 'poland' => array( 'PL', 'Poland' ), 'israel' => array( 'IL', 'Israel' ) );
        $cities = '~\b(bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|new delhi|gurgaon|gurugram|noida|kolkata|ahmedabad|sanand|kochi|coimbatore|hosur|trivandrum|thiruvananthapuram|mysuru|mysore|chandigarh|jaipur|indore|nagpur|vadodara)\b~i';
        $found = array();
        $t = ' ' . strtolower( (string) $text ) . ' ';
        foreach ( $map as $k => $v ) { if ( preg_match( '~\b' . preg_quote( $k, '~' ) . '\b~', $t ) ) { $found[ $v[0] ] = $v; } }
        if ( ! isset( $found['IN'] ) && preg_match( $cities, $t ) ) { $found['IN'] = array( 'IN', 'India' ); }
        return array_values( $found );
    }
    function tj360_jp_salary( $text ) {
        $num = '([0-9][0-9,]*(?:\.[0-9]+)?)\s*([kK])?';
        $cur = '(\$|US\$|USD|INR|Rs\.?|\x{20B9})';
        $rx  = '~' . $cur . '\s*' . $num . '\s*(?:(?:-|\x{2013}|to)\s*' . $cur . '?\s*' . $num . ')?\s*(?:/|per\s*)\s*(hr|hour|month|mo|year|yr|annum)\b~iu';
        if ( ! preg_match( $rx, (string) $text, $m ) ) { return null; }
        $v = function ( $n, $k ) { $x = (float) str_replace( ',', '', $n ); return $k ? $x * 1000 : $x; };
        $currency = ( false !== stripos( $m[1], 'INR' ) || false !== stripos( $m[1], 'Rs' ) || "\xE2\x82\xB9" === $m[1] ) ? 'INR' : 'USD';
        $unit = strtolower( $m[7] );
        $unit = in_array( $unit, array( 'hr', 'hour' ), true ) ? 'HOUR' : ( in_array( $unit, array( 'month', 'mo' ), true ) ? 'MONTH' : 'YEAR' );
        $min = $v( $m[2], $m[3] );
        $val = array( '@type' => 'QuantitativeValue', 'unitText' => $unit );
        if ( ! empty( $m[5] ) ) { $val['minValue'] = $min; $val['maxValue'] = $v( $m[5], $m[6] ); } else { $val['value'] = $min; }
        if ( $min <= 0 ) { return null; }
        return array( '@type' => 'MonetaryAmount', 'currency' => $currency, 'value' => $val );
    }
    function tj360_jp_fix( $s, $post ) {
        $id      = $post->ID;
        $company = trim( (string) get_post_meta( $id, '_company_name', true ) );
        $title   = html_entity_decode( get_the_title( $id ), ENT_QUOTES, 'UTF-8' );
        if ( $company ) { $title = preg_replace( '~\s+at\s+' . preg_quote( $company, '~' ) . '\s*$~i', '', $title ); }
        $s['title'] = trim( $title );
        $raw  = preg_replace( '~<!--.*?-->~s', '', (string) $post->post_content );
        $desc = wp_kses( wpautop( $raw ), array( 'p' => array(), 'br' => array(), 'ul' => array(), 'ol' => array(), 'li' => array(),
            'strong' => array(), 'b' => array(), 'em' => array(), 'h2' => array(), 'h3' => array(), 'h4' => array() ) );
        $desc = force_balance_tags( $desc );
        $desc = trim( preg_replace( '~\s+~', ' ', preg_replace( '~<p>\s*</p>~', '', $desc ) ) );
        $desc = preg_replace( '~^(\s*</[a-z0-9]+>)+~i', '', $desc );
        if ( strlen( $desc ) > 200 ) { $s['description'] = function_exists( 'mb_substr' ) ? mb_substr( $desc, 0, 20000 ) : substr( $desc, 0, 20000 ); }
        // Employment type from the job's own type; the AI-work platforms hire contractors.
        $types = wp_get_post_terms( $id, 'job_listing_type', array( 'fields' => 'slugs' ) );
        $types = is_wp_error( $types ) ? array() : $types;
        $emp = array();
        foreach ( $types as $t ) {
            if ( false !== strpos( $t, 'full' ) ) { $emp[] = 'FULL_TIME'; }
            elseif ( false !== strpos( $t, 'part' ) ) { $emp[] = 'PART_TIME'; }
            elseif ( preg_match( '~contract|freelanc~', $t ) ) { $emp[] = 'CONTRACTOR'; }
            elseif ( false !== strpos( $t, 'intern' ) ) { $emp[] = 'INTERN'; }
            elseif ( false !== strpos( $t, 'temp' ) ) { $emp[] = 'TEMPORARY'; }
        }
        if ( preg_match( '~^(mercor|alignerr|micro1|ethos|handshake)~i', $company ) ) { $emp = array( 'CONTRACTOR' ); }
        elseif ( ! $emp && preg_match( '~\bintern(ship)?\b~i', $title ) ) { $emp = array( 'INTERN' ); }
        if ( $emp ) { $s['employmentType'] = count( $emp ) > 1 ? array_values( array_unique( $emp ) ) : $emp[0]; } else { unset( $s['employmentType'] ); }
        // Employer: its own name and real logo; never TechJobs360's.
        $org = array( '@type' => 'Organization', 'name' => $company ? $company : ( isset( $s['hiringOrganization']['name'] ) ? $s['hiringOrganization']['name'] : '' ) );
        if ( function_exists( 'tj360_real_logo_id' ) ) { $rid = tj360_real_logo_id( $org['name'] ); if ( $rid ) { $u = wp_get_attachment_image_url( $rid, 'full' ); if ( $u ) { $org['logo'] = $u; } } }
        $s['hiringOrganization'] = $org;
        // Where: remote jobs are TELECOMMUTE with the countries that may apply.
        $loc    = trim( (string) get_post_meta( $id, '_job_location', true ) );
        $remote = preg_match( '~\bremote\b~i', $loc . ' ' . $title ) || in_array( 'remote', $types, true );
        // The location field decides the country; the description only when the field names none.
        $where  = tj360_jp_countries( $loc );
        if ( ! $where ) { $where = tj360_jp_countries( wp_strip_all_tags( substr( $raw, 0, 1500 ) ) ); }
        if ( $remote ) {
            $s['jobLocationType'] = 'TELECOMMUTE';
            $req = array();
            foreach ( ( $where ? $where : array( array( 'IN', 'India' ) ) ) as $c ) { $req[] = array( '@type' => 'Country', 'name' => $c[1] ); }
            $s['applicantLocationRequirements'] = 1 === count( $req ) ? $req[0] : $req;
            unset( $s['jobLocation'] );   // a remote job has no street address
        } else {
            unset( $s['applicantLocationRequirements'], $s['jobLocationType'] );
            if ( $loc ) {
                $s['jobLocation'] = array( '@type' => 'Place', 'address' => array( '@type' => 'PostalAddress',
                    'addressLocality' => $loc, 'addressCountry' => $where ? $where[0][0] : 'IN' ) );
            }
        }
        $pay = get_post_meta( $id, '_job_salary', true );
        $sal = tj360_jp_salary( $pay ? $pay : wp_strip_all_tags( substr( $raw, 0, 4000 ) ) );
        if ( $sal ) { $s['baseSalary'] = $sal; } else { unset( $s['baseSalary'] ); }
        $s['directApply'] = false;
        return $s;
    }
}
add_action( 'template_redirect', function () {
    if ( ! tj360_jp_on() ) { return; }
    $post = get_queried_object();
    if ( ! $post || empty( $post->ID ) ) { return; }
    ob_start( function ( $html ) use ( $post ) {
        return preg_replace_callback( '~<script type="application/ld\+json">(\{"@context":"https://schema\.org/?","@type":"JobPosting".*?\})</script>~s',
            function ( $m ) use ( $post ) {
                $data = json_decode( $m[1], true );
                if ( ! is_array( $data ) ) { return $m[0]; }
                $fixed = tj360_jp_fix( $data, $post );
                return '<script type="application/ld+json">' . wp_json_encode( $fixed, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) . '</script>';
            }, $html, 1 );
    } );
}, 1 );
""",

    # Home page redesign (Arun, 22 Nov 2026, stage 5): same clean look as the
    # job pages. Calm grey instead of purple, a compact dark-green search hero
    # instead of the 440 px city picture, quick links under the search, and
    # compact job cards (logo, title, company, place, type). Live for everyone.
    "TJ360 - home page new look": r"""
if ( ! function_exists( 'tj360_home_new_on' ) ) {
    function tj360_home_new_on() {
        // Live (Arun, 22 Nov 2026: "go live"). ?oldlook=1 shows the previous home page.
        return is_front_page() && ! isset( $_GET['oldlook'] );
    }
}
add_filter( 'body_class', function ( $c ) { if ( tj360_home_new_on() ) { $c[] = 'tj360-home-new'; } return $c; } );
add_action( 'template_redirect', function () {
    if ( ! tj360_home_new_on() ) { return; }
    ob_start( function ( $html ) {
        $chips = array(
            '/job-category/worldwide-remote-jobs/' => 'Worldwide remote', '/category/remote-tech-jobs/' => 'Remote jobs',
            '/category/software-engineering/' => 'Software', '/category/data-science-ai/' => 'Data &amp; AI',
            '/category/off-campus-drives-2026/' => 'Freshers', '/in-hand-salary-calculator/' => 'Salary calculator',
        );
        $c = '';
        foreach ( $chips as $u => $t ) { $c .= '<a href="' . esc_url( home_url( $u ) ) . '">' . $t . '</a>'; }
        $top = '<div class="tj-home-top"><h2 class="tj-home-title">Find your next tech job</h2>'
             . '<p class="tj-home-sub">New openings from company career pages every day. Apply on the employer&#8217;s own site &#8212; always free for job seekers.</p></div>'
             . '<nav class="tj-home-chips" aria-label="Popular searches">' . $c . '</nav>';
        $html = preg_replace( '~<div class="form-wrap">~', $top . '<div class="form-wrap">', $html, 1 );
        $html = preg_replace( '~(<h2 class="section-title">)\s*Job Posting\s*(</h2>)~', '$1Latest jobs$2', $html, 1 );
        $more = '<div class="tj-home-more"><a href="' . esc_url( home_url( '/jobs/' ) ) . '">Browse all jobs &rarr;</a></div>';
        $html = preg_replace( '~(<section[^>]*id="blog-section")~', $more . '$1', $html, 1 );
        return $html;
    } );
}, 2 );
add_action( 'wp_head', function () {
    if ( ! tj360_home_new_on() ) { return; }
    echo '<style id="tj360-home-new">'
    . 'body.tj360-home-new{background:#f4f6f8!important}'
    . 'body.tj360-home-new #banner-section{background:linear-gradient(135deg,#0f172a 0%,#123a2a 60%,#14532d 100%)!important}'
    . 'body.tj360-home-new #wp-custom-header{display:none!important}'
    . 'body.tj360-home-new #banner-section .item{min-height:0!important;height:auto!important}'
    . 'body.tj360-home-new #banner-section .banner-caption{position:static!important;transform:none!important;top:auto!important;padding:44px 0 36px!important}'
    . 'body.tj360-home-new .caption-inner{display:flex;flex-direction:column;align-items:center;text-align:center;max-width:880px;margin:0 auto}'
    . '.tj-home-title{color:#fff!important;font-size:clamp(26px,5vw,40px)!important;line-height:1.15!important;font-weight:800!important;margin:0 0 10px!important;letter-spacing:-.01em}'
    . '.tj-home-sub{color:#cbd5e1!important;font-size:16px!important;line-height:1.55!important;margin:0 auto 22px!important;max-width:620px}'
    . 'body.tj360-home-new .form-wrap{width:100%}'
    . 'body.tj360-home-new .search_jobs{border-radius:14px!important;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.25)}'
    . '.tj-home-chips{order:3;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:18px}'
    . '.tj-home-chips a{color:#e2e8f0!important;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.22);border-radius:999px;padding:7px 14px;font-size:14px;font-weight:600;text-decoration:none!important;white-space:nowrap}'
    . '.tj-home-chips a:hover{background:rgba(255,255,255,.18)}'
    . 'body.tj360-home-new .tj-home-top{order:1}body.tj360-home-new .form-wrap{order:2}'
    . 'body.tj360-home-new .top-job-section{background:#f4f6f8!important;padding:36px 0 8px!important}'
    . 'body.tj360-home-new .top-job-section .section-title{font-size:24px!important;margin-bottom:18px!important}'
    . 'body.tj360-home-new #job-posting-section .job_listings{gap:12px}'
    . 'body.tj360-home-new #job-posting-section article.job_listing{flex-direction:row!important;text-align:left!important;align-items:center!important;gap:14px;padding:16px 18px!important;border:1px solid #e5e7eb!important;border-radius:14px!important;background:#fff!important;box-shadow:none!important;min-height:0!important;height:auto!important;margin:0!important}'
    . 'body.tj360-home-new #job-posting-section article.job_listing:hover{border-color:#16a34a!important;box-shadow:0 4px 14px rgba(15,23,42,.06)!important}'
    . 'body.tj360-home-new #job-posting-section figure.company-logo{width:52px!important;height:52px!important;flex:0 0 52px!important;margin:0!important;padding:0!important}'
    . 'body.tj360-home-new #job-posting-section figure.company-logo img{width:52px!important;height:52px!important;object-fit:contain;border:1px solid #eef0f3;border-radius:10px;background:#fff}'
    . 'body.tj360-home-new #job-posting-section .job-title-wrap{flex:1;min-width:0;padding:0!important;margin:0!important;text-align:left!important}'
    . 'body.tj360-home-new #job-posting-section h2.entry-title{font-size:16.5px!important;line-height:1.35!important;margin:0 0 2px!important;font-weight:700!important}'
    . 'body.tj360-home-new #job-posting-section h2.entry-title a{color:#0f172a!important}'
    . 'body.tj360-home-new #job-posting-section .company-name{font-size:14px!important;color:#475569!important;margin:0!important;padding:0!important;border:0!important}'
    . 'body.tj360-home-new #job-posting-section .company-name::before{content:none!important}'
    . 'body.tj360-home-new #job-posting-section .entry-meta{display:flex!important;flex-wrap:wrap;align-items:center;gap:10px;margin:6px 0 0!important;padding:0!important;border:0!important;font-size:13px!important;color:#64748b!important}'
    . 'body.tj360-home-new #job-posting-section .entry-meta li.job-type{font-size:11px!important;padding:2px 9px!important;margin:0!important;line-height:1.6!important}'
    . '.tj-home-more{text-align:center;padding:10px 0 34px;background:#f4f6f8}'
    . '.tj-home-more a{display:inline-block;background:#16a34a;color:#fff!important;font-weight:700;padding:12px 26px;border-radius:12px;text-decoration:none!important}'
    . '@media(max-width:640px){'
    . 'body.tj360-home-new #banner-section .banner-caption{padding:28px 0 24px!important}'
    . '.tj-home-sub{font-size:15px;margin-bottom:16px}'
    . 'body.tj360-home-new .search_jobs{display:flex!important;flex-direction:column;gap:0}'
    . 'body.tj360-home-new .search_jobs>div{width:100%!important;max-width:none!important;border-bottom:1px solid #e5e7eb}'
    . 'body.tj360-home-new .search_jobs input,body.tj360-home-new .search_jobs select{height:48px!important;font-size:16px!important}'
    . '.tj-home-chips{flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start;width:100%;padding-bottom:4px;-webkit-overflow-scrolling:touch}'
    . 'body.tj360-home-new #job-posting-section article.job_listing{width:100%!important;flex:0 0 100%!important;padding:14px!important}'
    . 'body.tj360-home-new #job-posting-section figure.company-logo,body.tj360-home-new #job-posting-section figure.company-logo img{width:46px!important;height:46px!important;flex-basis:46px!important}'
    . 'body.tj360-home-new #job-posting-section h2.entry-title{font-size:16px!important}'
    . '}'
    . '</style>';
}, 99 );
""",

    # Site footer (Arun, 22 Nov 2026, design suggestion 2): four short link
    # columns above the copyright bar on every page (popular jobs, remote and
    # cities, free tools and guides, about), so visitors and Google can reach
    # every section from any page. Links are the main menu's own pages. Live.
    # Colours: charcoal with green headings (Arun's pick, option 4); the
    # copyright bar and the policy line below take the same darker charcoal.
    "TJ360 - site footer links": r"""
if ( ! function_exists( 'tj360_footer_on' ) ) {
    function tj360_footer_on() {
        // Live on every page (Arun, 22 Nov 2026: "go live"). ?oldlook=1 hides it.
        return ! is_admin() && ! wp_doing_ajax() && ! is_feed() && ! isset( $_GET['oldlook'] );
    }
    function tj360_footer_html() {
        $cols = array(
            'Popular jobs' => array( '/category/software-engineering/' => 'Software Engineering', '/category/data-science-ai/' => 'Data Science &amp; AI',
                '/category/cloud-devops/' => 'Cloud &amp; DevOps', '/category/full-stack-developer/' => 'Full Stack Developer',
                '/category/qa-automation-testing/' => 'QA &amp; Automation', '/category/off-campus-drives-2026/' => 'Off-Campus Drives 2026' ),
            'Remote &amp; cities' => array( '/job-category/worldwide-remote-jobs/' => 'Worldwide Remote Jobs', '/category/remote-tech-jobs/' => 'Remote Jobs',
                '/category/bangalore-tech-jobs/' => 'Bangalore', '/category/hyderabad-tech-jobs/' => 'Hyderabad',
                '/category/pune-tech-jobs/' => 'Pune', '/jobs-by-city/' => 'All cities' ),
            'Free tools &amp; guides' => array( '/in-hand-salary-calculator/' => 'In-Hand Salary Calculator', '/tech-salary-calculator/' => 'CTC Hike Calculator',
                '/cv-builder/' => 'ATS CV Builder', '/category/career-guide/' => 'Career Guides', '/salary-tools/' => 'All salary tools' ),
        );
        $o = '<div class="tj360-foot google-anno-skip"><div class="tj360-foot-in">';
        $o .= '<div class="tj360-foot-col tj360-foot-brand"><div class="tj360-foot-name">TechJobs360</div>'
            . '<p>A worldwide tech career hub: new jobs from company career pages every day, free career guides and salary tools. Always free for job seekers.</p>'
            . '<p><a href="' . esc_url( home_url( '/about-us/' ) ) . '">About us</a> &middot; <a href="' . esc_url( home_url( '/contact/' ) ) . '">Contact</a> &middot; '
            . '<a href="' . esc_url( home_url( '/editorial-standards/' ) ) . '">Editorial standards</a></p>'
            . '<p><a href="mailto:hello@techjobs360.com">hello@techjobs360.com</a></p></div>';
        foreach ( $cols as $head => $links ) {
            $o .= '<div class="tj360-foot-col"><div class="tj360-foot-h">' . $head . '</div><ul>';
            foreach ( $links as $u => $t ) { $o .= '<li><a href="' . esc_url( home_url( $u ) ) . '">' . $t . '</a></li>'; }
            $o .= '</ul></div>';
        }
        return $o . '</div></div>';
    }
}
add_action( 'template_redirect', function () {
    if ( ! tj360_footer_on() ) { return; }
    ob_start( function ( $html ) {
        return preg_replace( '~<footer id="colophon"~', tj360_footer_html() . '<footer id="colophon"', $html, 1 );
    } );
}, 3 );
add_action( 'wp_head', function () {
    if ( ! tj360_footer_on() ) { return; }
    echo '<style id="tj360-foot">'
    . '.tj360-foot{background:#1f2937;color:#d1d5db;padding:40px 16px 28px;margin-top:24px}'
    . '.tj360-foot-in{max-width:1170px;margin:0 auto;display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:28px}'
    . '.tj360-foot-name{color:#fff;font-weight:800;font-size:20px;margin-bottom:8px}'
    . '.tj360-foot p{font-size:14px!important;line-height:1.6!important;color:#d1d5db!important;margin:0 0 10px!important}'
    . '.tj360-foot-h{color:#4ade80;font-weight:700;font-size:14px;text-transform:uppercase;letter-spacing:.06em;margin-bottom:10px}'
    . '.tj360-foot ul{list-style:none;margin:0;padding:0}.tj360-foot li{margin:0 0 8px;padding:0}'
    . '.tj360-foot a{color:#e5e7eb!important;text-decoration:none!important;font-size:14px}'
    . '.tj360-foot-brand a{color:#4ade80!important}'
    . '.tj360-foot a:hover{color:#4ade80!important;text-decoration:underline!important}'
    . '#colophon .footer-b{background:#111827!important;border-top:1px solid #374151}'
    . '#colophon .footer-b,#colophon .footer-b a{color:#d1d5db!important}'
    . '.tj360-legal{background:#111827!important;color:#d1d5db!important}.tj360-legal a{color:#d1d5db!important}.tj360-legal a:hover{color:#4ade80!important}'
    . '@media(max-width:900px){.tj360-foot-in{grid-template-columns:1fr 1fr}.tj360-foot-brand{grid-column:1/-1}}'
    . '@media(max-width:420px){.tj360-foot{padding:30px 14px 20px}.tj360-foot-in{gap:20px 14px}.tj360-foot a{font-size:13.5px}}'
    . '</style>';
}, 99 );
""",

    # Job list pages (Arun, 22 Nov 2026, design suggestion 4): /jobs/ and the
    # category pages get the same calm look as the job and home pages. Grey
    # instead of purple; on /jobs/ no banner picture, a compact search box and
    # job-type pills, and the home page's compact cards; on category pages the
    # filter row stays at the top while scrolling (one swipeable row on phones)
    # and the card buttons are green like the rest of the site. Live.
    # Sidebar tidy (Arun, 13 Dec 2026, from a phone screenshot of /jobs/):
    # on phones the sidebar stacks under the jobs and reads as a second footer.
    # Stage 1: the nav-menu widget "Company & Legal" was installed twice
    # (#nav_menu-6 and #nav_menu-4, identical links) and two block widgets
    # (#block-5, #block-6) were empty headings holding open blank space; the
    # home page call-to-action strip held three more empty list widgets
    # (#block-18/19/20). All hidden. No link is lost: every policy link also
    # sits in the .tj360-legal strip at the very bottom of each page.
    # Stage 2: the remaining widgets get footer-sized type instead of
    # body-sized, 44 px link rows instead of ~130 px, the blurb no longer
    # overflows the right edge, the logo box is tightened, and Google's
    # auto-ad word annotations are kept out of the sidebar (they were turning
    # "job" and "career" into ad links and injecting a Browse Careers button).
    # Undo: ?oldlook=1, or deactivate the snippet.
    "TJ360 - sidebar tidy: no duplicate or empty widgets": r"""
if ( ! function_exists( 'tj360_side_on' ) ) {
    function tj360_side_on() {
        return ! is_admin() && ! wp_doing_ajax() && ! is_feed() && ! isset( $_GET['oldlook'] );
    }
}
// Keep Google's auto-ad word annotations out of the sidebar, the same way the
// header and footer are already marked.
add_action( 'template_redirect', function () {
    if ( ! tj360_side_on() ) { return; }
    ob_start( function ( $html ) {
        return preg_replace(
            '~<aside id="secondary" class="widget-area~',
            '<aside id="secondary" data-google-anno-skip="true" class="google-anno-skip widget-area',
            $html, 1
        );
    } );
}, 4 );
add_action( 'wp_head', function () {
    if ( ! tj360_side_on() ) { return; }
    echo '<style id="tj360-side-tidy">'
       /* --- stage 1: duplicate and empty widgets --- */
       . '#secondary #nav_menu-6{display:none!important}'
       . '#secondary #block-5,#secondary #block-6{display:none!important}'
       . '#cta-section #block-18,#cta-section #block-19,#cta-section #block-20{display:none!important}'
       . '#secondary .widget_block:has(> .wp-block-group .wp-block-heading:empty){display:none!important}'
       /* --- stage 2: footer-sized type, tight rows, no overflow --- */
       . '#secondary{overflow-wrap:break-word;word-break:normal}'
       . '#secondary p,#secondary li,#secondary a{overflow-wrap:anywhere}'
       . '#secondary .widget{margin:0 0 22px!important;padding:0!important}'
       . '#secondary .widget-title{font-size:13px!important;font-weight:700!important;'
       . 'text-transform:uppercase!important;letter-spacing:.07em!important;color:#64748b!important;'
       . 'margin:0 0 6px!important;padding:0 0 6px!important;border-bottom:1px solid #e2e8f0!important}'
       /* the search widget's own label is a block label, not a .widget-title */
       . '#secondary .wp-block-search__label{font-size:13px!important;font-weight:700!important;'
       . 'text-transform:uppercase!important;letter-spacing:.07em!important;color:#64748b!important;'
       . 'display:block!important;margin:0 0 6px!important;padding:0 0 6px!important;'
       . 'border-bottom:1px solid #e2e8f0!important}'
       . '#secondary .widget_nav_menu ul{list-style:none!important;margin:0!important;padding:0!important}'
       . '#secondary .widget_nav_menu li{margin:0!important;padding:0!important;border:0!important;'
       . 'border-bottom:1px solid #eef2f7!important}'
       . '#secondary .widget_nav_menu li:last-child{border-bottom:0!important}'
       . '#secondary .widget_nav_menu li a{display:block!important;padding:11px 0!important;'
       . 'font-size:14.5px!important;line-height:1.35!important;color:#334155!important;text-decoration:none!important}'
       . '#secondary .widget_nav_menu li a:hover{color:#16a34a!important}'
       . '#secondary .widget_text p,#secondary .widget_block p{font-size:14px!important;line-height:1.6!important;'
       . 'color:#475569!important;margin:0 0 10px!important}'
       /* logo widget: smaller, less white space around it */
       . '#secondary .widget_media_image{text-align:left!important}'
       . '#secondary .widget_media_image img{max-width:170px!important;height:auto!important;'
       . 'background:#fff;border-radius:10px;padding:8px!important;box-shadow:0 1px 3px rgba(15,23,42,.06)}'
       /* any annotation Google already injected here stops looking like a link */
       . '#secondary .google-anno{color:inherit!important;text-decoration:none!important;'
       . 'background:none!important;border:0!important}'
       . '#secondary .google-auto-placed{display:none!important}'
       . '</style>';
}, 99 );
""",


    "TJ360 - job lists new look": r"""
if ( ! function_exists( 'tj360_lists_new_on' ) ) {
    function tj360_lists_new_on() {
        // Live (Arun, 23 Nov 2026: "go live 4"). ?oldlook=1 shows the old look.
        return ( is_page( 'jobs' ) || is_category() || is_tax( 'job_listing_category' ) ) && ! isset( $_GET['oldlook'] );
    }
}
add_filter( 'body_class', function ( $c ) { if ( tj360_lists_new_on() ) { $c[] = 'tj360-list-new'; } return $c; } );
add_action( 'wp_head', function () {
    if ( ! tj360_lists_new_on() ) { return; }
    $b = 'body.tj360-list-new';
    echo '<style id="tj360-list-new">'
    . $b . '{background:#f4f6f8!important}'
    . $b . '.page .post-thumbnail{display:none!important}'
    . $b . ' .job_filters{background:#fff!important;border:1px solid #e5e7eb!important;border-radius:14px!important;padding:14px!important;margin:0 0 18px!important;box-shadow:none!important}'
    . $b . ' .job_filters .search_jobs{display:flex!important;flex-wrap:wrap;gap:10px;padding:0!important;background:none!important}'
    . $b . ' .job_filters .search_jobs>div{flex:1 1 200px;width:auto!important;margin:0!important;padding:0!important;float:none!important}'
    . $b . ' .job_filters .search_jobs input[type=text],' . $b . ' .job_filters .search_jobs select:not(.select2-hidden-accessible){height:46px!important;border:1px solid #e5e7eb!important;border-radius:10px!important;font-size:16px!important;padding:0 12px!important;width:100%!important;background:#fff!important}'
    . $b . ' .job_filters .search_jobs label{position:absolute!important;left:-9999px!important}'
    . $b . ' .job_filters .search_submit input,' . $b . ' .job_filters .search_submit button{height:46px!important;border-radius:10px!important;background:#16a34a!important;color:#fff!important;border:0!important;padding:0 22px!important;font-weight:700!important}'
    . $b . ' .job_filters ul.job_types{display:flex!important;flex-wrap:wrap;gap:8px;margin:12px 0 0!important;padding:0!important;border:0!important;background:none!important}'
    . $b . ' .job_filters ul.job_types li{list-style:none!important;margin:0!important;padding:0!important;border:0!important;width:auto!important;float:none!important}'
    . $b . ' .job_filters ul.job_types label{display:inline-flex!important;align-items:center;gap:6px;border:1px solid #e5e7eb;border-radius:999px;padding:6px 12px!important;font-size:13px!important;background:#fff;cursor:pointer}'
    . $b . ' .job_filters .showing_jobs{font-size:13px!important;color:#64748b!important;background:none!important;border:0!important;padding:10px 0 0!important}'
    . $b . ' div.job_listings article.job_listing{display:flex!important;flex-direction:row!important;text-align:left!important;align-items:center!important;gap:14px;padding:16px 18px!important;border:1px solid #e5e7eb!important;border-radius:14px!important;background:#fff!important;box-shadow:none!important;min-height:0!important;height:auto!important;margin:0 0 12px!important}'
    . $b . ' div.job_listings article.job_listing:hover{border-color:#16a34a!important}'
    . $b . ' div.job_listings figure.company-logo{width:52px!important;height:52px!important;flex:0 0 52px!important;margin:0!important;padding:0!important}'
    . $b . ' div.job_listings figure.company-logo img{width:52px!important;height:52px!important;object-fit:contain;border:1px solid #eef0f3;border-radius:10px;background:#fff}'
    . $b . ' div.job_listings .job-title-wrap{flex:1;min-width:0;padding:0!important;margin:0!important;text-align:left!important}'
    // Card titles (Arun, 15 Dec 2026: "why the title font is so thick"). Weight
    // 700 in near-black made every card shout; 600 in the brand navy with a
    // slight negative tracking reads as a headline but lets the company name,
    // location and chips breathe. Green on hover matches the site's accent.
    . $b . ' div.job_listings h2.entry-title{font-size:17px!important;line-height:1.35!important;margin:0 0 3px!important;font-weight:600!important;letter-spacing:-.012em!important}'
    . $b . ' div.job_listings h2.entry-title a{color:#15325c!important;text-decoration:none!important;transition:color .15s ease}'
    . $b . ' div.job_listings h2.entry-title a:hover{color:#16a34a!important}'
    . $b . ' div.job_listings .company-name{font-size:14px!important;color:#475569!important;margin:0!important;padding:0!important;border:0!important}'
    . $b . ' div.job_listings .company-name::before{content:none!important}'
    . $b . ' div.job_listings .entry-meta{display:flex!important;flex-wrap:wrap;align-items:center;gap:10px;margin:6px 0 0!important;padding:0!important;border:0!important;font-size:13px!important;color:#64748b!important}'
    . $b . ' div.job_listings .entry-meta li.job-type{font-size:11px!important;padding:2px 9px!important;margin:0!important;line-height:1.6!important}'
    . $b . ' .tj360c .tj360c-filters{position:sticky;top:0;z-index:40;background:#f4f6f8;padding:10px 0!important;margin:0 0 14px!important}'
    . $b . ' .tj360c .tj360c-filter.is-current{background:#16a34a!important;border-color:#16a34a!important;color:#fff!important}'
    . $b . ' .tj360c .tj360c-card{border-radius:14px;border-color:#e5e7eb}'
    . $b . ' .tj360c .tj360c-card:hover{border-color:#16a34a}'
    . $b . ' .tj360c .tj360c-btn{background:#16a34a!important;border-radius:10px!important}'
    . $b . ' .tj360c .tj360c-btn:hover{background:#15803d!important}'
    . '@media(max-width:640px){'
    . $b . ' .job_filters .search_jobs>div{flex:1 1 100%}'
    . $b . ' .job_filters ul.job_types{gap:6px}'
    . $b . ' .job_filters ul.job_types label{white-space:nowrap;font-size:12.5px!important;padding:5px 10px!important}'
    . $b . ' .job_filters{padding:12px!important}'
    . $b . ' div.job_listings article.job_listing{padding:14px!important}'
    . $b . ' div.job_listings figure.company-logo,' . $b . ' div.job_listings figure.company-logo img{width:46px!important;height:46px!important;flex-basis:46px!important}'
    . $b . ' .tj360c .tj360c-filters{flex-wrap:nowrap!important;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none}'
    . $b . ' .tj360c .tj360c-filters::-webkit-scrollbar{display:none}'
    . $b . ' .tj360c .tj360c-filter{flex:0 0 auto;white-space:nowrap;padding:9px 14px!important}'
    . '}'
    . '</style>';
}, 99 );
""",

    # Ads plan (Arun, 22 Nov 2026). Same ad unit, better places:
    #  * job page: the ad after the job moves inside the description, after its
    #    first section (before the second heading); the bottom ad stays;
    #  * home page: one ad in "Latest jobs" after the 6th job, one before
    #    "Latest Articles";
    #  * category pages: the right-column ad stays in view while scrolling on
    #    desktop (in-list ads every 8 jobs: snippets/category_job_cards.php).
    # Never next to an Apply button; every box keeps its "Advertisement" label. Live.
    "TJ360 - ads plan": r"""
if ( ! function_exists( 'tj360_ads_plan_on' ) ) {
    function tj360_ads_plan_on() { return ! isset( $_GET['oldlook'] ); }   // live 23 Nov 2026
    function tj360_ads_plan_box( $extra ) {
        return '<div class="tj360-ad-slot ' . esc_attr( $extra ) . '"><span class="tj360-ad-label">Advertisement</span>'
             . '<ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-8459363476525914" data-ad-slot="8878282853"'
             . ' data-ad-format="auto" data-full-width-responsive="true"></ins>'
             . '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>';
    }
    function tj360_ads_plan_job( $html ) {
        if ( ! preg_match( '~<div class="tj360-ad-slot tj360-ad-slot-leaderboard">.*?</script>\s*</div>~s', $html, $m, PREG_OFFSET_CAPTURE ) ) { return $html; }
        $ad = $m[0][0];
        $d  = strpos( $html, '<div class="job_description' );
        $e  = $d !== false ? strpos( $html, '<div class="job_application', $d ) : false;
        if ( false === $d ) { return $html; }
        $desc = substr( $html, $d, ( false !== $e ? $e : $d + 200000 ) - $d );
        $pos  = null;
        if ( preg_match_all( '~<h[23][^>]*>~', $desc, $h, PREG_OFFSET_CAPTURE ) && count( $h[0] ) >= 2 ) {
            $pos = $d + $h[0][1][1];
        } elseif ( preg_match_all( '~</p>~', $desc, $p, PREG_OFFSET_CAPTURE ) && count( $p[0] ) >= 3 ) {
            $pos = $d + $p[0][2][1] + 4;
        }
        if ( null === $pos ) { return $html; }
        $box  = str_replace( 'tj360-ad-slot-leaderboard', 'tj360-ad-slot-leaderboard tj360-ad-mid', $ad );
        $html = substr( $html, 0, $pos ) . $box . substr( $html, $pos );
        return substr( $html, 0, $m[0][1] ) . substr( $html, $m[0][1] + strlen( $ad ) );
    }
    function tj360_ads_plan_home( $html ) {
        $start = strpos( $html, 'id="job-posting-section"' );
        if ( false === $start ) { return $html; }
        $at = $start;
        for ( $n = 0; $n < 6; $n++ ) {
            $at = strpos( $html, '</article>', $at );
            if ( false === $at ) { return $html; }
            $at += 10;
        }
        $html = substr( $html, 0, $at ) . tj360_ads_plan_box( 'tj360-home-ad' ) . substr( $html, $at );
        return preg_replace( '~(<section[^>]*id="blog-section")~', tj360_ads_plan_box( 'tj360-home-ad tj360-home-ad-2' ) . '$1', $html, 1 );
    }
}
add_action( 'template_redirect', function () {
    if ( ! tj360_ads_plan_on() ) { return; }
    if ( is_singular( 'job_listing' ) ) { ob_start( 'tj360_ads_plan_job' ); }
    elseif ( is_front_page() ) { ob_start( 'tj360_ads_plan_home' ); }
}, 0 );
add_action( 'wp_head', function () {
    if ( ! tj360_ads_plan_on() ) { return; }
    echo '<style id="tj360-ads-plan">'
    . '.tj360-ad-mid{margin:26px 0!important}'
    . '.tj360-home-ad{flex:0 0 100%!important;width:100%!important;background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:10px;margin:0 0 12px!important}'
    . '.tj360-home-ad-2{max-width:1170px;margin:0 auto 24px!important}'
    . '@media(min-width:1000px){.tj360c .tj360c-side{align-self:stretch!important}.tj360c .tj360c-ad-side{position:sticky;top:16px}}'
    . '</style>';
}, 99 );
""",

    # Clearer job cards (Arun, 23 Nov 2026, design suggestion 5): a green "New"
    # tag for jobs under 24 hours old, pay when the job states it, "2 h ago"
    # instead of a date, and a real place instead of "Anywhere" (the theme
    # was getting an empty location; long ATS places such as "Sanand - 303A -
    # AT/SSD/MOD, India" are shortened to "Sanand, India"; remote jobs say
    # "Remote"). Home, /jobs/ and job pages here; category cards in
    # snippets/category_job_cards.php. Live.
    "TJ360 - clearer job cards": r"""
if ( ! function_exists( 'tj360_cards_plus_on' ) ) {
    function tj360_cards_plus_on() {   // live 23 Nov 2026; ?oldlook=1 shows the old cards
        if ( isset( $_GET['oldlook'] ) ) { return false; }
        return ! ( isset( $_SERVER['HTTP_REFERER'] ) && false !== strpos( $_SERVER['HTTP_REFERER'], 'oldlook=1' ) );
    }
    // One compiled country regex per request, not 60 preg_match calls per card.
    // The first attempt at this (15 Dec 2026) ran the full eligibility scan,
    // description included, for every card on the page and took the site to a
    // 500; this version only ever looks at the location string and the slug,
    // both short. Live since 15 Dec 2026; ?oldlook=1 shows the plain "Remote" again.
    function tj360_country_rx() {
        static $rx = null, $map = null;
        if ( null !== $rx ) { return array( $rx, $map ); }
        $rx = ''; $map = array();
        if ( function_exists( 'tj360_country_table' ) ) {
            $alts = array();
            foreach ( tj360_country_table() as $name => $meta ) {
                $alts[] = preg_quote( $name, '~' );
                $map[ $name ] = $meta;
            }
            if ( $alts ) { $rx = '~\b(' . implode( '|', $alts ) . ')\b~'; }
        }
        return array( $rx, $map );
    }
    function tj360_remote_country( $loc, $post = null ) {
        if ( isset( $_GET['oldlook'] ) ) { return ''; }
        list( $rx, $map ) = tj360_country_rx();
        if ( ! $rx ) { return ''; }
        // The stored location is authoritative: a sample of 100 live listings on
        // 15 Dec 2026 showed every remote job carries its country there
        // ("Remote (Mexico)", "Remote (United States)"). The slug is only read
        // when the location names no country, because a country word in a slug
        // can come from a company or market name and would read as a restriction.
        $loc  = (string) $loc;
        $find = function ( $text ) use ( $rx, $map ) {
            $out = array();
            if ( preg_match_all( $rx, strtolower( $text ), $m ) ) {
                foreach ( $m[1] as $name ) {
                    if ( isset( $map[ $name ] ) ) { $out[ $map[ $name ][0] ] = $map[ $name ][1]; }
                }
            }
            return $out;
        };
        $found = $find( $loc );
        if ( ! $found && $post ) {
            $slug  = is_object( $post ) ? $post->post_name : get_post_field( 'post_name', $post );
            $found = $find( str_replace( '-', ' ', (string) $slug ) );
        }
        if ( ! $found ) { return ''; }
        // The feed importer caps the country list, so a capped list must not be
        // read out as an exact count: "3 countries only" would be a false claim
        // about a role open to twenty.
        // Never put a number on a multi-country list. Jobs imported before
        // 15 Dec 2026 had their country list cut to three with no marker, so a
        // count would claim a role open to twenty is restricted to three. The
        // job page itself names the countries; the card only has to warn.
        $found = array_values( $found );
        if ( count( $found ) > 1 ) { return 'some countries only'; }
        return preg_replace( '~^the\s+~i', '', $found[0] ) . ' only';
    }
    function tj360_short_location( $loc, $remote = false, $post = null ) {
        $loc = trim( (string) $loc );
        if ( ':' === $loc ) { $loc = ''; }
        if ( $remote || preg_match( '~^\s*remote\b~i', $loc ) ) {
            $where = tj360_remote_country( $loc, $post );
            return $where ? 'Remote - ' . $where : 'Remote';
        }
        if ( '' === $loc ) { return ''; }
        $country = '';
        $head    = $loc;
        if ( false !== strrpos( $loc, ',' ) ) { $country = trim( substr( $loc, strrpos( $loc, ',' ) + 1 ) ); $head = trim( substr( $loc, 0, strrpos( $loc, ',' ) ) ); }
        $parts = preg_split( '~\s+[-\x{2013}|/]\s+~u', $head );
        $city  = trim( $parts[0] );
        if ( $city && $country && 0 !== strcasecmp( $city, $country ) ) { return $city . ', ' . $country; }
        return $city ? $city : $country;
    }
    function tj360_is_new( $post ) { return ( time() - (int) get_post_time( 'U', true, $post ) ) < DAY_IN_SECONDS; }
    function tj360_age_label( $post ) {
        $d = time() - (int) get_post_time( 'U', true, $post );
        if ( $d < HOUR_IN_SECONDS ) { return max( 1, (int) floor( $d / 60 ) ) . ' min ago'; }
        if ( $d < DAY_IN_SECONDS ) { return (int) floor( $d / HOUR_IN_SECONDS ) . ' h ago'; }
        if ( $d < 30 * DAY_IN_SECONDS ) { return (int) floor( $d / DAY_IN_SECONDS ) . ' d ago'; }
        return get_the_date( 'j M Y', $post );
    }
    function tj360_pay_label( $post ) {
        if ( ! function_exists( 'tj360_jp_salary' ) ) { return ''; }
        $pay = get_post_meta( $post->ID, '_job_salary', true );
        $s   = tj360_jp_salary( $pay ? $pay : wp_strip_all_tags( substr( (string) $post->post_content, 0, 4000 ) ) );
        if ( ! $s ) { return ''; }
        $inr = ( 'INR' === $s['currency'] );
        $sym = $inr ? "\xE2\x82\xB9" : '$';
        $f   = function ( $n ) use ( $inr ) {
            $t = function ( $x ) { return rtrim( rtrim( number_format( $x, 1, '.', '' ), '0' ), '.' ); };
            if ( $inr && $n >= 100000 ) { return $t( $n / 100000 ) . 'L'; }
            if ( $n >= 1000 ) { return $t( $n / 1000 ) . 'k'; }
            return $t( $n );
        };
        $v     = $s['value'];
        $units = array( 'HOUR' => '/hr', 'MONTH' => '/mo', 'YEAR' => '/yr' );
        $u     = isset( $units[ $v['unitText'] ] ) ? $units[ $v['unitText'] ] : '';
        return isset( $v['minValue'] ) ? $sym . $f( $v['minValue'] ) . "\xE2\x80\x93" . $sym . $f( $v['maxValue'] ) . $u : $sym . $f( $v['value'] ) . $u;
    }
    function tj360_card_extras( $html ) {
        // The theme adds " (Remote)" after a remote job's place, so "Remote" read
        // "Remote (Remote)". Since 15 Dec 2026 the place can also carry the
        // country ("Remote - Mexico only"), so keep whatever came first.
        $html = preg_replace( '~(\bRemote(?:\s*-\s*[^<(]{1,40}?)?)\s*\(Remote\)~', '$1', $html );
        return preg_replace_callback( '~(<article class="post-(\d+) [^"]*job_listing[^"]*"[^>]*>.*?<div class="entry-meta">)~s', function ( $m ) {
            $post = get_post( (int) $m[2] );
            if ( ! $post ) { return $m[1]; }
            $x = '';
            if ( tj360_is_new( $post ) ) { $x .= '<span class="tj-new">New</span>'; }
            $pay = tj360_pay_label( $post );
            if ( $pay ) { $x .= '<span class="tj-pay">' . esc_html( $pay ) . '</span>'; }
            $x .= '<span class="tj-ago">' . esc_html( tj360_age_label( $post ) ) . '</span>';
            return $m[1] . $x;
        }, $html );
    }
}
add_filter( 'the_job_location', function ( $loc, $post = null ) {
    if ( ! tj360_cards_plus_on() ) { return $loc; }
    $post = get_post( $post );
    if ( ! $post ) { return $loc; }
    $raw   = get_post_meta( $post->ID, '_job_location', true );
    $short = tj360_short_location( $raw ? $raw : $loc, '1' === (string) get_post_meta( $post->ID, '_remote_position', true ), $post );
    return $short ? $short : $loc;
}, PHP_INT_MAX, 2 );
add_filter( 'job_manager_get_listings_result', function ( $result ) {
    if ( tj360_cards_plus_on() && ! empty( $result['html'] ) ) { $result['html'] = tj360_card_extras( $result['html'] ); }
    return $result;
}, 20 );
add_action( 'template_redirect', function () {
    if ( tj360_cards_plus_on() && ( is_front_page() || is_page( 'jobs' ) ) ) { ob_start( 'tj360_card_extras' ); }
}, 5 );
add_action( 'wp_head', function () {
    if ( ! tj360_cards_plus_on() ) { return; }
    echo '<style id="tj360-cards-plus">'
    . '.tj-new{display:inline-block;background:#dcfce7;color:#166534;font-weight:700;font-size:11px;letter-spacing:.03em;border-radius:999px;padding:2px 9px;line-height:1.6}'
    . '.tj-pay{display:inline-block;color:#0f172a;font-weight:700;font-size:13px}'
    . '.tj-ago{display:inline-block;color:#64748b;font-size:12.5px}'
    . '.tj360c .tj360c-chip.tj-new{background:#dcfce7;color:#166534;border-color:#bbf7d0}'
    . '.tj360c .tj360c-chip.tj-pay{background:#f8fafc;color:#0f172a;font-weight:700}'
    . '</style>';
}, 99 );
""",

    # Home articles + free tools (Arun, 23 Nov 2026, design suggestion 10): the
    # theme's three tall article blocks (about 1,650 px on a phone) become four
    # compact photo cards with reading time - the newest career guides - and a
    # small "Free tools" strip follows. The section keeps id="blog-section" so
    # the home ad and links placed before it still find it. Cached 30 minutes.
    # Live; ?oldlook=1 shows the theme's block.
    "TJ360 - home articles and tools": r"""
if ( ! function_exists( 'tj360_home_articles_html' ) ) {
    function tj360_home_articles_html() {
        $html = get_transient( 'tj360_home_articles3' );
        if ( is_string( $html ) && $html ) { return $html; }
        $cat  = get_term( 245, 'category' ); // Career Guide, where the daily guides go (career_articles.py)
        if ( ! $cat || is_wp_error( $cat ) ) { $cat = get_category_by_slug( 'career-guide' ); }
        $args = array( 'post_type' => 'post', 'post_status' => 'publish', 'posts_per_page' => 4, 'no_found_rows' => true,
                       'ignore_sticky_posts' => true, 'meta_query' => array( array( 'key' => '_thumbnail_id', 'compare' => 'EXISTS' ) ) );
        if ( $cat ) { $args['cat'] = $cat->term_id; }
        $q = new WP_Query( $args );
        if ( ! $q->posts ) { return ''; }
        $o = '<section id="blog-section" class="article-section tj-art google-anno-skip"><div class="container"><div class="tj-art-top"><h2 class="section-title">Latest career guides</h2>'
           . '<a class="tj-art-all" href="' . esc_url( $cat ? get_category_link( $cat ) : home_url( '/blog/' ) ) . '">All guides &rarr;</a></div><div class="tj-art-list">';
        foreach ( $q->posts as $p ) {
            $words = str_word_count( wp_strip_all_tags( strip_shortcodes( $p->post_content ) ) );
            $mins  = max( 1, (int) round( $words / 220 ) );
            $label = '';
            foreach ( get_the_category( $p->ID ) as $c ) { if ( (int) $c->term_id !== (int) $cat->term_id ) { $label = $c->name; break; } }
            $img   = get_the_post_thumbnail_url( $p->ID, 'medium' );
            $o .= '<a class="tj-art-card" href="' . esc_url( get_permalink( $p ) ) . '">'
                . ( $img ? '<img src="' . esc_url( $img ) . '" alt="" width="112" height="84" loading="lazy" decoding="async">' : '<span class="tj-art-noimg"></span>' )
                . '<span class="tj-art-txt">' . ( $label ? '<span class="tj-art-cat">' . esc_html( $label ) . '</span>' : '' )
                . '<span class="tj-art-title">' . esc_html( html_entity_decode( get_the_title( $p ), ENT_QUOTES, 'UTF-8' ) ) . '</span>'
                . '<span class="tj-art-meta">' . esc_html( ( $mins >= 2 ? $mins . ' min read · ' : '' ) . get_the_date( 'j M Y', $p ) ) . '</span></span></a>';
        }
        $o .= '</div></div></section>';
        $tools = array(
            array( '/in-hand-salary-calculator/', '&#128176;', 'Salary calculator', 'See your take-home pay from an offer.' ),
            array( '/tech-salary-calculator/', '&#128200;', 'Pay hike calculator', 'Work out your new pay from a % hike.' ),
            array( '/cv-builder/', '&#128196;', 'ATS CV builder', 'Make a clean CV that passes job-site filters.' ),
        );
        $o .= '<section class="tj-tools google-anno-skip" aria-label="Free tools"><div class="container"><h2 class="section-title">Free tools</h2><div class="tj-tools-list">';
        foreach ( $tools as $t ) {
            $o .= '<a class="tj-tool" href="' . esc_url( home_url( $t[0] ) ) . '"><span class="tj-tool-ic" aria-hidden="true">' . $t[1] . '</span><span><span class="tj-tool-n">' . esc_html( $t[2] ) . '</span><span class="tj-tool-d">' . esc_html( $t[3] ) . '</span></span></a>';
        }
        $o .= '</div></div></section>';
        set_transient( 'tj360_home_articles3', $o, 30 * MINUTE_IN_SECONDS );
        return $o;
    }
}
add_action( 'template_redirect', function () {
    if ( ! is_front_page() || isset( $_GET['oldlook'] ) || is_admin() || wp_doing_ajax() ) { return; }
    ob_start( function ( $html ) {
        $new = tj360_home_articles_html();
        if ( ! $new ) { return $html; }
        return preg_replace( '~<section[^>]*id="blog-section"[^>]*>.*?</section>~s', str_replace( '$', '\\$', $new ), $html, 1 );
    } );
}, 5 );
add_action( 'save_post_post', function () { delete_transient( 'tj360_home_articles3' ); } );
add_action( 'wp_head', function () {
    if ( ! is_front_page() || isset( $_GET['oldlook'] ) ) { return; }
    echo '<style id="tj-art">'
    . '.tj-art .tj-art-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:14px}'
    . '.tj-art .section-title,.tj-tools .section-title{margin:0!important;font-size:22px!important;text-align:left!important}'
    . '.tj-art-all{font-weight:700;color:#15803d!important;white-space:nowrap;text-decoration:none!important}'
    . '.tj-art-list{display:grid;grid-template-columns:1fr;gap:10px}'
    . '.tj-art-card{display:flex;gap:12px;align-items:flex-start;padding:10px;border:1px solid #e5e7eb;border-radius:12px;background:#fff;text-decoration:none!important}'
    . '.tj-art-card:hover{border-color:#16a34a}'
    . '.tj-art-card img,.tj-art-noimg{width:112px;height:84px;flex:0 0 112px;border-radius:8px;object-fit:cover;background:#f1f5f9}'
    . '.tj-art-txt{display:flex;flex-direction:column;min-width:0;gap:3px}'
    . '.tj-art-cat{font-size:11.5px;font-weight:800;text-transform:uppercase;letter-spacing:.05em;color:#15803d}'
    . '.tj-art-title{font-weight:700;font-size:15.5px;line-height:1.35;color:#0f172a;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}'
    . '.tj-art-meta{font-size:12.5px;color:#64748b}'
    . '.tj-tools{padding:6px 0 34px}.tj-tools .section-title{margin-bottom:14px!important}'
    . '.tj-tools-list{display:grid;grid-template-columns:1fr;gap:10px}'
    . '.tj-tool{display:flex;gap:12px;align-items:center;padding:14px;border-radius:12px;background:#f0fdf4;border:1px solid #bbf7d0;text-decoration:none!important}'
    . '.tj-tool-ic{font-size:24px;line-height:1}.tj-tool-n{display:block;font-weight:800;color:#14532d;font-size:15.5px}.tj-tool-d{display:block;font-size:13px;color:#334155}'
    . '@media(min-width:760px){.tj-art-list{grid-template-columns:1fr 1fr}.tj-tools-list{grid-template-columns:repeat(3,1fr)}}'
    . '</style>';
}, 99 );
""",

    # Phone search icon (Arun, 23 Nov 2026, design suggestion 6): a magnifier
    # beside the menu button on phones and tablets. A tap opens a one-line job
    # search under the header that goes to /jobs/ with the words filled in.
    # Shown only where the menu button is shown. Live; ?oldlook=1 hides it.
    "TJ360 - phone search icon": r"""
add_action( 'wp_footer', function () {
    if ( isset( $_GET['oldlook'] ) || is_admin() ) { return; }
    $action = esc_url( home_url( '/jobs/' ) );
    ?>
<style id="tj-ms">
.tj-ms-btn{display:none;width:40px;height:40px;margin-right:6px;padding:0;border:0;background:transparent;align-items:center;justify-content:center;cursor:pointer;color:#0f172a}
.tj-ms-on .tj-ms-btn{display:inline-flex}
.tj-ms-panel{display:none;padding:10px 15px 12px;background:#fff;border-bottom:1px solid #e5e7eb}
.tj-ms-panel.open{display:block}
.tj-ms-panel form{display:flex;gap:8px;margin:0}
.tj-ms-panel input{flex:1;min-width:0;height:44px;padding:0 12px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px}
.tj-ms-panel button{height:44px;padding:0 16px;border:0;border-radius:10px;background:#16a34a;color:#fff;font-weight:700;font-size:15px}
</style>
<script>
(function(){
  var tb = document.querySelector('#masthead .toggle-btn'), wrap = document.querySelector('#masthead .menu-wrap'), hm = document.querySelector('#masthead .header-main');
  if (!tb || !wrap || !hm || document.querySelector('.tj-ms-btn')) return;
  var b = document.createElement('button');
  b.type = 'button'; b.className = 'tj-ms-btn'; b.setAttribute('aria-label', 'Search jobs'); b.setAttribute('aria-expanded', 'false');
  b.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>';
  wrap.insertBefore(b, wrap.firstChild);
  var p = document.createElement('div');
  p.className = 'tj-ms-panel google-anno-skip';
  p.innerHTML = '<form role="search" action="<?php echo $action; ?>" method="get"><input type="search" name="search_keywords" placeholder="Job title, skill or company" aria-label="Search jobs" enterkeyhint="search"><button type="submit">Search</button></form>';
  hm.parentNode.insertBefore(p, hm.nextSibling);
  function sync(){ document.documentElement.classList.toggle('tj-ms-on', getComputedStyle(tb).display !== 'none'); }
  sync(); window.addEventListener('resize', sync);
  b.addEventListener('click', function(){ var o = p.classList.toggle('open'); b.setAttribute('aria-expanded', o ? 'true' : 'false'); if (o) { p.querySelector('input').focus(); } });
})();
</script>
    <?php
}, 50 );
""",

    # Get jobs like this (Arun, 23 Nov 2026, design suggestion 8): one clean box
    # after the similar jobs with the two ways that really deliver jobs - the
    # Telegram channel and the job's category page. It replaces the old email
    # card from snippet #206, whose sign-ups were only stored and never mailed,
    # and whose "15,000+" figure could not be backed up. The stored list is kept.
    # Live; ?oldlook=1 shows the old card.
    "TJ360 - get jobs like this box": r"""
add_action( 'single_job_listing_end', function () {
    if ( ! is_singular( 'job_listing' ) || isset( $_GET['oldlook'] ) ) { return; }
    global $post;
    $terms = wp_get_post_terms( $post->ID, 'job_listing_category' );
    $link  = home_url( '/jobs/' ); $label = 'Browse all jobs';
    if ( ! is_wp_error( $terms ) && $terms ) {
        $u = get_term_link( $terms[0] );
        if ( ! is_wp_error( $u ) ) { $link = $u; $label = 'More ' . html_entity_decode( $terms[0]->name, ENT_QUOTES, 'UTF-8' ) . ' jobs'; }
    }
    echo '<section class="tj-like google-anno-skip" aria-label="Get jobs like this"><div class="tj-like-h">Get jobs like this</div>'
       . '<p class="tj-like-p">New tech jobs from around the world are added every day. Get them first on our free Telegram channel.</p>'
       . '<div class="tj-like-btns"><a class="tj-like-tg" href="https://t.me/techjobs360" target="_blank" rel="noopener">Join Telegram channel</a>'
       . '<a class="tj-like-more" href="' . esc_url( $link ) . '">' . esc_html( $label ) . ' &rarr;</a></div></section>';
}, 35 );
add_action( 'wp_head', function () {
    if ( ! is_singular( 'job_listing' ) || isset( $_GET['oldlook'] ) ) { return; }
    echo '<style id="tj-like">'
    . 'body.single-job .tj360-alert-card{display:none!important}'
    . '.tj-like{margin:22px 0 6px;padding:18px;border-radius:14px;background:#f0fdf4;border:1px solid #bbf7d0}'
    . '.tj-like-h{font-size:17px;font-weight:800;color:#14532d;margin:0 0 4px}'
    . '.tj-like-p{font-size:14px!important;color:#334155!important;margin:0 0 14px!important;line-height:1.5}'
    . '.tj-like-btns{display:flex;flex-wrap:wrap;gap:10px}'
    . '.tj-like-btns a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:10px;font-weight:700;font-size:14.5px;text-decoration:none!important}'
    . '.tj-like-tg{background:#16a34a;color:#fff!important}.tj-like-tg:hover{background:#15803d}'
    . '.tj-like-more{background:#fff;color:#14532d!important;border:1px solid #86efac}'
    . '@media(max-width:480px){.tj-like-btns a{flex:1 1 100%}}'
    . '</style>';
}, 99 );
""",

    # Similar jobs (Arun, 23 Nov 2026, design suggestion 3): five small cards
    # with logos at the end of each job page (same job category first, then the
    # newest jobs), replacing the plain "similar roles" text links. Each list is
    # kept for 6 hours so the shared server does not query it on every visit.
    # Live (23 Nov 2026); ?oldlook=1 shows the old links.
    "TJ360 - similar jobs cards": r"""
if ( ! function_exists( 'tj360_similar_on' ) ) {
    function tj360_similar_on() { return is_singular( 'job_listing' ) && ! isset( $_GET['oldlook'] ); }
    function tj360_similar_ids( $post ) {
        $key = 'tj360_sim_' . $post->ID;
        $ids = get_transient( $key );
        if ( is_array( $ids ) ) { return $ids; }
        $terms = wp_get_post_terms( $post->ID, 'job_listing_category', array( 'fields' => 'ids' ) );
        $base  = array( 'post_type' => 'job_listing', 'post_status' => 'publish', 'posts_per_page' => 5, 'fields' => 'ids',
            'no_found_rows' => true, 'post__not_in' => array( $post->ID ), 'orderby' => 'date', 'order' => 'DESC',
            'meta_query' => array( 'relation' => 'OR', array( 'key' => '_filled', 'value' => '1', 'compare' => '!=' ), array( 'key' => '_filled', 'compare' => 'NOT EXISTS' ) ) );
        $ids = array();
        if ( ! is_wp_error( $terms ) && $terms ) {
            $ids = get_posts( $base + array( 'tax_query' => array( array( 'taxonomy' => 'job_listing_category', 'field' => 'term_id', 'terms' => $terms ) ) ) );
        }
        if ( count( $ids ) < 5 ) {
            $more = get_posts( array_merge( $base, array( 'posts_per_page' => 5 - count( $ids ), 'post__not_in' => array_merge( array( $post->ID ), $ids ) ) ) );
            $ids  = array_merge( $ids, $more );
        }
        set_transient( $key, $ids, 6 * HOUR_IN_SECONDS );
        return $ids;
    }
    function tj360_similar_html( $post ) {
        $ids = tj360_similar_ids( $post );
        if ( ! $ids ) { return ''; }
        $o = '<section class="tj-sim google-anno-skip" aria-label="Similar jobs"><h2 class="tj-sim-h">Similar jobs</h2><div class="tj-sim-list">';
        foreach ( $ids as $id ) {
            $p = get_post( $id );
            if ( ! $p ) { continue; }
            $company = trim( (string) get_post_meta( $id, '_company_name', true ) );
            $title   = html_entity_decode( get_the_title( $id ), ENT_QUOTES, 'UTF-8' );
            if ( $company ) { $title = preg_replace( '~\s+at\s+' . preg_quote( $company, '~' ) . '\s*$~i', '', $title ); }
            $logo = '';
            if ( function_exists( 'tj360_real_logo_id' ) && $company ) { $rid = tj360_real_logo_id( $company ); if ( $rid ) { $logo = wp_get_attachment_image_url( $rid, 'thumbnail' ); } }
            $place = function_exists( 'tj360_short_location' ) ? tj360_short_location( get_post_meta( $id, '_job_location', true ), '1' === (string) get_post_meta( $id, '_remote_position', true ), $id ) : '';
            $bits  = array_filter( array( $company, $place, function_exists( 'tj360_age_label' ) ? tj360_age_label( $p ) : '' ) );
            $o .= '<a class="tj-sim-card" href="' . esc_url( get_permalink( $id ) ) . '">';
            $o .= $logo ? '<img class="tj-sim-logo" src="' . esc_url( $logo ) . '" alt="" width="44" height="44" loading="lazy">'
                        : '<span class="tj-sim-logo tj-sim-ini">' . esc_html( strtoupper( mb_substr( $company ? $company : $title, 0, 1 ) ) ) . '</span>';
            $o .= '<span class="tj-sim-txt"><span class="tj-sim-title">' . esc_html( $title ) . '</span><span class="tj-sim-meta">' . esc_html( implode( ' · ', $bits ) ) . '</span></span></a>';
        }
        return $o . '</div></section>';
    }
}
add_action( 'single_job_listing_end', function () {
    if ( ! tj360_similar_on() ) { return; }
    global $post;
    echo tj360_similar_html( $post );
}, 30 );
add_action( 'wp_head', function () {
    if ( ! tj360_similar_on() ) { return; }
    echo '<style id="tj-sim">'
    . 'body.single-job .tj360-similar-roles{display:none!important}'
    . '.tj-sim{margin:34px 0 6px;padding-top:22px;border-top:1px solid #eef0f3}'
    . '.tj-sim-h{font-size:14px!important;text-transform:uppercase;letter-spacing:.06em;font-weight:800!important;color:#0f172a!important;margin:0 0 12px!important}'
    . '.tj-sim-list{display:grid;grid-template-columns:1fr;gap:10px}'
    . '.tj-sim-card{display:flex;align-items:center;gap:12px;padding:12px 14px;border:1px solid #e5e7eb;border-radius:12px;background:#fff;text-decoration:none!important}'
    . '.tj-sim-card:hover{border-color:#16a34a}'
    . '.tj-sim-logo{width:44px;height:44px;flex:0 0 44px;border-radius:10px;border:1px solid #eef0f3;object-fit:contain;background:#fff}'
    . '.tj-sim-ini{display:flex;align-items:center;justify-content:center;font-weight:800;color:#0f172a;background:#f1f5f9}'
    . '.tj-sim-txt{display:flex;flex-direction:column;min-width:0}'
    . '.tj-sim-title{font-weight:700;font-size:15.5px;color:#0f172a;line-height:1.35;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}'
    . '.tj-sim-meta{font-size:13px;color:#64748b;margin-top:2px}'
    . '@media(min-width:760px){.tj-sim-list{grid-template-columns:1fr 1fr}}'
    . '</style>';
}, 99 );
""",

    # Worldwide Remote Jobs (Arun, 22 Nov 2026): company filter (Mercor ...),
    # join cards on his referral links (from ai_platforms.json), one archive.
    "TJ360 - remote jobs: company filter and platforms": _remote_platforms_snippet(),

    # One page per policy (22 Nov 2026): older duplicates forward to the
    # current page, so old links and search results still land correctly.
    "TJ360 - policy page redirects": r"""
add_action( 'template_redirect', function () {
    if ( is_admin() || ! is_page() ) { return; }
    $map = array(
        'terms-and-conditions' => '/terms-of-service/',
        'contact-us'           => '/contact/',
        'contact-2'            => '/contact/',
        'editorial-guidelines' => '/editorial-standards/',
        'editorial-policy'     => '/editorial-standards/',
    );
    $slug = get_post_field( 'post_name', get_queried_object_id() );
    if ( isset( $map[ $slug ] ) ) {
        wp_safe_redirect( home_url( $map[ $slug ] ), 301 );
        exit;
    }
} );
""",

    # Home page "Latest Articles" listed job titles: every job was also
    # published as a blog post. Arun, 22 Nov 2026: articles should be career
    # articles, not jobs. On the front page only, secondary post queries are
    # limited to Career Guide (245) and its sub-categories. Job listings,
    # archives, single posts and feeds are unchanged.
    "TJ360 - home articles: career guides only": r"""
add_action( 'pre_get_posts', function ( $q ) {
    if ( is_admin() || $q->is_main_query() || ! is_front_page() ) { return; }
    $type = $q->get( 'post_type' );
    if ( $type && 'post' !== $type && array( 'post' ) !== (array) $type ) { return; }
    $q->set( 'cat', 245 );
} );
""",

    "TJ360 - job categories in sitemap": r"""
// Job category pages became public on 2026-10-19 (snippet "TJ360 - public job
// category pages"); list them in Rank Math's sitemap so Google finds them.
add_filter( 'rank_math/sitemap/exclude_taxonomy', function ( $exclude, $taxonomy ) {
    return 'job_listing_category' === $taxonomy ? false : $exclude;
}, 10, 2 );
""",
    "TJ360 - job page meta description": r"""
// Job pages printed "Apply for <title> at . . View full details and apply on
// TechJobs360." because the description template reads location fields that
// are empty. Build it from the listing's own title, company and location.
add_filter( 'rank_math/frontend/description', function ( $desc ) {
    if ( ! is_singular( 'job_listing' ) ) { return $desc; }
    $id      = get_queried_object_id();
    $title   = wp_strip_all_tags( get_the_title( $id ) );
    $company = trim( (string) get_post_meta( $id, '_company_name', true ) );
    $loc     = trim( (string) get_post_meta( $id, '_job_location', true ) );
    $out = 'Apply for ' . $title;
    if ( $company && false === stripos( $title, $company ) ) { $out .= ' at ' . $company; }
    if ( $loc ) { $out .= ' in ' . $loc; }
    $out .= '. Job details, skills and interview tips, with a direct link to apply on the employer\'s site.';
    return $out;
}, 99 );
""",
    "TJ360 - Post Jobs button link": r"""
// The theme's header "Post Jobs" button links to '#'. Point it at the real
// employer page. Only an <a> whose href is exactly '#' and whose text is
// "Post Jobs" is changed. Undo: deactivate this snippet.
add_action( 'template_redirect', function () {
    if ( is_admin() || wp_doing_ajax() ) { return; }
    ob_start( function ( $html ) {
        return preg_replace(
            '~(<a\b[^>]*\bhref=)(["\'])#\2([^>]*>\s*Post Jobs\s*</a>)~i',
            '$1$2' . esc_url( home_url( '/post-a-job/' ) ) . '$2$3',
            $html
        );
    } );
} );
""",

    # Item 33 (Arun, 30 Nov 2026: "approved 33"). CSS only, nothing else:
    # (1) ad boxes Google could not fill (data-ad-status="unfilled", set only
    # after Google tried, so ad sizing is untouched) are hidden instead of
    # leaving an empty "Advertisement" bar; (2) a calm grey behind the page
    # edges; (3) slightly larger job tags and place/time text on the home page.
    # Undo: deactivate this snippet.
    "TJ360 - look and ad polish": r"""
add_action( 'wp_head', function () {
    if ( is_admin() ) { return; }
    echo '<style id="tj360-polish">'
    . 'html{background:#f1f4f7}'
    . 'ins.adsbygoogle[data-ad-status="unfilled"]{display:none!important}'
    . '.tj360-ad-slot:has(ins.adsbygoogle[data-ad-status="unfilled"]){display:none!important}'
    . 'body.tj360-home-new #job-posting-section .entry-meta{font-size:14px!important;gap:12px!important}'
    . 'body.tj360-home-new #job-posting-section .entry-meta li.job-type{font-size:12px!important;padding:3px 11px!important}'
    . 'body.tj360-home-new #job-posting-section .company-name{font-size:14.5px!important}'
    . '</style>';
}, 100 );
""",

    # Item 33 (Arun, 30 Nov 2026): the /category/<slug>/ pages list only the old
    # blog-style posts; the pipeline stopped making those and new jobs are job
    # listings, so the pages froze on 8-day-old jobs. This adds the matching job
    # listings to each category page (same newest-first order, same pagination):
    # a job listing category with the same slug, a city or company match, or
    # remote. Read only on the database. Undo: deactivate this snippet.
    "TJ360 - category pages include new jobs": r"""
function tj360_catjobs_rules( $slug ) {
    $city = array(
        'bangalore-tech-jobs' => 'bengaluru|bangalore', 'hyderabad-tech-jobs' => 'hyderabad|secunderabad',
        'pune-tech-jobs' => 'pune', 'mumbai-tech-jobs' => 'mumbai|navi mumbai|thane',
        'delhi-ncr-tech-jobs' => 'delhi|gurgaon|gurugram|noida|ghaziabad|faridabad',
    );
    $company = array(
        'accenture-jobs' => 'accenture', 'amazon-jobs' => 'amazon', 'capgemini-jobs' => 'capgemini',
        'google-jobs' => 'google', 'harman-jobs' => 'harman', 'infosys-jobs' => 'infosys',
        'oracle-jobs' => 'oracle', 'tcs-jobs' => 'tata consultancy|tcs', 'wipro-jobs' => 'wipro',
        'cognizant-jobs' => 'cognizant', 'cisco-jobs' => 'cisco',
    );
    // Page name => job category name, where the two are spelled differently.
    $alias = array(
        'backend-developer' => 'backend-development', 'frontend-developer' => 'frontend-development',
        'full-stack-developer' => 'full-stack-development', 'qa-automation-testing' => 'qa-testing',
        'off-campus-drives-2026' => 'fresher',
    );
    // Pages with no job category of their own: match the job title.
    $title = array(
        'android-mobile-developer' => 'android|ios|flutter|react native|mobile developer|mobile engineer',
        'product-tech-operations' => 'product manager|program manager|business analyst|operations manager|technical writer',
    );
    return array(
        'job_cat' => isset( $alias[ $slug ] ) ? $alias[ $slug ] : $slug,
        'title' => isset( $title[ $slug ] ) ? $title[ $slug ] : '',
        'loc' => isset( $city[ $slug ] ) ? $city[ $slug ] : '',
        'co'  => isset( $company[ $slug ] ) ? $company[ $slug ] : '',
        'remote' => ( 'remote-tech-jobs' === $slug ),
    );
}
add_action( 'pre_get_posts', function ( $q ) {
    if ( is_admin() || ! $q->is_main_query() || ! $q->is_category() ) { return; }
    $term = get_queried_object();
    if ( ! $term || empty( $term->term_taxonomy_id ) ) { return; }
    // Take over the category condition (done in the SQL below) so job listings can match too.
    $q->set( 'tj360_catjobs', $term->slug );
    $q->set( 'tj360_cat_tt', (int) $term->term_taxonomy_id );
    $q->set( 'category_name', '' );
    $q->set( 'cat', '' );
    $q->set( 'post_type', array( 'post', 'job_listing' ) );
} );
add_filter( 'posts_where', function ( $where, $q ) {
    global $wpdb;
    $slug = $q->get( 'tj360_catjobs' );
    if ( ! $slug || ! $q->is_main_query() ) { return $where; }
    $r   = tj360_catjobs_rules( $slug );
    $or  = array();
    $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id JOIN {$wpdb->terms} t ON t.term_id = tt.term_id WHERE tr.object_id = {$wpdb->posts}.ID AND tt.taxonomy = 'job_listing_category' AND t.slug IN ( %s, %s ) )", $slug, $r['job_cat'] );
    $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr2 WHERE tr2.object_id = {$wpdb->posts}.ID AND tr2.term_taxonomy_id = %d )", (int) $q->get( 'tj360_cat_tt' ) );   // jobs filed under this very category
    if ( $r['loc'] ) { $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_job_location' AND pm.meta_value REGEXP %s )", '(^|[^a-z])(' . $r['loc'] . ')([^a-z]|$)' ); }
    if ( $r['co'] )  { $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_company_name' AND pm.meta_value REGEXP %s )", '(^|[^a-z])(' . $r['co'] . ')([^a-z]|$)' ); }
    if ( $r['remote'] ) { $or[] = "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_remote_position' AND pm.meta_value = '1' )"; }
    if ( $r['title'] ) { $or[] = $wpdb->prepare( "{$wpdb->posts}.post_title REGEXP %s", '(^|[^a-z])(' . $r['title'] . ')([^a-z]|$)' ); }
    $old  = $wpdb->prepare( "{$wpdb->posts}.post_type = 'post' AND EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr WHERE tr.object_id = {$wpdb->posts}.ID AND tr.term_taxonomy_id = %d )", (int) $q->get( 'tj360_cat_tt' ) );
    $jobs = "{$wpdb->posts}.post_type = 'job_listing' AND ( " . implode( ' OR ', $or ) . ' )';
    return $where . " AND ( ( {$old} ) OR ( {$jobs} ) )";
}, 20, 2 );
""",
}


def site_fixes(args):
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    for name, code in SITE_FIXES.items():
        existing = next((x for x in snippets if (x.get("name") or "") == name), None)
        if existing and existing.get("active") and (existing.get("code") or "").strip() == code.strip():
            log(f"'{name}' already active.")
            continue
        if args.dry_run:
            log(f"[DRY RUN] would save '{name}'.")
            continue
        body = {"name": name, "code": code, "scope": "global", "active": True, "desc": name}
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
        if not saved.get("active"):
            _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
        log(f"Snippet #{saved.get('id')} '{name}' active.")
    if not args.dry_run:
        try:
            urllib.request.urlopen(urllib.request.Request(f"{WP_URL}/wp-json/litespeed/v1/purge_all", headers=wp_headers(), method="POST"), timeout=30)
        except Exception as e:
            log(f"Cache purge via REST not available ({type(e).__name__}); pages refresh as the cache expires.")


def draft_off_topic(args):
    """Draft recruiting/sales/finance roles that reached the board in the last 3 days.

    The first live run of the free company-board feed (2026-10-19) published
    "Director of Recruiting, Engineering & IT" and "Senior GTM Analytics
    Manager" before the title filter existed. Only recent listings are
    checked, so older content is never touched. Undo: publish the listing again.
    """
    since = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S")
    recent = _get_all(f"/wp/v2/job-listings?after={since}&_fields=id,title,link")
    hits = [j for j in recent
            if any(t in html.unescape((j.get("title") or {}).get("rendered") or "").lower() for t in OFF_TOPIC_TERMS)]
    log(f"{len(recent)} listings in the last 3 days, {len(hits)} off-topic.")
    for j in hits:
        log(f"  #{j['id']}: {html.unescape(j['title']['rendered'])}")
        if not args.dry_run:
            _req("POST", f"/wp/v2/job-listings/{j['id']}", {"status": "draft"})
    log(f"{'Would draft' if args.dry_run else 'Drafted'} {len(hits)} listings.")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _status_no_redirect(url):
    """(status, Location) for one request, without following redirects."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": wp_headers()["User-Agent"]})
    try:
        with opener.open(req, timeout=45) as res:
            return res.status, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    except Exception as e:
        return f"error: {type(e).__name__}", None


PUSH_CHECK_NAME = "TJ360 - temporary push settings check v5"
PUSH_CHECK_CODE = r"""/**
 * TEMPORARY, read-only (2026-10-19, site_ops.py push-check). Admins only.
 * Returns the Webpushr settings with keys and tokens masked, Rank Math's 404
 * fallback and its redirects to /jobs/, and push-related meta on the newest
 * posts, so we can see where push notifications send people. The same run
 * deactivates this snippet once it has read the result.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/push-settings-v5', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $request ) {
            global $wpdb;
            $mask = function ( $name, $value ) use ( &$mask ) {
                if ( is_array( $value ) || is_object( $value ) ) {
                    $out = array();
                    foreach ( (array) $value as $k => $v ) { $out[ $k ] = $mask( $name . '.' . $k, $v ); }
                    return $out;
                }
                if ( preg_match( '/key|token|secret|auth|pass/i', (string) $name ) && '' !== (string) $value ) {
                    return '(set, ' . strlen( (string) $value ) . ' chars)';
                }
                return is_string( $value ) ? substr( $value, 0, 300 ) : $value;
            };
            $out = array( 'options' => array() );
            $names = array_filter( array_map( 'trim', explode( ',', (string) $request->get_param( 'names' ) ) ) );
            $like  = $wpdb->get_col( "SELECT option_name FROM {$wpdb->options} WHERE option_name LIKE '%webpushr%' LIMIT 100" );
            foreach ( array_unique( array_merge( $names, $like ) ) as $n ) {
                if ( ! preg_match( '/^[A-Za-z0-9_\-]{1,120}$/', $n ) ) { continue; }
                $v = get_option( $n, null );
                if ( null !== $v ) { $out['options'][ $n ] = $mask( $n, maybe_unserialize( $v ) ); }
            }
            $rm = get_option( 'rank-math-options-general', array() );
            $out['rank_math_redirect_settings'] = array();
            foreach ( (array) $rm as $k => $v ) {
                if ( false !== stripos( $k, 'redirect' ) ) { $out['rank_math_redirect_settings'][ $k ] = $v; }
            }
            $out['rank_math_modules'] = get_option( 'rank_math_modules', null );
            $t = $wpdb->prefix . 'rank_math_redirections';
            if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $t ) ) === $t ) {
                $out['rank_math_redirects_active'] = (int) $wpdb->get_var( "SELECT COUNT(*) FROM {$t} WHERE status = 'active'" );
                $out['rank_math_redirects_to_jobs'] = $wpdb->get_results(
                    "SELECT id, url_to, header_code, hits, LEFT(sources, 300) AS sources FROM {$t} WHERE status = 'active' AND url_to LIKE '%/jobs%' ORDER BY hits DESC LIMIT 15", ARRAY_A );
            }
            $out['push_tables'] = array();
            foreach ( (array) $wpdb->get_col( "SHOW TABLES LIKE '%push%'" ) as $pt ) {
                $out['push_tables'][ $pt ] = (int) $wpdb->get_var( "SELECT COUNT(*) FROM `{$pt}`" );
            }
            $out['recent_meta'] = array();
            foreach ( array( 'job_listing', 'post' ) as $type ) {
                $ids = get_posts( array( 'post_type' => $type, 'post_status' => 'any', 'numberposts' => 5, 'fields' => 'ids' ) );
                foreach ( $ids as $id ) {
                    $meta = array();
                    foreach ( (array) get_post_meta( $id ) as $k => $vals ) {
                        if ( preg_match( '/push|webpushr|notif/i', $k ) ) { $meta[ $k ] = $mask( $k, maybe_unserialize( $vals[0] ) ); }
                    }
                    $out['recent_meta'][] = array( 'id' => $id, 'type' => $type, 'status' => get_post_status( $id ),
                        'permalink' => get_permalink( $id ), 'meta' => $meta );
                }
            }
            $out['active_plugins'] = get_option( 'active_plugins' );
            if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $t ) ) === $t ) {
                $out['rank_math_redirect_rows'] = $wpdb->get_results( "SELECT * FROM {$t} LIMIT 20", ARRAY_A );
            }
            // Who else talks to Webpushr? Plugin, must-use plugin and theme code on this server.
            $skip  = array( 'seo-by-rank-math', 'litespeed-cache', 'ad-inserter', 'wp-job-manager', 'code-snippets', 'webpushr-web-push-notifications', 'akismet' );
            $dirs  = array( WPMU_PLUGIN_DIR, get_stylesheet_directory(), get_template_directory() );
            foreach ( (array) glob( WP_PLUGIN_DIR . '/*', GLOB_ONLYDIR ) as $d ) {
                if ( ! in_array( basename( $d ), $skip, true ) ) { $dirs[] = $d; }
            }
            $out['scanned_dirs'] = array_map( 'basename', array_unique( $dirs ) );
            $out['code_hits'] = array();
            foreach ( array_unique( $dirs ) as $dir ) {
                if ( ! is_dir( $dir ) ) { continue; }
                $it = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $dir, FilesystemIterator::SKIP_DOTS ) );
                foreach ( $it as $f ) {
                    if ( count( $out['code_hits'] ) >= 150 ) { break 2; }
                    if ( ! preg_match( '/\.(php|js)$/', $f->getFilename() ) || $f->getSize() > 1500000 ) { continue; }
                    $text = @file_get_contents( $f->getPathname() );
                    if ( false === $text || ! preg_match( '/webpushr|job-openings|onesignal|pushengage|send_push/i', $text ) ) { continue; }
                    foreach ( explode( "\n", $text ) as $n => $line ) {
                        if ( preg_match( '/webpushr|job-openings|onesignal|pushengage|send_push|target_url/i', $line ) ) {
                            $out['code_hits'][] = str_replace( WP_CONTENT_DIR, '', $f->getPathname() ) . ':' . ( $n + 1 ) . ': ' . substr( trim( $line ), 0, 220 );
                        }
                    }
                }
            }
            // The importer plugin sends the job pushes: how it picks the link, and its push settings.
            $imp = WP_PLUGIN_DIR . '/tj360-apify-importer/tj360-apify-importer.php';
            if ( is_readable( $imp ) ) {
                $lines = explode( "\n", (string) file_get_contents( $imp ) );
                $out['importer_version'] = preg_match( '/Version:\s*([0-9.]+)/', implode( "\n", array_slice( $lines, 0, 20 ) ), $m ) ? $m[1] : null;
                $out['importer_push_code'] = array();
                foreach ( array( array( 1040, 1080 ), array( 1870, 1970 ) ) as $r ) {
                    for ( $i = $r[0]; $i <= $r[1] && $i <= count( $lines ); $i++ ) {
                        $out['importer_push_code'][] = $i . ': ' . rtrim( $lines[ $i - 1 ] );
                    }
                }
                foreach ( $lines as $i => $l ) {
                    if ( preg_match( '/push_(on|days|times|url|link|target)|function cfg|function next_slot/', $l ) ) {
                        $out['importer_push_refs'][] = ( $i + 1 ) . ': ' . substr( trim( $l ), 0, 200 );
                    }
                }
            }
            $out['importer_options'] = array();
            foreach ( (array) $wpdb->get_col( "SELECT option_name FROM {$wpdb->options} WHERE option_name LIKE 'tj360apify%' OR option_name LIKE 'tj360_apify%' LIMIT 20" ) as $n ) {
                $v = maybe_unserialize( get_option( $n ) );
                if ( is_array( $v ) ) {
                    $keep = array();
                    foreach ( $v as $k => $x ) {
                        if ( preg_match( '/push|wpr|tg_|telegram|link|url/i', (string) $k ) ) { $keep[ $k ] = $mask( $k, $x ); }
                    }
                    $out['importer_options'][ $n ] = $keep;
                } else {
                    $out['importer_options'][ $n ] = is_string( $v ) ? substr( $v, 0, 120 ) : $v;
                }
            }
            // Which new listings the daily alert counts (it only looks at _tj360_published_at).
            $out['published_at_meta'] = array();
            foreach ( get_posts( array( 'post_type' => 'job_listing', 'post_status' => 'publish', 'numberposts' => 40, 'fields' => 'ids' ) ) as $id ) {
                $out['published_at_meta'][] = array( 'id' => $id, 'date' => get_post_field( 'post_date', $id ),
                    'published_at' => get_post_meta( $id, '_tj360_published_at', true ),
                    'author' => (int) get_post_field( 'post_author', $id ) );
            }
            $out['cron_hooks'] = array();
            foreach ( (array) _get_cron_array() as $ts => $hooks ) {
                foreach ( (array) $hooks as $hook => $x ) { $out['cron_hooks'][ $hook ] = gmdate( 'c', (int) $ts ); }
            }
            return $out;
        },
    ) );
} );
"""


def _plugin_source_lines(slug, version):
    """Lines of the installed Webpushr plugin that decide when it pushes and which URL it sends."""
    import io
    import zipfile
    out = {"slug": slug, "version": version}
    zf, errors = None, []
    # wordpress.org only keeps zips for tagged releases; the plain zip is the latest (= installed) one.
    for url in (f"https://downloads.wordpress.org/plugin/{slug}.{version}.zip",
                f"https://downloads.wordpress.org/plugin/{slug}.zip"):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "techjobs360-site-ops"}), timeout=60) as r:
                zf = zipfile.ZipFile(io.BytesIO(r.read()))
            out["downloaded"] = url
            break
        except Exception as e:
            errors.append(f"{url}: {e}")
    out["download_errors"] = errors
    if zf is None:
        return out, []
    pat = re.compile(r"target_url|get_permalink|transition_post_status|publish_|rest_after_insert|wp_after_insert_post|"
                     r"save_post|add_action|add_filter|apply_filters|post_type|api\.webpushr|notification/send|home_url|"
                     r"site_url|utm_|get_option\(|update_option\(|wp_remote_post|wp_redirect", re.I)
    lines, option_names = [], set()
    for name in sorted(zf.namelist()):
        if not name.endswith(".php"):
            continue
        text = zf.read(name).decode("utf-8", "replace")
        option_names.update(re.findall(r"get_option\(\s*['\"]([A-Za-z0-9_\-]+)['\"]", text))
        for n, line in enumerate(text.splitlines(), 1):
            if pat.search(line):
                lines.append(f"{name}:{n}: {line.strip()[:200]}")
    out["files"] = [n for n in zf.namelist() if n.endswith(".php")]
    out["lines"] = lines[:600]
    out["lines_total"] = len(lines)
    return out, sorted(option_names)


def push_check(_args):
    """Read-only: where do Webpushr push notifications send people, and why.

    Arun reported on 2026-10-19 that tapping a push opens /jobs/ instead of the
    job. Collects: the installed plugin's own code for choosing the URL, its
    settings (keys masked), what the newest job and post URLs return (with and
    without the UTM tags pushes add), what a missing page does, and every
    redirect rule in the active snippets. Changes nothing on the site except a
    temporary admin-only read route, deactivated before the run ends.
    """
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        _push_check(out)
    except Exception as e:  # always write what was collected
        import traceback
        out["error"] = traceback.format_exc()[-1500:]
    path = os.path.join(os.path.dirname(STATS_PATH), "push_check.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: {out.get('temp_snippet')} {out.get('error') or ''}")


def _push_check(out):
    plugins, _ = _req("GET", "/wp/v2/plugins?_fields=plugin,name,status,version")
    wp = next((p for p in plugins if "webpushr" in (p.get("plugin") or "").lower() or "webpushr" in (p.get("name") or "").lower()), None)
    out["plugin"] = wp
    option_names = []
    if wp:
        out["plugin_source"], option_names = _plugin_source_lines(wp["plugin"].split("/")[0], wp.get("version"))

    # The live URLs a push would open.
    stamp = int(datetime.now(timezone.utc).timestamp())
    out["urls"] = []
    for route in ("job-listings", "posts"):
        items, _ = _req("GET", f"/wp/v2/{route}?per_page=6&_fields=id,link,date,status")
        for it in items or []:
            row = {"route": route, "id": it["id"], "date": it.get("date"), "link": it.get("link")}
            row["status"], row["location"] = _status_no_redirect(it["link"])
            row["utm_status"], row["utm_location"] = _status_no_redirect(
                f"{it['link']}?utm_source=webpushr&utm_medium=web_push&tj360nocache={stamp}")
            out["urls"].append(row)
    out["missing_page"] = {}
    host = "https://www.techjobs360.com"  # WP_URL has no www, which 301s before anything else happens
    for path in ("/job/tj360-push-check-missing/", "/tj360-push-check-missing/", "/job-openings/", "/job-dashboard/",
                 "/jobs/", f"/?p=1&tj360nocache={stamp}"):
        out["missing_page"][path] = _status_no_redirect(f"{host}{path}")

    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    needles = ("redirect", "Location:", "/jobs", "webpushr", "push")
    out["active_snippet_redirects"] = [
        {"id": sn.get("id"), "name": sn.get("name"),
         "lines": [f"{n}: {l.strip()[:160]}" for n, l in enumerate((sn.get("code") or "").splitlines(), 1)
                   if any(k.lower() in l.lower() for k in needles)][:25]}
        for sn in snippets if sn.get("active") and any(k.lower() in (sn.get("code") or "").lower() for k in needles)]

    # Settings: a temporary admin-only route, read once, then switched off.
    existing = next((x for x in snippets if (x.get("name") or "") == PUSH_CHECK_NAME), None)
    body = {"name": PUSH_CHECK_NAME, "code": PUSH_CHECK_CODE, "scope": "global", "active": True,
            "desc": "Temporary read-only check of Webpushr settings. Safe to delete."}
    try:
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    except urllib.error.HTTPError as e:
        saved = {}
        out["temp_snippet_error"] = f"HTTP {e.code}: {e.read()[:400].decode('utf-8', 'replace')}"
    except Exception as e:
        saved = {}
        out["temp_snippet_error"] = f"{type(e).__name__}: {str(e)[:300]}"
    sid = saved.get("id")
    out["temp_snippet_code_saved"] = (saved.get("code") or "").strip() == PUSH_CHECK_CODE.strip()
    try:
        if not sid:
            raise RuntimeError("temporary snippet was not created")
        if not saved.get("active"):
            _req("POST", f"/code-snippets/v1/snippets/{sid}", {"active": True})
        names = ",".join(n for n in option_names if "webpushr" not in n.lower())[:3000]
        settings, _ = _req("GET", f"/tj360/v1/push-settings-v5?names={urllib.parse.quote(names)}")
        out["settings"] = settings
    except urllib.error.HTTPError as e:
        out["settings"] = f"unavailable (HTTP {e.code}): {e.read()[:300].decode('utf-8', 'replace')}"
    except Exception as e:
        out["settings"] = f"unavailable ({type(e).__name__}: {str(e)[:200]})"
    finally:
        if sid:
            try:
                _req("POST", f"/code-snippets/v1/snippets/{sid}", {"active": False})
                out["temp_snippet"] = f"#{sid} deactivated"
            except Exception as e:
                out["temp_snippet"] = f"#{sid} STILL ACTIVE, deactivate it: {e}"
    # Confirm every temporary check snippet is really off (an update or a switch-off
    # that does not take effect would leave an old version answering).
    try:
        out["temp_snippets_state"] = []
        for tid in range(319, (sid or 330) + 1):
            try:
                x, _ = _req("GET", f"/code-snippets/v1/snippets/{tid}")
            except urllib.error.HTTPError:
                continue
            if (x.get("name") or "").startswith("TJ360 - temporary push settings check"):
                if x.get("active"):
                    _req("POST", f"/code-snippets/v1/snippets/{tid}", {"active": False})
                out["temp_snippets_state"].append({"id": tid, "name": x.get("name"), "was_active": bool(x.get("active"))})
    except Exception as e:
        out["temp_snippets_state"] = f"unavailable ({type(e).__name__})"


PUSH_FIX_NAME = "TJ360 - daily job alert opens the first job"
PUSH_FIX_CODE = r"""/**
 * Daily job alert: a tap opens the first job named in the alert, not the job list.
 *
 * The TJ360 Apify Importer sends one Webpushr alert a day ("N new jobs on
 * TechJobs360" - "<first job> · <second job> + N more"). Its "Notification
 * opens" setting was blank, so every tap opened /jobs/. Arun chose on
 * 2026-10-19: open the first job in the alert, with a "See all new jobs"
 * button for the list. Only that alert's request to Webpushr is changed.
 * Added by site_ops.py push-fix. Undo: deactivate this snippet.
 */
function tj360_push_first_job_id() {
    global $wpdb;
    // Same rows, same order as the importer's alert text: jobs released since the last alert, newest first.
    $since = (int) get_option( 'tj360apify_last_push', time() - DAY_IN_SECONDS );
    return (int) $wpdb->get_var( $wpdb->prepare(
        "SELECT p.ID FROM {$wpdb->posts} p
         JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_tj360_published_at'
         WHERE p.post_type = 'job_listing' AND p.post_status = 'publish' AND CAST(m.meta_value AS UNSIGNED) > %d
         ORDER BY m.meta_value DESC LIMIT 1",
        $since
    ) );
}

add_filter( 'http_request_args', 'tj360_push_open_first_job', 10, 2 );
function tj360_push_open_first_job( $args, $url ) {
    if ( false === strpos( (string) $url, 'api.webpushr.com/v1/notification/send/all' ) || empty( $args['body'] ) || ! is_string( $args['body'] ) ) {
        return $args;
    }
    $data = json_decode( $args['body'], true );
    if ( ! is_array( $data ) || 0 !== strpos( (string) ( isset( $data['name'] ) ? $data['name'] : '' ), 'TJ360 digest' ) || empty( $data['target_url'] ) ) {
        return $args;
    }
    $job = tj360_push_first_job_id();
    if ( ! $job || 'publish' !== get_post_status( $job ) ) {
        return $args; // test alert with no new jobs: keep the list
    }
    $query = array();
    parse_str( (string) wp_parse_url( $data['target_url'], PHP_URL_QUERY ), $query );
    $utm       = array_intersect_key( $query, array_flip( array( 'utm_source', 'utm_medium', 'utm_campaign' ) ) );
    $permalink = get_permalink( $job );
    $target    = add_query_arg( $utm, $permalink );
    if ( strlen( $target ) > 255 ) { // Webpushr's limit
        $target = $permalink;
    }
    if ( strlen( $target ) > 255 ) {
        $target = add_query_arg( array( 'post_type' => 'job_listing', 'p' => $job ), home_url( '/' ) );
    }
    $data['target_url'] = $target;
    // Button URLs are limited to 100 characters; the importer cut its link mid-way.
    $data['action_buttons'] = array( array(
        'title' => 'See all new jobs',
        'url'   => add_query_arg( array( 'utm_source' => 'push', 'utm_medium' => 'notification', 'utm_campaign' => 'daily-jobs' ), home_url( '/jobs/' ) ),
    ) );
    $args['body'] = wp_json_encode( $data );
    return $args;
}

// Admins only: what the next alert would open, without sending anything.
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/push-preview', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            $list = add_query_arg( array( 'utm_source' => 'push', 'utm_medium' => 'notification', 'utm_campaign' => 'daily-jobs-' . gmdate( 'Ymd' ) ), home_url( '/jobs/' ) );
            $args = array( 'body' => wp_json_encode( array( 'title' => 'preview', 'message' => 'preview', 'target_url' => $list,
                'name' => 'TJ360 digest preview', 'action_buttons' => array( array( 'title' => 'See new jobs', 'url' => substr( $list, 0, 100 ) ) ) ) ) );
            $out  = tj360_push_open_first_job( $args, 'https://api.webpushr.com/v1/notification/send/all' );
            $id   = tj360_push_first_job_id();
            return array( 'first_job_id' => $id, 'first_job_title' => $id ? get_the_title( $id ) : null,
                'since' => (int) get_option( 'tj360apify_last_push' ),
                'before' => json_decode( $args['body'], true ), 'after' => json_decode( $out['body'], true ) );
        },
    ) );
} );
"""


def push_fix(args):
    """Daily job alert opens the first job in it (Arun's choice, 2026-10-19). Undo: deactivate the snippet."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == PUSH_FIX_NAME), None)
    if args.dry_run:
        log(f"[DRY RUN] would {'update' if existing else 'create'} and activate '{PUSH_FIX_NAME}'.")
        return
    body = {"name": PUSH_FIX_NAME, "code": PUSH_FIX_CODE, "scope": "global", "active": True,
            "desc": "The daily Webpushr job alert opens the first job in it; a button opens the job list."}
    try:
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
        if not saved.get("active"):
            saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
        out["snippet"] = {"id": saved.get("id"), "active": bool(saved.get("active")),
                          "code_saved": (saved.get("code") or "").strip() == PUSH_FIX_CODE.strip()}
        preview, _ = _req("GET", "/tj360/v1/push-preview")
        out["preview"] = preview
        if preview and preview.get("first_job_id"):
            target = (preview.get("after") or {}).get("target_url")
            out["target_status"] = _status_no_redirect(target) if target else None
            # The short form used when a job's address is too long for Webpushr must lead to the job too.
            out["fallback_status"] = _status_no_redirect(
                f"https://www.techjobs360.com/?post_type=job_listing&p={preview['first_job_id']}")
    except urllib.error.HTTPError as e:
        out["error"] = f"HTTP {e.code}: {e.read()[:400].decode('utf-8', 'replace')}"
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    path = os.path.join(os.path.dirname(STATS_PATH), "push_fix.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: {out.get('snippet')} {out.get('error') or ''}")


AD_PAGES = ["/", "/jobs/", "/category/mnc-tech-jobs/"]


def ads_check(_args):
    """Read-only: does the AdSense code reach visitors? (Analytics shows ~18 ad impressions for ~3,900 page views a week.)

    For the homepage, /jobs/, an archive and the 3 newest job pages it records:
    the adsbygoogle loader and its client id, how the loader is tagged (a
    type other than text/javascript means a delay/optimiser holds it back until
    some event), how many <ins class="adsbygoogle"> slots the HTML carries, and
    /ads.txt. Changes nothing.
    """
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": []}
    urls = [f"{WP_URL}{p}" for p in AD_PAGES]
    try:
        newest, _ = _req("GET", "/wp/v2/job-listings?per_page=3&_fields=id,link")
        urls += [j["link"] for j in newest or []]
    except Exception as e:
        out["newest_error"] = str(e)[:120]
    for url in urls:
        row = {"url": url}
        try:
            page = _fetch_page(f"{url}{'&' if '?' in url else '?'}tj360nocache={int(datetime.now(timezone.utc).timestamp())}")
            loaders = re.findall(r"<script\b[^>]*adsbygoogle\.js[^>]*>", page, re.I)
            row["loader_tags"] = [t[:300] for t in loaders[:3]]
            row["client_ids"] = sorted(set(re.findall(r"ca-pub-\d+", page)))
            row["ins_slots"] = len(re.findall(r"<ins\b[^>]*class=[\"'][^\"']*adsbygoogle", page, re.I))
            ins_tags = re.findall(r"<ins\b[^>]*adsbygoogle[^>]*>", page, re.I | re.S)
            row["ins_tags"] = [re.sub(r"\s+", " ", t)[:300] for t in ins_tags[:5]]
            row["ad_slot_ids"] = re.findall(r"data-ad-slot=[\"']([^\"']*)[\"']", " ".join(ins_tags))
            row["push_calls"] = len(re.findall(r"adsbygoogle\s*=\s*window\.adsbygoogle", page))
            row["auto_ads_hint"] = "enable_page_level_ads" in page or "google_ad_client" in page
            row["ad_inserter_blocks"] = len(re.findall(r"class=[\"'][^\"']*code-block", page))
            row["bytes"] = len(page)
        except Exception as e:
            row["error"] = str(e)[:160]
        out["pages"].append(row)
    try:
        status, _loc = _status_no_redirect(f"{WP_URL}/ads.txt")
        out["ads_txt_status"] = status
        if status == 200:
            out["ads_txt"] = _fetch_page(f"{WP_URL}/ads.txt")[:600]
    except Exception as e:
        out["ads_txt_error"] = str(e)[:160]
    path = os.path.join(os.path.dirname(STATS_PATH), "ads_check.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}")


def cat_check(_args):
    """Read-only: first jobs on a category page, fetched uncached, plus the newest published Software Engineering jobs by date."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    for path in ("/category/software-engineering/", "/jobs/"):
        row = {}
        try:
            page = _fetch_page(f"{WP_URL}{path}?tj360nocache={int(datetime.now(timezone.utc).timestamp())}")
            row["titles"] = [html.unescape(t).strip() for t in re.findall(r"<h[23][^>]*class=[\"'][^\"']*entry-title[^\"']*[\"'][^>]*>\s*<a[^>]*>(.*?)</a>", page, re.S)][:12]
            row["ago"] = re.findall(r"(\d+\s*(?:min|h|d)\s*ago)", page)[:12]
            row["ordering_hint"] = re.findall(r"orderby=[a-z_]+|order=[a-z]+", page)[:4]
        except Exception as e:
            row["error"] = str(e)[:200]
        out[path] = row
    try:
        newest, _ = _req("GET", "/wp/v2/job-listings?per_page=8&orderby=date&order=desc&job-categories=" + str(next((c["id"] for c in _get_all("/wp/v2/job-categories?_fields=id,slug") if c["slug"] == "software-engineering"), 0)) + "&_fields=id,date,title,meta")
        out["newest_software_engineering"] = [{"date": j["date"], "title": html.unescape(j["title"]["rendered"])[:60], "loc": (j.get("meta") or {}).get("_job_location"), "expires": (j.get("meta") or {}).get("_job_expires")} for j in newest]
    except Exception as e:
        out["newest_error"] = str(e)[:200]
    try:
        sns, _ = _req("GET", "/code-snippets/v1/snippets")
        out["snippet_query_lines"] = {}
        for sn in sns:
            nm = sn.get("name") or ""
            if sn.get("active") and re.search(r"categor|job lists|job list|archive", nm, re.I):
                lines = [f"{i+1}: {l.strip()[:170]}" for i, l in enumerate((sn.get("code") or "").splitlines())
                         if re.search(r"pre_get_posts|orderby|meta_query|meta_key|\$q->set|posts_clauses|posts_orderby|posts_where|menu_order|_featured", l)]
                out["snippet_query_lines"][f"#{sn.get('id')} {nm}"] = lines[:25]
    except Exception as e:
        out["snippet_error"] = str(e)[:200]
    try:
        cmp_rows = []
        for q in ("Lab Engineer", "Senior Engineering Manager AdTech", "Principal Product Engineer"):
            rows, _ = _req("GET", "/wp/v2/job-listings?per_page=3&search=" + urllib.parse.quote(q) + "&_fields=id,date,modified,menu_order,sticky,title,meta,job-categories,job-regions,job-types,status")
            for j in rows or []:
                m = j.get("meta") or {}
                cmp_rows.append({"id": j["id"], "date": j["date"], "modified": j.get("modified"), "menu_order": j.get("menu_order"), "status": j.get("status"),
                                 "title": html.unescape(j["title"]["rendered"])[:50], "featured": m.get("_featured"), "filled": m.get("_filled"),
                                 "cats": j.get("job-categories"), "regions": j.get("job-regions"), "keys": sorted(k for k, v in m.items() if v not in ("", None, [], 0, "0"))[:25]})
        out["compare"] = cmp_rows
        try:
            core, _ = _req("GET", "/wp/v2/categories?per_page=100&_fields=id,slug,count")
            out["core_categories"] = core
            se = next((c for c in core if c["slug"] == "software-engineering"), None)
            if se:
                cj, _ = _req("GET", f"/wp/v2/job-listings?per_page=5&categories={se['id']}&orderby=date&order=desc&_fields=id,date,title,categories")
                out["core_se_newest_jobs"] = [{"id": j["id"], "date": j["date"], "title": html.unescape(j["title"]["rendered"])[:50], "categories": j.get("categories")} for j in cj or []]
            sample, _ = _req("GET", "/wp/v2/job-listings?per_page=4&orderby=date&order=desc&_fields=id,date,title,categories,job-categories")
            out["newest_jobs_core_cats"] = [{"id": j["id"], "date": j["date"], "title": html.unescape(j["title"]["rendered"])[:50], "categories": j.get("categories"), "job_cats": j.get("job-categories")} for j in sample or []]
        except Exception as e:
            out["core_error"] = str(e)[:300]
    except Exception as e:
        out["compare_error"] = str(e)[:300]
    path = os.path.join(os.path.dirname(STATS_PATH), "cat_check.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}")


def new_jobs(_args):
    """Read-only: the newest 60 published listings (title, company, location, categories, link) for the weekly brand post."""
    items = _get_all("/wp/v2/job-listings?_fields=id,date,link,title,meta,job-categories", max_pages=1)
    cats = {c["id"]: html.unescape(c["name"]) for c in _get_all("/wp/v2/job-categories?_fields=id,name")}
    rows = []
    for j in items[:60]:
        m = j.get("meta") or {}
        rows.append({
            "id": j["id"], "date": j["date"], "link": j["link"],
            "title": html.unescape((j.get("title") or {}).get("rendered") or ""),
            "company": m.get("_company_name"), "location": m.get("_job_location"),
            "remote": m.get("_remote_position"), "expires": m.get("_job_expires"),
            "categories": [cats.get(c, c) for c in j.get("job-categories") or []],
        })
    path = os.path.join(os.path.dirname(STATS_PATH), "new_jobs.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "jobs": rows}, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: {len(rows)} listings")

APIFY_STATUS_NAME = "TJ360 - temporary Apify importer check"
APIFY_STATUS_CODE = r"""/**
 * TEMPORARY, read-only (2026-11-16, site_ops.py apify-status). Admins only.
 * Reports how the TJ360 Apify Importer reads its Apify token (code lines only,
 * the token itself is never returned: only whether it is set and its length),
 * its option names, its recent log lines and its cron times. The same run
 * deactivates this snippet once it has read the result.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/apify-status', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            global $wpdb;
            $scrub = function ( $s ) {
                return preg_replace( '/apify_api_[A-Za-z0-9]+/', 'apify_api_[hidden]', (string) $s );
            };
            $mask = function ( $k, $v ) use ( $scrub ) {
                if ( is_array( $v ) || is_object( $v ) ) { return '(array)'; }
                if ( preg_match( '/key|token|secret|auth|pass/i', (string) $k ) ) {
                    return '' === (string) $v ? '(empty)' : '(set, ' . strlen( (string) $v ) . ' chars)';
                }
                return is_string( $v ) ? substr( $scrub( $v ), 0, 200 ) : $v;
            };
            $out = array( 'code' => array(), 'options' => array(), 'constants' => array(), 'log_tail' => array(), 'cron' => array() );
            $f = WP_PLUGIN_DIR . '/tj360-apify-importer/tj360-apify-importer.php';
            if ( is_readable( $f ) ) {
                $lines = file( $f );
                foreach ( $lines as $i => $l ) {
                    if ( preg_match( '/function\s+(token|cfg|settings|get_settings|opts|log)\s*\(|define\(|get_option\(|update_option\(|OPT|const\s|api\.apify\.com|Authorization|token=/i', $l ) ) {
                        $out['code'][] = ( $i + 1 ) . ': ' . substr( rtrim( $scrub( $l ) ), 0, 220 );
                    }
                }
                foreach ( $lines as $i => $l ) {
                    if ( preg_match( '/function\s+(token|cfg)\s*\(/', $l ) ) {
                        $out['code_' . ( $i + 1 )] = array_map( function ( $x ) use ( $scrub ) { return rtrim( $scrub( $x ) ); }, array_slice( $lines, $i, 14 ) );
                    }
                }
            }
            foreach ( (array) $wpdb->get_col( "SELECT option_name FROM {$wpdb->options} WHERE option_name LIKE 'tj360apify%' LIMIT 40" ) as $n ) {
                $v = maybe_unserialize( get_option( $n ) );
                if ( is_array( $v ) ) {
                    $keep = array();
                    foreach ( $v as $k => $x ) { $keep[ $k ] = $mask( $k, $x ); }
                    $out['options'][ $n ] = $keep;
                } else {
                    $out['options'][ $n ] = $mask( $n, $v );
                }
                if ( preg_match( '/log/i', $n ) ) {
                    $raw = is_array( $v ) ? $v : preg_split( '/\r?\n/', (string) $v );
                    $out['log_tail'][ $n ] = array_map( function ( $x ) use ( $scrub ) { return substr( $scrub( is_scalar( $x ) ? $x : wp_json_encode( $x ) ), 0, 300 ); }, array_slice( array_values( array_filter( (array) $raw, function ( $x ) { return false === strpos( is_scalar( $x ) ? $x : wp_json_encode( $x ), 'Sitemap ping' ); } ) ), -60 ) );
                    $out['options'][ $n ] = '(log, see log_tail)';
                }
            }
            foreach ( get_defined_constants( true )['user'] ?? array() as $c => $v ) {
                if ( preg_match( '/^TJ360|APIFY/i', $c ) ) { $out['constants'][ $c ] = $mask( $c, $v ); }
            }
            foreach ( (array) _get_cron_array() as $ts => $hooks ) {
                foreach ( (array) $hooks as $hook => $x ) {
                    if ( false !== stripos( $hook, 'tj360' ) ) { $out['cron'][ $hook ] = gmdate( 'c', (int) $ts ); }
                }
            }
            return $out;
        },
    ) );
} );
"""


def _with_temp_snippet(name, code, desc, fn):
    """Create or update a temporary admin-only snippet, run fn(), then switch the snippet off."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == name), None)
    body = {"name": name, "code": code, "scope": "global", "active": True, "desc": desc}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    sid = saved.get("id")
    try:
        if not saved.get("active"):
            _req("POST", f"/code-snippets/v1/snippets/{sid}", {"active": True})
        return fn(), f"#{sid} deactivated"
    finally:
        try:
            _req("POST", f"/code-snippets/v1/snippets/{sid}", {"active": False})
        except Exception as e:
            print(f"::error::Temporary snippet #{sid} is STILL ACTIVE, deactivate it: {e}")


def apify_status(_args):
    """Read-only: how the TJ360 Apify Importer reads its token, and its recent log (stats/apify_status.json)."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        out["site"], out["temp_snippet"] = _with_temp_snippet(
            APIFY_STATUS_NAME, APIFY_STATUS_CODE, "Temporary read-only check of the Apify importer. Safe to delete.",
            lambda: _req("GET", "/tj360/v1/apify-status")[0])
    except Exception as e:
        import traceback
        out["error"] = traceback.format_exc()[-1500:]
    path = os.path.join(os.path.dirname(STATS_PATH), "apify_status.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: {out.get('temp_snippet')} {out.get('error') or ''}")


APIFY_SYNC_NAME = "TJ360 - temporary Apify token sync"
APIFY_SYNC_CODE = r"""/**
 * TEMPORARY (site_ops.py apify-sync). Admins only. Copies the Apify token from
 * the GitHub secret APIFY_API_KEY into the TJ360 Apify Importer's settings, so
 * the key lives in one place. Never returns the token. The same run
 * deactivates this snippet once it has answered.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/apify-token', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $request ) {
            if ( defined( 'TJ360_APIFY_TOKEN' ) && TJ360_APIFY_TOKEN ) {
                return array( 'changed' => false, 'reason' => 'TJ360_APIFY_TOKEN is defined in wp-config.php and overrides the setting' );
            }
            $new = (string) preg_replace( '/[\s\x{200B}-\x{200D}\x{FEFF}\x{00A0}]+/u', '', (string) $request->get_param( 'token' ) );
            if ( strlen( $new ) < 20 ) {
                return new WP_Error( 'bad_token', 'token missing or too short', array( 'status' => 400 ) );
            }
            $s = get_option( 'tj360apify_settings', array() );
            if ( ! is_array( $s ) ) {
                return new WP_Error( 'no_settings', 'importer settings not found', array( 'status' => 500 ) );
            }
            $old = isset( $s['token'] ) ? (string) $s['token'] : '';
            if ( hash_equals( $old, $new ) ) {
                return array( 'changed' => false, 'reason' => 'already the same token' );
            }
            $s['token'] = $new;
            update_option( 'tj360apify_settings', $s, false );
            $saved = get_option( 'tj360apify_settings', array() );
            return array( 'changed' => true, 'saved_ok' => isset( $saved['token'] ) && hash_equals( (string) $saved['token'], $new ),
                          'old_len' => strlen( $old ), 'new_len' => strlen( $new ) );
        },
    ) );
} );
"""


def apify_sync(args):
    """Copy the GitHub secret APIFY_API_KEY into the TJ360 Apify Importer, after checking it with Apify.

    The importer stores its own copy of the token (tj360apify_settings['token'])
    and the GitHub workflows read APIFY_API_KEY. When the token was replaced in
    Apify around 11 Nov 2026, both copies went stale and new-job intake stopped.
    With this task the GitHub secret is the only copy anyone updates; the
    weekly site_ops run (and a manual dispatch) pushes it to the plugin. Does
    nothing when the secret is empty, rejected by Apify, or already the same.
    Undo: paste the previous token in the importer's settings page.
    """
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    token = re.sub(r"\s+", "", os.getenv("APIFY_API_KEY") or "")
    try:
        if not token:
            out["result"] = "skipped: GitHub secret APIFY_API_KEY is empty"
            print("::warning::APIFY_API_KEY secret is empty; add it in GitHub → Settings → Secrets → Actions.")
            return
        try:
            req = urllib.request.Request("https://api.apify.com/v2/users/me",
                                         headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                me = json.loads(r.read()).get("data") or {}
            out["apify_user"] = me.get("username")
        except urllib.error.HTTPError as e:
            out["result"] = f"skipped: Apify rejected the secret (HTTP {e.code})"
            print(f"::error::Apify rejected APIFY_API_KEY (HTTP {e.code}); the importer was not changed.")
            return
        if args.dry_run:
            out["result"] = "dry run: secret is valid, importer not changed"
            return
        res, out["temp_snippet"] = _with_temp_snippet(
            APIFY_SYNC_NAME, APIFY_SYNC_CODE, "Temporary Apify token sync from GitHub. Safe to delete.",
            lambda: _req("POST", "/tj360/v1/apify-token", {"token": token})[0])
        out["importer"] = res
        out["result"] = "updated" if res.get("changed") else f"unchanged: {res.get('reason')}"
        log(f"Apify importer token: {out['result']}")
    except Exception as e:
        import traceback
        out["error"] = re.sub(r"apify_api_\w+", "apify_api_[hidden]", traceback.format_exc()[-1500:])
        print("::error::apify-sync failed; see stats/apify_sync.json")
    finally:
        path = os.path.join(os.path.dirname(STATS_PATH), "apify_sync.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        log(f"Wrote {path}: {out.get('result') or out.get('error')}")


APIFY_DAYS_NAME = "TJ360 - temporary Apify scrape days"
APIFY_DAYS_CODE = r"""/**
 * TEMPORARY (site_ops.py apify-days). Admins only. Reads, and with days= sets,
 * the TJ360 Apify Importer's scrape days (tj360apify_settings['scrape_days']).
 * Never returns the token. The same run deactivates this snippet.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/apify-days', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $request ) {
            $s = get_option( 'tj360apify_settings', array() );
            if ( ! is_array( $s ) ) {
                return new WP_Error( 'no_settings', 'importer settings not found', array( 'status' => 500 ) );
            }
            $out = array();
            foreach ( array( 'scrape_days', 'scrape_time', 'scrape_window', 'pub_days', 'pub_times', 'push_days' ) as $k ) {
                $out[ $k ] = isset( $s[ $k ] ) ? $s[ $k ] : null;
            }
            $f = WP_PLUGIN_DIR . '/tj360-apify-importer/tj360-apify-importer.php';
            if ( is_readable( $f ) ) {
                $lines = file( $f );
                $out['due_slots_code'] = array_map( 'rtrim', array_slice( $lines, 841, 20 ) );
                foreach ( $lines as $i => $l ) {
                    if ( strpos( $l, "'scrape_days'" ) !== false && count( $out['scrape_days_lines'] ?? array() ) < 6 ) {
                        $out['scrape_days_lines'][] = ( $i + 1 ) . ': ' . trim( $l );
                    }
                }
            }
            $days = $request->get_param( 'days' );
            if ( is_array( $days ) && $days ) {
                $out['before'] = $s['scrape_days'] ?? null;
                $s['scrape_days'] = array_values( $days );
                update_option( 'tj360apify_settings', $s, false );
                $saved = get_option( 'tj360apify_settings', array() );
                $out['after'] = $saved['scrape_days'] ?? null;
            }
            return $out;
        },
    ) );
} );
"""


def apify_days(args):
    """Read the Apify importer's scrape days; with TJ360_APIFY_DAYS set (JSON list) and no --dry-run, set them.

    Arun approved 23 Nov 2026 (item 17): run the paid LinkedIn scrape on
    Mon/Wed/Fri only, about US$4 a month, inside Apify's free US$5 credit.
    Result: stats/apify_days.json. Undo: set the previous list (saved there as "before").
    """
    want = os.getenv("TJ360_APIFY_DAYS", "").strip()
    body = {"days": json.loads(want)} if (want and not args.dry_run) else {}
    res, snip = _with_temp_snippet(APIFY_DAYS_NAME, APIFY_DAYS_CODE,
                                   "Temporary Apify scrape-days check. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/apify-days", body)[0])
    res["temp_snippet"] = snip
    res["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    res["dry_run"] = not body
    path = os.path.join(os.path.dirname(STATS_PATH), "apify_days.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}: scrape_days={res.get('after', res.get('scrape_days'))}")


LSCONF_NAME = "TJ360 - temporary LiteSpeed settings"
LSCONF_CODE = r"""/**
 * TEMPORARY (site_ops.py ls-conf). Admins only. Reads LiteSpeed Cache's page-cache,
 * optimisation, media and crawler settings (no keys or passwords), and with set={...}
 * changes the named ones through LiteSpeed's own update_confs, then purges the cache.
 * The same run deactivates this snippet.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/ls-conf', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $req ) {
            global $wpdb;
            $read = function () use ( $wpdb ) {
                $rows = $wpdb->get_results( "SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'litespeed.conf.%'" );
                $o = array();
                foreach ( $rows as $r ) {
                    $k = substr( $r->option_name, 15 );
                    if ( preg_match( '/key|pswd|password|token|secret|api|hash|_kv$|cdn-cloudflare_(email|zone)/i', $k ) ) { continue; }
                    if ( ! preg_match( '/^(cache|optm|media|img_optm|crawler|cdn|guest|object|browser|esi|purge)/', $k ) ) { continue; }
                    $v = maybe_unserialize( $r->option_value );
                    $o[ $k ] = is_string( $v ) ? substr( $v, 0, 300 ) : $v;
                }
                ksort( $o );
                return $o;
            };
            $out = array( 'version' => defined( 'LSCWP_V' ) ? LSCWP_V : '' );
            $set = $req->get_param( 'set' );
            if ( is_array( $set ) && $set ) {
                $before = $read();
                $out['before'] = array_intersect_key( $before, $set );
                \LiteSpeed\Conf::cls()->update_confs( $set );
                do_action( 'litespeed_purge_all' );
                $after = $read();
                $out['after'] = array_intersect_key( $after, $set );
            } else {
                $out['conf'] = $read();
            }
            return $out;
        },
    ) );
} );
"""


def ls_conf(args):
    """Read LiteSpeed settings (dry run), or set TJ360_LS_SET (JSON object) and purge. Result: stats/ls_conf.json.

    Speed work approved by Arun 23 Nov 2026 (items 26-28). Undo: run again with the
    "before" values from the result file.
    """
    want = os.getenv("TJ360_LS_SET", "").strip()
    body = {"set": json.loads(want)} if (want and not args.dry_run) else {}
    res, snip = _with_temp_snippet(LSCONF_NAME, LSCONF_CODE, "Temporary LiteSpeed settings read/set. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/ls-conf", body, timeout=120)[0])
    res["temp_snippet"] = snip
    res["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = os.path.join(os.path.dirname(STATS_PATH), "ls_conf.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    log(f"Wrote {path}")


AD_SLOT_ID = os.getenv("TJ360_AD_SLOT", "8878282853")  # AdSense display unit "TJ360 Sidebar" (Arun, 2026-11-16)
AD_CLIENT_LINE = """data-ad-client="' . $pub_id . '\""""


def ad_slot(args):
    """Give the 3 AdSense units on job and post pages a real ad unit ID.

    Snippet 206 (v8.1.0, live only) prints three <ins class="adsbygoogle"> units
    (top, mid-content, bottom) with data-ad-client but no data-ad-slot, so
    AdSense has no ad unit to fill them with: ~1 ad impression per 300 page
    views. This inserts data-ad-slot after each data-ad-client line in snippet
    206 -- a text insertion, nothing else in the snippet changes -- saves the
    previous code to backups/snippet_206_before_ad_slot.php, and purges the
    page cache. Undo: restore that file into snippet 206.
    """
    sn, _ = _req("GET", "/code-snippets/v1/snippets/206")
    code = sn.get("code") or ""
    if f'data-ad-slot="{AD_SLOT_ID}"' in code:
        if not sn.get("active"):
            # A code-only update leaves the snippet switched off; switch it back on.
            saved, _ = _req("POST", "/code-snippets/v1/snippets/206", {"active": True})
            log(f"Snippet 206 was inactive; reactivated: active={saved.get('active')}")
            if not saved.get("active"):
                print("::error::Snippet 206 is still INACTIVE")
                raise SystemExit(1)
            try:
                urllib.request.urlopen(urllib.request.Request(f"{WP_URL}/wp-json/litespeed/v1/purge_all", headers=wp_headers(), method="POST"), timeout=30)
                log("Page cache purged.")
            except Exception as e:
                log(f"Cache purge not available ({type(e).__name__}).")
            return
        log("Snippet 206 already carries the ad slot; nothing to do.")
        return
    n = code.count(AD_CLIENT_LINE)
    log(f"Snippet 206: {len(code)} bytes, {n} ad units without a slot.")
    if n != 3:
        raise SystemExit(f"Expected 3 ad units, found {n}; not changing anything.")
    new = code.replace(AD_CLIENT_LINE, AD_CLIENT_LINE + f'\n             data-ad-slot="{AD_SLOT_ID}"')
    if args.dry_run:
        log(f"[DRY RUN] would add data-ad-slot=\"{AD_SLOT_ID}\" to {n} units.")
        return
    os.makedirs("backups", exist_ok=True)
    with open("backups/snippet_206_before_ad_slot.php", "w", encoding="utf-8") as f:
        f.write(code)
    saved, _ = _req("POST", "/code-snippets/v1/snippets/206", {"code": new, "active": True})
    if not saved.get("active"):
        saved2, _ = _req("POST", "/code-snippets/v1/snippets/206", {"active": True})
        saved["active"] = saved2.get("active")
    ok = (saved.get("code") or "") == new and saved.get("active")
    log(f"Snippet 206 saved: code matches={ (saved.get('code') or '') == new }, active={saved.get('active')}")
    if not ok:
        print("::error::Snippet 206 did not save as expected; restore backups/snippet_206_before_ad_slot.php")
        raise SystemExit(1)
    try:
        urllib.request.urlopen(urllib.request.Request(f"{WP_URL}/wp-json/litespeed/v1/purge_all", headers=wp_headers(), method="POST"), timeout=30)
        log("Page cache purged.")
    except Exception as e:
        log(f"Cache purge via REST not available ({type(e).__name__}); pages refresh as the cache expires.")


PURGE_NAME = "TJ360 - temporary cache purge"
PURGE_CODE = r"""/**
 * TEMPORARY (site_ops.py purge-cache). Admins only. Empties the LiteSpeed page
 * cache once so a change reaches visitors. The same run deactivates it.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/purge-cache', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            do_action( 'litespeed_purge_all' );
            return array( 'purged' => true, 'at' => gmdate( 'c' ) );
        },
    ) );
} );
"""


def purge_cache(_args):
    """Empty the LiteSpeed page cache once (temporary admin-only route, switched off after)."""
    res, note = _with_temp_snippet(PURGE_NAME, PURGE_CODE, "Temporary cache purge. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/purge-cache", {})[0])
    log(f"Cache purge: {res} ({note})")


GUEST_NAME = "TJ360 - temporary LiteSpeed guest mode switch"
GUEST_CODE = r"""/**
 * TEMPORARY (site_ops.py guest-mode). Admins only. Reads, or switches, LiteSpeed's
 * Guest Mode. With it on, a first-time phone visitor gets the page twice (guest
 * page, then a reload after guest.vary.php). The same run deactivates this snippet.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/lscache-guest', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $req ) {
            $read = function () {
                $o = array();
                foreach ( array( 'guest', 'guest_optm', 'cache-mobile', 'cache_mobile' ) as $k ) {
                    $v = get_option( 'litespeed.conf.' . $k, null );
                    if ( null !== $v ) { $o[ $k ] = $v; }
                }
                return $o;
            };
            $before = $read();
            $set = $req->get_param( 'set' );
            $how = 'read only';
            if ( null !== $set && '' !== $set ) {
                $val = (bool) intval( $set );
                if ( class_exists( '\LiteSpeed\Conf' ) && method_exists( '\LiteSpeed\Conf', 'cls' ) ) {
                    \LiteSpeed\Conf::cls()->update_confs( array( 'guest' => $val ) );
                    $how = 'LiteSpeed update_confs';
                } else {
                    update_option( 'litespeed.conf.guest', $val );
                    $how = 'update_option';
                }
                do_action( 'litespeed_purge_all' );
            }
            return array( 'before' => $before, 'after' => $read(), 'how' => $how, 'version' => defined( 'LSCWP_V' ) ? LSCWP_V : '' );
        },
    ) );
} );
"""


def guest_mode(args):
    """Read LiteSpeed Guest Mode (dry run) or switch it off. Undo: task guest-mode-on."""
    body = {} if args.dry_run else {"set": 0}
    res, note = _with_temp_snippet(GUEST_NAME, GUEST_CODE, "Temporary LiteSpeed guest mode switch. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/lscache-guest", body)[0])
    log(f"Guest mode {'(dry run, read only)' if args.dry_run else 'switched off'}: {res} ({note})")


def guest_mode_on(args):
    """Undo guest-mode: switch LiteSpeed Guest Mode back on."""
    res, note = _with_temp_snippet(GUEST_NAME, GUEST_CODE, "Temporary LiteSpeed guest mode switch. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/lscache-guest", {"set": 1})[0])
    log(f"Guest mode switched back on: {res} ({note})")


SR_POINTER = re.compile(r"<p>The employer(?:'|&#8217;|’)s posting has the full description\. Open it from the\s*"
                        r"<a\b[^>]*href=\"([^\"]+)\"[^>]*>apply link</a>\.</p>")
SR_URL = re.compile(r"https://jobs\.smartrecruiters\.com/([^/?#\"]+)/(\d+)")


def sr_backfill(args):
    """Give live SmartRecruiters job pages the employer's description.

    Until PR #296 (2026-11-16) ServiceNow, Bosch and other SmartRecruiters jobs
    were published with one line, "The employer's posting has the full
    description", instead of the description. This finds published posts and
    job listings that still carry that line with a SmartRecruiters apply link,
    reads the posting from SmartRecruiters' public API and replaces only that
    line with the employer's text (same formatter and word cap as new jobs).
    A posting SmartRecruiters no longer serves is left alone (the retire job
    handles closed roles). Undo: WordPress keeps the previous revision.
    """
    import time
    import ats_scraper
    from deep_job_masterclass_engine import _description_html
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "dry_run": bool(args.dry_run),
           "found": 0, "updated": [], "gone": [], "other_ats": 0, "errors": []}
    cache = {}
    # The free company-board feed (the only source of these pages) started on 19 Oct 2026.
    since = "2026-10-18T00:00:00"
    for route in ("job-listings", "posts"):
        page = 1
        while page <= 80:
            items = None
            for attempt in range(3):  # the site is slow on pages of raw content; retry, never crash
                try:
                    items, _ = _req("GET", f"/wp/v2/{route}?status=publish&per_page=20&page={page}&context=edit"
                                           f"&after={since}&_fields=id,link,content", timeout=90)
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 400:
                        items = []
                        break
                    time.sleep(5)
                except Exception:
                    time.sleep(5)
            if items is None:
                out["errors"].append({"route": route, "page": page, "error": "page unreadable after 3 tries"})
                page += 1
                continue
            if not items:
                break
            for it in items:
                raw = (it.get("content") or {}).get("raw") or ""
                m = SR_POINTER.search(raw)
                if not m:
                    continue
                apply_url = html.unescape(m.group(1))
                sr = SR_URL.search(apply_url)
                if not sr:
                    out["other_ats"] += 1
                    continue
                out["found"] += 1
                detail = f"https://api.smartrecruiters.com/v1/companies/{sr.group(1)}/postings/{sr.group(2)}"
                if detail not in cache:
                    cache[detail] = ats_scraper.fetch_detail_description({"_sr_detail": detail, "description": ""})
                    time.sleep(0.4)
                body, words = _description_html(cache[detail], apply_url)
                if words < 40:
                    out["gone"].append({"id": it["id"], "route": route, "link": it.get("link")})
                    continue
                new = raw[:m.start()] + body + raw[m.end():]
                try:
                    if not args.dry_run:
                        _req("POST", f"/wp/v2/{route}/{it['id']}", {"content": new})
                    out["updated"].append({"id": it["id"], "route": route, "link": it.get("link"), "words": words})
                except Exception as e:
                    out["errors"].append({"id": it["id"], "route": route, "error": str(e)[:160]})
            if len(items) < 20:
                break
            page += 1
    path = os.path.join(os.path.dirname(STATS_PATH), "sr_backfill.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"SmartRecruiters backfill: found {out['found']}, {'would update' if args.dry_run else 'updated'} "
        f"{len(out['updated'])}, posting gone {len(out['gone'])}, errors {len(out['errors'])}, other ATS {out['other_ats']}.")


NOT_JOBS = {168627, 19981}  # editorial articles that share the old template; never draft these


def draft_no_apply(args):
    """Draft the old-template job posts that have no way to apply.

    stats/rebuild_report.json lists published posts on the pre-October template
    that carry no employer apply link (checked live 16 Nov: no Apply button,
    generic text, "Verified Opening" claims, many Germany roles). Arun approved
    unpublishing them on 2026-11-16. Each post is re-read first and is drafted
    only if it is still published, its title is "<role> at <company>", and it
    still has no apply link. Two editorial articles in the list are excluded.
    The list goes to stats/drafted_no_apply.json. Undo: publish the post again.
    """
    import time
    rep_path = os.path.join(os.path.dirname(STATS_PATH), "rebuild_report.json")
    todo = json.load(open(rep_path, encoding="utf-8")).get("skipped_no_apply_link") or []
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "dry_run": bool(args.dry_run),
           "listed": len(todo), "drafted": [], "kept": []}
    for row in todo:
        pid, route = row.get("id"), row.get("route") or "posts"
        if pid in NOT_JOBS or " at " not in (row.get("title") or ""):
            out["kept"].append({"id": pid, "title": row.get("title"), "why": "not a job post"})
            continue
        try:
            it, _ = _req("GET", f"/wp/v2/{route}/{pid}?context=edit&_fields=id,status,link,title,content,meta", timeout=90)
        except Exception as e:
            out["kept"].append({"id": pid, "title": row.get("title"), "why": f"unreadable: {str(e)[:80]}"})
            continue
        raw = (it.get("content") or {}).get("raw") or ""
        meta = it.get("meta") if isinstance(it.get("meta"), dict) else {}
        has_apply = str(meta.get("_application") or "").startswith("http") or re.search(r'href="https?://[^"]+"[^>]*>\s*Apply', raw)
        if it.get("status") == "draft" and not has_apply:
            # Drafted by an earlier run that stopped part-way; keep it in the list.
            out["drafted"].append({"id": pid, "route": route, "title": row.get("title"), "link": it.get("link")})
            continue
        if it.get("status") != "publish" or has_apply:
            out["kept"].append({"id": pid, "title": row.get("title"),
                                "why": "has an apply link now" if has_apply else f"status {it.get('status')}"})
            continue
        if not args.dry_run:
            done = False
            for attempt in range(3):  # the site times out under load; a draft is safe to repeat
                try:
                    _req("POST", f"/wp/v2/{route}/{pid}", {"status": "draft"}, timeout=90)
                    done = True
                    break
                except Exception:
                    time.sleep(6)
            if not done:
                out["kept"].append({"id": pid, "title": row.get("title"), "why": "site did not answer; try again"})
                continue
            time.sleep(1)
        out["drafted"].append({"id": pid, "route": route, "title": row.get("title"), "link": it.get("link")})
    path = os.path.join(os.path.dirname(STATS_PATH), "drafted_no_apply.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"{'Would draft' if args.dry_run else 'Drafted'} {len(out['drafted'])} of {out['listed']}; kept {len(out['kept'])}.")


CARDS_NAME = "TJ360 - category job cards"



REMOTE_AI_COMPANIES = {"mercor", "alignerr", "micro1", "afterquery", "snorkel ai", "prolific", "handshake"}


def draft_remote_dupes(args):
    """Draft remote-AI listings that the ledger does not track and that repeat a tracked one.

    On 22 Nov 2026 a remote_ai_jobs.py run published 12 listings and then failed
    before its ledger was saved; the next run published the same roles again
    (e.g. devops-infrastructure-engineer-remote-at-mercor and ...-mercor-2). The
    untracked copies never retire when the role closes. A listing is drafted only
    if it is published, its company is Mercor/Alignerr/micro1, its id is not in
    remote_ai_ledger.json, and a tracked live listing has the same title or the
    same apply link. Result: stats/drafted_remote_dupes.json. Undo: publish again.
    """
    ledger = json.load(open("remote_ai_ledger.json", encoding="utf-8"))
    tracked = {v.get("listing") for v in ledger.values() if v.get("status") == "live" and v.get("listing")}
    live = _get_all("/wp/v2/job-listings?status=publish&_fields=id,title,link,meta")
    def norm(j):
        return html.unescape((j.get("title") or {}).get("rendered") or "").strip().lower()
    remote = [j for j in live if ((j.get("meta") or {}).get("_company_name") or "").strip().lower() in REMOTE_AI_COMPANIES]
    keep_titles = {norm(j) for j in remote if j["id"] in tracked}
    keep_apply = {(j.get("meta") or {}).get("_application") for j in remote if j["id"] in tracked} - {None, ""}
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "dry_run": bool(args.dry_run),
           "remote_live": len(remote), "tracked_live": len(tracked), "drafted": [], "untracked_kept": []}
    for j in remote:
        if j["id"] in tracked:
            continue
        row = {"id": j["id"], "title": norm(j), "link": j.get("link")}
        if norm(j) in keep_titles or (j.get("meta") or {}).get("_application") in keep_apply:
            log(f"  {'would draft' if args.dry_run else 'drafting'} #{j['id']} {row['title']}")
            if not args.dry_run:
                _req("POST", f"/wp/v2/job-listings/{j['id']}", {"status": "draft"})
            out["drafted"].append(row)
        else:
            out["untracked_kept"].append(row)
    path = os.path.join(os.path.dirname(STATS_PATH), "drafted_remote_dupes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"{len(remote)} remote-AI listings live, {len(out['drafted'])} duplicates "
        f"{'found' if args.dry_run else 'drafted'}, {len(out['untracked_kept'])} untracked kept.")


def _category_cards(args, live):
    """Install the category job-card layout (snippets/category_job_cards.php). Preview = only with ?tj360_preview=1."""
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "category_job_cards.php"), encoding="utf-8").read()
    flag = "define( 'TJ360_CARDS_LIVE', false );"
    assert flag in code
    if live:
        code = code.replace(flag, "define( 'TJ360_CARDS_LIVE', true );")
    if args.dry_run:
        log(f"[DRY RUN] would save '{CARDS_NAME}' ({'LIVE' if live else 'preview only'}), {len(code)} bytes.")
        return
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == CARDS_NAME), None)
    body = {"name": CARDS_NAME, "code": code, "scope": "front-end", "active": True,
            "desc": "Job-card layout for category pages (approved by Arun 16 Nov 2026). Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{CARDS_NAME}' saved: active={saved.get('active')}, mode={'LIVE' if live else 'preview'}")
    if not saved.get("active"):
        print("::error::category cards snippet is not active")
        raise SystemExit(1)
    if live:
        purge_cache(args)


def category_cards_preview(args):
    _category_cards(args, live=False)


def category_cards_live(args):
    _category_cards(args, live=True)


def category_cards_off(args):
    """Undo: switch the category job-card layout off and purge the cache."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == CARDS_NAME), None)
    if existing and not args.dry_run:
        _req("POST", f"/code-snippets/v1/snippets/{existing['id']}", {"active": False})
        purge_cache(args)
    log(f"Category cards: {'switched off' if existing else 'not installed'}.")


# ---------------------------------------------------------------------------
# ad-css-fix: let AdSense size its own ad units (snippet 206's design CSS)
# ---------------------------------------------------------------------------
AD_CSS_MARK = "v8.2.0 ad-css-fix"
AD_CSS_BACKUP = "backups/snippet_206_before_ad_css_fix.php"
AD_CSS_EDITS = [
    # Snippet 206 forced display:flex (centred column), margin:auto and max-width:100%
    # onto every <ins class="adsbygoogle"> and every Auto ads container. Inside the
    # centred flex box the <ins> measured 0 px wide, so AdSense refused to load it
    # ("No slot size for availableWidth=0") -- no job-page ad has ever shown -- and on
    # phones it squeezed full-width ads into the column so their right edge was cut
    # off. Only our own wrappers keep the centring now.
    ("main ad rule",
     re.compile(r"\.google-auto-placed,\s*ins\.adsbygoogle,\s*\.adsbygoogle,\s*"
                r"(\.tj360-ad-slot,\s*\.tj360-calc-ad-slot,\s*\.code-block\s*\{)"),
     r"\1"),
    ("mobile margin rule",
     re.compile(r"\.google-auto-placed,\s*ins\.adsbygoogle,\s*\.adsbygoogle,\s*(\.tj360-ad-slot,\s*\.code-block\s*\{)"),
     r"\1"),
    ("iframe max-width rule",
     re.compile(r"(?:/\*[^*]*Iframes[^*]*\*/\s*)?div\[id\^=\"aswift_\"\],\s*iframe\[id\^=\"aswift_\"\],\s*"
                r"div\[id\^=\"google_ads_iframe_\"\],\s*iframe\[id\^=\"google_ads_iframe_\"\]\s*\{[^}]*\}"),
     "/* " + AD_CSS_MARK + ": AdSense sizes and centres its own iframes. max-width:100% here\n"
     "           squeezed full-width mobile ads into the text column and cut them off. */"),
    ("slot width rule",
     re.compile(r"(\.code-block ins\.adsbygoogle \{\s*margin-top: 0 !important;\s*margin-bottom: 0 !important;\s*\})"),
     r"\1" + """

        /* """ + AD_CSS_MARK + """: the ad fills the width of its slot, so AdSense can size it.
           Width and side margins stay with AdSense (no !important), so full-width
           responsive ads can reach the screen edges on phones. */
        .tj360-ad-slot > ins.adsbygoogle,
        .code-block ins.adsbygoogle {
            align-self: stretch !important;
            width: 100%;
        }
        @media (max-width: 640px) {
            /* Phones: full-width ads run edge to edge, so the slot drops its side frame. */
            .tj360-ad-slot {
                padding-left: 0 !important;
                padding-right: 0 !important;
                border-left: 0 !important;
                border-right: 0 !important;
                border-radius: 0 !important;
                box-shadow: none !important;
                background: transparent !important;
            }
        }"""),
]


def ad_css_fix(args):
    """Let AdSense size the ad units: four exact edits to snippet 206's CSS.

    Measured 21 Nov 2026 on a 375 px phone: both ad units on every job page
    logged "adsbygoogle.push() error: No slot size for availableWidth=0" and
    never loaded, Auto ads' in-page containers collapsed the same way, and the
    category-page ads that did load were squeezed to the column with their right
    edge cut off. Each edit must match exactly once or nothing is saved. The
    previous code is saved to backups/snippet_206_before_ad_css_fix.php (the
    workflow commits it). Undo: site_ops.py ad-css-undo.
    """
    sn, _ = _req("GET", "/code-snippets/v1/snippets/206")
    code = sn.get("code") or ""
    if AD_CSS_MARK in code:
        log("Snippet 206 already has the ad CSS fix; nothing to do.")
        return
    new = code
    for name, pattern, repl in AD_CSS_EDITS:
        new, n = pattern.subn(repl, new)
        if n != 1:
            raise SystemExit(f"{name}: expected 1 match in snippet 206, found {n}; nothing changed.")
        log(f"  {name}: 1 edit")
    # The CSS lives inside a single-quoted PHP echo; the new text must not end it.
    if "'" in "".join(r for _, _, r in AD_CSS_EDITS):
        raise SystemExit("Replacement text contains a single quote; it would break snippet 206.")
    log(f"Snippet 206: {len(code)} -> {len(new)} bytes.")
    if args.dry_run:
        log("[DRY RUN] nothing saved.")
        return
    os.makedirs("backups", exist_ok=True)
    with open(AD_CSS_BACKUP, "w", encoding="utf-8") as f:
        f.write(code)
    saved, _ = _req("POST", "/code-snippets/v1/snippets/206", {"code": new, "active": True})
    if not saved.get("active"):
        saved2, _ = _req("POST", "/code-snippets/v1/snippets/206", {"active": True})
        saved["active"] = saved2.get("active")
    ok = (saved.get("code") or "") == new and saved.get("active")
    log(f"Snippet 206 saved: code matches={(saved.get('code') or '') == new}, active={saved.get('active')}")
    if not ok:
        print(f"::error::Snippet 206 did not save as expected; run ad-css-undo to restore {AD_CSS_BACKUP}")
        raise SystemExit(1)
    purge_cache(args)


def ad_css_undo(args):
    """Restore snippet 206 from backups/snippet_206_before_ad_css_fix.php."""
    if not os.path.exists(AD_CSS_BACKUP):
        raise SystemExit(f"{AD_CSS_BACKUP} not found; nothing restored.")
    old = open(AD_CSS_BACKUP, encoding="utf-8").read()
    if args.dry_run:
        log(f"[DRY RUN] would restore {len(old)} bytes into snippet 206.")
        return
    saved, _ = _req("POST", "/code-snippets/v1/snippets/206", {"code": old, "active": True})
    log(f"Snippet 206 restored: matches={(saved.get('code') or '') == old}, active={saved.get('active')}")
    purge_cache(args)


# ---------------------------------------------------------------------------
# speed-fixes: Font Awesome kit, homepage banner, job-page overflow
# ---------------------------------------------------------------------------
SPEED_NAME = "TJ360 - mobile speed"


def speed_fixes(args):
    """Install snippets/mobile_speed.php as its own snippet (undo: speed-fixes-off)."""
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "mobile_speed.php"),
                encoding="utf-8").read()
    if args.dry_run:
        log(f"[DRY RUN] would save '{SPEED_NAME}', {len(code)} bytes.")
        return
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == SPEED_NAME), None)
    body = {"name": SPEED_NAME, "code": code, "scope": "front-end", "active": True,
            "desc": "Mobile speed: no Font Awesome kit, banner not lazy-loaded, job page fits phones. Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{SPEED_NAME}' saved: active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::mobile speed snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(args)


def speed_fixes_off(args):
    """Undo: switch the mobile speed snippet off and purge the cache."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == SPEED_NAME), None)
    if existing and not args.dry_run:
        _req("POST", f"/code-snippets/v1/snippets/{existing['id']}", {"active": False})
        purge_cache(args)
    log(f"Mobile speed snippet: {'switched off' if existing else 'not installed'}.")


HEADING_FONT_NAME = "TJ360 - heading font fix"


def heading_font(args):
    """Install snippets/heading_font.php: headings use the system font (real bold) instead of the
    half-loaded Plus Jakarta Sans that browsers fake-bolded. Undo: heading-font-off."""
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "heading_font.php"),
                encoding="utf-8").read()
    if code.startswith("<?php"):
        code = code[len("<?php"):].lstrip("\n")
    if args.dry_run:
        log(f"[DRY RUN] would save '{HEADING_FONT_NAME}', {len(code)} bytes.")
        return
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == HEADING_FONT_NAME), None)
    body = {"name": HEADING_FONT_NAME, "code": code, "scope": "front-end", "active": True,
            "desc": "Headings use the system font with real bold weights (Plus Jakarta Sans only half-loaded). Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{HEADING_FONT_NAME}' saved: active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::heading font snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(args)


def heading_font_off(args):
    """Undo: switch the heading font snippet off and purge the cache."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == HEADING_FONT_NAME), None)
    if existing and not args.dry_run:
        _req("POST", f"/code-snippets/v1/snippets/{existing['id']}", {"active": False})
        purge_cache(args)
    log(f"Heading font snippet: {'switched off' if existing else 'not installed'}.")


DELAY_NAME = "TJ360 - load ads and trackers after first scroll or tap"


def delay_3p(args):
    """Install snippets/delay_third_party.php (speed item 26, approved by Arun 23 Nov). Undo: delay-3p-off."""
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "delay_third_party.php"),
                encoding="utf-8").read()
    if args.dry_run:
        log(f"[DRY RUN] would save '{DELAY_NAME}', {len(code)} bytes.")
        return
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == DELAY_NAME), None)
    body = {"name": DELAY_NAME, "code": code, "scope": "front-end", "active": True,
            "desc": "Speed: Google ads, Tag Manager and Webpushr start on the first scroll, tap or key press. Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{DELAY_NAME}' saved: active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::delay snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(args)


def delay_3p_off(args):
    """Undo delay-3p: switch the snippet off and purge the cache."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == DELAY_NAME), None)
    if existing and not args.dry_run:
        _req("POST", f"/code-snippets/v1/snippets/{existing['id']}", {"active": False})
        purge_cache(args)
    log(f"Delay snippet: {'switched off' if existing else 'not installed'}.")


def page_dump(args):
    """Read-only: save the raw content of pages (TJ360_PAGES, comma-separated slugs) and any snippet
    whose code mentions one of TJ360_FIND (comma-separated) to stats/pages/. For reviewing tools before a rewrite."""
    slugs = [x.strip() for x in (os.getenv("TJ360_PAGES") or "in-hand-salary-calculator,tech-salary-calculator,cv-builder,salary-tools").split(",") if x.strip()]
    finds = [x.strip().lower() for x in (os.getenv("TJ360_FIND") or "calculator,cv-builder,ctc").split(",") if x.strip()]
    outdir = os.path.join(os.path.dirname(STATS_PATH), "pages")
    os.makedirs(outdir, exist_ok=True)
    for slug in slugs:
        rows, _ = _req("GET", f"/wp/v2/pages?slug={slug}&context=edit&status=publish,draft,private&_fields=id,slug,status,link,title,content,template,meta,modified")
        with open(os.path.join(outdir, f"{slug}.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        log(f"page {slug}: {len(rows)} found" + (f", {len((rows[0].get('content') or {}).get('raw') or '')} chars" if rows else ""))
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    hits = []
    for x in snippets:
        code = (x.get("code") or "")
        if any(f in code.lower() for f in finds):
            hits.append({"id": x.get("id"), "name": x.get("name"), "active": x.get("active"), "code": code})
    with open(os.path.join(outdir, "snippets_matching.json"), "w", encoding="utf-8") as f:
        json.dump(hits, f, ensure_ascii=False, indent=1)
    log(f"{len(hits)} snippets mention {finds}")


def post_a_job(args):
    """Post a Job page (id 8). Arun picked the Clean cards design with honest wording and asked
    (16 Dec 2026) that his WhatsApp number not be on the site. HIKE_STEP picks one step:
      scan - read-only: list every page, post, job, widget, menu link, snippet and rendered page
             that shows the WhatsApp number or a wa.me link; also report what decides job order
             (featured first) and whether a contact page exists. Saved to stats/pages/wa_scan.json
      page - back up page 8 to backups/pages/post-a-job-<date>.html, then replace it with
             tools_pages/post-a-job.html (undo: paste the backup back)"""
    step = (os.getenv("HIKE_STEP") or "scan").strip()
    needles = ["9488344161", "wa.me/"]
    outdir = os.path.join(os.path.dirname(STATS_PATH), "pages")
    os.makedirs(outdir, exist_ok=True)
    if step == "scan":
        out = {"content": [], "widgets": [], "menus": [], "snippets": [], "rendered": {}, "order": {}}
        for kind in ("pages", "posts", "job-listings"):
            for n in needles:
                try:
                    rows = _get_all(f"/wp/v2/{kind}?search={urllib.parse.quote(n)}&status=publish,draft,private&context=edit&_fields=id,slug,status,link,content", max_pages=5)
                except Exception as e:  # noqa: BLE001
                    out["content"].append({"type": kind, "error": str(e)[:120]})
                    continue
                for r in rows:
                    raw = (r.get("content") or {}).get("raw") or ""
                    found = [x for x in needles if x in raw]
                    if found and not any(c.get("id") == r["id"] for c in out["content"]):
                        out["content"].append({"type": kind, "id": r["id"], "slug": r.get("slug"), "status": r.get("status"), "link": r.get("link"), "found": found})
        try:
            for w in _req("GET", "/wp/v2/widgets?context=edit")[0] or []:
                blob = json.dumps(w)
                if any(x in blob for x in needles):
                    out["widgets"].append({"id": w.get("id"), "sidebar": w.get("sidebar")})
        except Exception as e:  # noqa: BLE001
            out["widgets"].append({"error": str(e)[:120]})
        try:
            for i in _get_all("/wp/v2/menu-items?context=edit"):
                if any(x in (i.get("url") or "") for x in needles):
                    out["menus"].append({"id": i["id"], "title": (i.get("title") or {}).get("rendered"), "url": i.get("url")})
        except Exception as e:  # noqa: BLE001
            out["menus"].append({"error": str(e)[:120]})
        snippets, _ = _req("GET", "/code-snippets/v1/snippets")
        for x in snippets:
            code = x.get("code") or ""
            if any(n in code for n in needles):
                out["snippets"].append({"id": x.get("id"), "name": x.get("name"), "active": x.get("active")})
            if re.search(r"_featured|job_manager_get_listings_args|orderby", code) and x.get("active"):
                out["order"].setdefault("snippets", []).append({"id": x.get("id"), "name": x.get("name"),
                    "lines": [l.strip()[:160] for l in code.splitlines() if re.search(r"_featured|orderby|job_manager_get_listings", l)][:6]})
        jobs_page, _ = _req("GET", "/wp/v2/pages?slug=jobs&context=edit&_fields=id,content")
        if jobs_page:
            out["order"]["jobs_page_shortcodes"] = re.findall(r"\[jobs[^\]]*\]", (jobs_page[0].get("content") or {}).get("raw") or "")
        try:
            feat, total = _req("GET", "/wp/v2/job-listings?per_page=1&_fields=id&meta_key=_featured&meta_value=1")
            out["order"]["featured_query_total"] = total
        except Exception as e:  # noqa: BLE001
            out["order"]["featured_query_total"] = str(e)[:80]
        for slug in ("contact", "contact-us"):
            rows, _ = _req("GET", f"/wp/v2/pages?slug={slug}&_fields=id,slug,status,link")
            if rows:
                out["contact_page"] = rows[0]
        job = None
        try:
            job = (_req("GET", "/wp/v2/job-listings?per_page=1&_fields=link")[0] or [{}])[0].get("link")
        except Exception:  # noqa: BLE001
            pass
        for url in [WP_URL + "/", WP_URL + "/jobs/", WP_URL + "/post-a-job/", WP_URL + "/contact/", job]:
            if not url:
                continue
            try:
                h = _fetch_page(url)
                out["rendered"][url] = {"wa_links": sorted(set(re.findall(r"https?://(?:api\.)?wa\.me/[0-9]+[^\"'\s<]*|https?://api\.whatsapp\.com/send\?phone=[0-9]+", h)))[:10],
                                        "number": "9488344161" in h, "featured_class": "job_position_featured" in h}
            except Exception as e:  # noqa: BLE001
                out["rendered"][url] = {"error": str(e)[:120]}
        with open(os.path.join(outdir, "wa_scan.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        log(json.dumps(out)[:3000])
        return
    if step == "page":
        row, _ = _req("GET", "/wp/v2/pages/8?context=edit&_fields=id,slug,status,content")
        if row.get("slug") != "post-a-job":
            log(f"page 8 slug is {row.get('slug')!r}, not post-a-job: stopping")
            sys.exit(1)
        new = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools_pages", "post-a-job.html"), encoding="utf-8").read()
        old = (row.get("content") or {}).get("raw") or ""
        os.makedirs("backups/pages", exist_ok=True)
        bpath = f"backups/pages/post-a-job-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.html"
        if not os.path.exists(bpath):
            with open(bpath, "w", encoding="utf-8") as f:
                f.write(old)
        if args.dry_run:
            log(f"[DRY RUN] would replace page 8 ({len(old)} -> {len(new)} chars)")
            return
        _req("POST", "/wp/v2/pages/8", {"content": new}, timeout=120)
        log(f"page 8 updated ({len(old)} -> {len(new)} chars), backup {bpath}")
        purge_cache(args)
        return
    if step in ("jobs-order", "jobs-order-undo"):
        # Arun said yes (16 Dec 2026): featured jobs first on the Jobs page, then newest.
        rows, _ = _req("GET", "/wp/v2/pages?slug=jobs&context=edit&_fields=id,content")
        pid, raw = rows[0]["id"], (rows[0].get("content") or {}).get("raw") or ""
        frm, to = ('orderby="date"', 'orderby="featured"') if step == "jobs-order" else ('orderby="featured"', 'orderby="date"')
        if raw.count("[jobs ") != 1 or frm not in raw:
            log(f"jobs page {pid}: expected one [jobs] with {frm}; nothing changed")
            sys.exit(1)
        os.makedirs("backups/pages", exist_ok=True)
        bpath = f"backups/pages/jobs-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.html"
        if not os.path.exists(bpath):
            with open(bpath, "w", encoding="utf-8") as f:
                f.write(raw)
        if args.dry_run:
            log(f"[DRY RUN] would set {to} on jobs page {pid}")
            return
        _req("POST", f"/wp/v2/pages/{pid}", {"content": raw.replace(frm, to, 1)}, timeout=120)
        log(f"jobs page {pid}: {frm} -> {to}, backup {bpath}")
        purge_cache(args)
        return
    if step in ("submit-checks", "submit-checks-off", "razorpay", "razorpay-off"):
        rzp = step.startswith("razorpay")
        name = "TJ360 - Razorpay paid job plans" if rzp else "TJ360 - employer job submission checks"
        fname = "razorpay_jobs.php" if rzp else "job_submission.php"
        code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", fname), encoding="utf-8").read()
        code = re.sub(r"^<\?php\s*", "", code)
        snippets, _ = _req("GET", "/code-snippets/v1/snippets")
        existing = next((x for x in snippets if (x.get("name") or "") == name), None)
        if step.endswith("-off"):
            if existing and existing.get("active"):
                _req("POST", f"/code-snippets/v1/snippets/{existing['id']}", {"active": False})
                log(f"snippet #{existing['id']} switched off")
                purge_cache(args)
            else:
                log("snippet not active; nothing to do")
            return
        if args.dry_run:
            log(f"[DRY RUN] would {'update' if existing else 'create'} '{name}'")
            return
        body = {"name": name, "code": code, "scope": "global", "active": True,
                "desc": ("Razorpay payment links for Featured / Hiring pack job plans; keys at Settings > TJ360 Razorpay; off until ticked there." if rzp else
                         "Self-service job posting: no account needed, every job waits for review, work email + spam guard + quality checks. Auto-publish off unless option tj360_job_autopublish is 1.")}
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
        if not saved.get("active"):
            saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
        log(f"snippet #{saved.get('id')} saved, active={saved.get('active')}")
        purge_cache(args)
        return
    if step == "submit-page":
        rows, _ = _req("GET", "/wp/v2/pages?slug=submit-a-job&status=publish,draft,private&_fields=id,status")
        body = {"title": "Submit a Job", "slug": "submit-a-job", "status": "publish",
                "content": "<!-- wp:paragraph -->\n<p>Post your tech or engineering job for free. We check every job before it goes live, usually within a day. Please use your company email.</p>\n<!-- /wp:paragraph -->\n\n<!-- wp:shortcode -->\n[submit_job_form]\n<!-- /wp:shortcode -->"}
        if args.dry_run:
            log(f"[DRY RUN] would {'update' if rows else 'create'} /submit-a-job/")
            return
        saved, _ = _req("POST", f"/wp/v2/pages/{rows[0]['id']}" if rows else "/wp/v2/pages", body)
        log(f"page {saved.get('id')} /submit-a-job/ {saved.get('status')}")
        purge_cache(args)
        return
    if step == "submit-cleanup":
        # Delete only the test job sent through the form: exact test title, never a published job.
        title = "TJ360 TEST JOB - please ignore"
        rows = _get_all("/wp/v2/job-listings?status=pending,draft,preview,private&context=edit&_fields=id,status,title&orderby=date&order=desc", max_pages=1)
        hits = [r for r in rows if ((r.get("title") or {}).get("raw") or "").strip() == title]
        log(f"newest non-public jobs: {[(r['id'], r['status'], (r.get('title') or {}).get('raw')) for r in rows[:8]]}")
        for r in hits:
            try:
                m, _ = _req("GET", f"/wp/v2/job-listings/{r['id']}?context=edit&_fields=id,meta")
            except Exception:  # noqa: BLE001
                m = {}
            if args.dry_run:
                log(f"[DRY RUN] would delete test job {r['id']} ({r['status']})")
                continue
            _req("DELETE", f"/wp/v2/job-listings/{r['id']}?force=true")
            log(f"deleted test job {r['id']} ({r['status']})")
        if not hits:
            log("no test job found")
        return
    if step == "policy-drafts":
        # Unpublished drafts for Arun to review (never published by this step).
        here = os.path.dirname(os.path.abspath(__file__))
        for slug, title, fname in (("refund-and-cancellation-policy", "Refund and Cancellation Policy", "refund-policy.html"),
                                   ("shipping-and-delivery-policy", "Shipping and Delivery Policy", "shipping-policy.html")):
            content = open(os.path.join(here, "tools_pages", fname), encoding="utf-8").read()
            rows, _ = _req("GET", f"/wp/v2/pages?slug={slug}&status=publish,draft,private,pending&context=edit&_fields=id,status")
            if rows and rows[0].get("status") == "publish":
                log(f"{slug} is already published (page {rows[0]['id']}): left as it is")
                continue
            if args.dry_run:
                log(f"[DRY RUN] would save draft {slug}")
                continue
            saved, _ = _req("POST", f"/wp/v2/pages/{rows[0]['id']}" if rows else "/wp/v2/pages",
                            {"title": title, "slug": slug, "status": "draft", "content": content})
            log(f"draft page {saved.get('id')} {slug} ({saved.get('status')})")
        return
    if step == "selfserve-scan":
        # Read-only: what the site already has for employers posting jobs themselves.
        out = {"pages_with_form": [], "plugins": [], "settings": {}}
        for sc in ("submit_job_form", "job_dashboard"):
            rows = _get_all(f"/wp/v2/pages?search={sc}&status=publish,draft,private&context=edit&_fields=id,slug,status,link,content", max_pages=3)
            for r in rows:
                if sc in ((r.get("content") or {}).get("raw") or ""):
                    out["pages_with_form"].append({"shortcode": sc, "id": r["id"], "slug": r.get("slug"), "status": r.get("status")})
        try:
            for pl in _req("GET", "/wp/v2/plugins?_fields=plugin,name,status,version")[0] or []:
                out["plugins"].append({k: pl.get(k) for k in ("plugin", "name", "status", "version")})
        except Exception as e:  # noqa: BLE001
            out["plugins"] = str(e)[:120]
        try:
            st, _ = _req("GET", "/wp/v2/settings")
            out["settings"] = {k: v for k, v in (st or {}).items() if re.search(r"job|regist|default_role|admin_email|users_can", k)}
        except Exception as e:  # noqa: BLE001
            out["settings"] = str(e)[:120]
        with open(os.path.join(outdir, "selfserve_scan.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        log(json.dumps(out)[:4000])
        return
    log(f"unknown HIKE_STEP {step!r}")
    sys.exit(1)


TOOL_PAGES = {
    "in-hand-salary-calculator": None,   # existing pages keep their titles
    "tech-salary-calculator": None,
    "remote-income-calculator": "Remote Income Calculator: US$ Pay to Rupees After Tax",
    "notice-period-calculator": "Notice Period and Buyout Calculator",
    "gratuity-calculator": "Gratuity Calculator (New Labour Codes)",
    "job-offer-comparison-calculator": "Job Offer Comparison Calculator: Which Offer Pays More?",
    "hourly-salary-converter": "Hourly to Salary Converter (Any Currency)",
    "salary-tools": None,
}
TOOL_MENU = [("Salary Hike Calculator", "tech-salary-calculator"), ("Remote Income Calculator", "remote-income-calculator"),
             ("Notice Period Calculator", "notice-period-calculator"), ("Gratuity Calculator", "gratuity-calculator"),
             ("Job Offer Comparison", "job-offer-comparison-calculator"),
             ("Hourly to Salary Converter", "hourly-salary-converter")]


def tool_page_fix(args):
    """Undo a duplicate made by tools-publish on 16 Dec 2026: it created a new page at
    /tech-salary-calculator/ because the old one (id 19881) was no longer published.
    Reports both pages and the slug's other pages, then moves the new page (193521) to draft."""
    out = {}
    for pid in (19881, 193521, 19921):
        try:
            row, _ = _req("GET", f"/wp/v2/pages/{pid}?context=edit&_fields=id,slug,status,link,date,modified,title")
            out[pid] = {k: row.get(k) for k in ("slug", "status", "link", "date", "modified")}
            out[pid]["title"] = (row.get("title") or {}).get("raw")
        except Exception as e:  # noqa: BLE001
            out[pid] = {"error": str(e)[:120]}
        log(f"page {pid}: {out[pid]}")
    new = out.get(193521) or {}
    if new.get("slug") == "tech-salary-calculator" and (new.get("date") or "").startswith("2026-12-16") and new.get("status") == "publish":
        if args.dry_run:
            log("[DRY RUN] would move page 193521 to draft")
        else:
            _req("POST", "/wp/v2/pages/193521", {"status": "draft"})
            log("page 193521 moved to draft")
            purge_cache(args)
    else:
        log("page 193521 left as it is")


def hike_fix(args):
    """Arun said yes (16 Dec 2026) to: remove the extra "Salary Hike Calculator" menu link that
    tools-publish added today, and bring /salary-calculator/ (page 19921, the CTC Hike Calculator the
    menu links to) up to this year's tax rules. HIKE_STEP picks one step:
      dump  - read-only: save page 19921's raw content to stats/pages/salary-calculator.json
      menu  - delete the one menu link titled "Salary Hike Calculator" to /tech-salary-calculator/
              under "Salary & Tools" that was created today (only if exactly one matches)
      page  - back up page 19921's content to backups/pages/salary-calculator-<date>.html, then
              replace it with tools_pages/salary-calculator.html (undo: paste the backup back)"""
    step = (os.getenv("HIKE_STEP") or "dump").strip()
    outdir = os.path.join(os.path.dirname(STATS_PATH), "pages")
    os.makedirs(outdir, exist_ok=True)
    row, _ = _req("GET", "/wp/v2/pages/19921?context=edit&_fields=id,slug,status,link,title,content,modified")
    if row.get("slug") != "salary-calculator":
        log(f"page 19921 slug is {row.get('slug')!r}, not salary-calculator: stopping")
        sys.exit(1)
    if step == "dump":
        with open(os.path.join(outdir, "salary-calculator.json"), "w", encoding="utf-8") as f:
            json.dump(row, f, ensure_ascii=False, indent=1)
        log(f"page 19921 saved, {len((row.get('content') or {}).get('raw') or '')} chars, modified {row.get('modified')}")
        return
    if step == "menu":
        menus, _ = _req("GET", "/wp/v2/menus?per_page=50")
        hits = []
        for m in menus or []:
            items = _get_all(f"/wp/v2/menu-items?menus={m['id']}&context=edit")
            parents = {i["id"] for i in items if html.unescape((i.get("title") or {}).get("rendered") or "").strip().lower() == "salary & tools"}
            for i in items:
                t = html.unescape((i.get("title") or {}).get("rendered") or "").strip()
                if t == "Salary Hike Calculator" and (i.get("url") or "").rstrip("/").endswith("/tech-salary-calculator") and i.get("parent") in parents:
                    hits.append((m.get("name"), i["id"], i.get("url")))
        log(f"matching menu links: {hits}")
        if len(hits) != 1:
            log("not exactly one match: nothing removed")
            sys.exit(1)
        if args.dry_run:
            log(f"[DRY RUN] would remove menu link {hits[0][1]}")
            return
        _req("DELETE", f"/wp/v2/menu-items/{hits[0][1]}?force=true")
        log(f"removed menu link {hits[0][1]} from {hits[0][0]}")
        purge_cache(args)
        return
    if step == "page":
        new = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools_pages", "salary-calculator.html"), encoding="utf-8").read()
        old = (row.get("content") or {}).get("raw") or ""
        os.makedirs("backups/pages", exist_ok=True)
        bpath = f"backups/pages/salary-calculator-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.html"
        if not os.path.exists(bpath):
            with open(bpath, "w", encoding="utf-8") as f:
                f.write(old)
        if args.dry_run:
            log(f"[DRY RUN] would replace page 19921 ({len(old)} -> {len(new)} chars)")
            return
        _req("POST", "/wp/v2/pages/19921", {"content": new}, timeout=120)
        log(f"page 19921 updated ({len(old)} -> {len(new)} chars), backup {bpath}")
        purge_cache(args)
        return
    log(f"unknown HIKE_STEP {step!r}")
    sys.exit(1)


def tools_publish(args):
    """Publish the salary tools built by tools_pages/build.py (Arun asked 24 Nov 2026).

    Existing pages: content replaced, old content saved to backups/pages/<slug>-<date>.html
    first (undo: paste it back). New pages are created and published. Missing tool links are
    added under the "Salary & Tools" menu item. Then the cache is purged.
    """
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools_pages"))
    import build as tools_build
    built = tools_build.build()
    built["salary-tools"] = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools_pages", "salary-tools.html"),
                                 encoding="utf-8").read()
    os.makedirs("backups/pages", exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    result = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "dry_run": bool(args.dry_run), "pages": {}}
    for slug, title in TOOL_PAGES.items():
        rows, _ = _req("GET", f"/wp/v2/pages?slug={slug}&context=edit&status=publish,draft&_fields=id,link,status,content")
        if not rows:
            hidden, _ = _req("GET", f"/wp/v2/pages?search={slug.replace('-', ' ')}&context=edit&status=private,pending,future,trash&_fields=id,slug,status")
            if any((h.get("slug") or "").startswith(slug) for h in (hidden or [])):
                log(f"{slug}: skipped, the page exists but is not published ({[(h['id'], h['status']) for h in hidden]})")
                result["pages"][slug] = {"action": "skipped", "hidden": hidden}
                continue
        if rows:
            pid = rows[0]["id"]
            old = (rows[0].get("content") or {}).get("raw") or ""
            bpath = f"backups/pages/{slug}-{day}.html"
            if not os.path.exists(bpath):   # never overwrite the first (pre-change) copy
                with open(bpath, "w", encoding="utf-8") as f:
                    f.write(old)
            if not args.dry_run:
                _req("POST", f"/wp/v2/pages/{pid}", {"content": built[slug]}, timeout=120)
            result["pages"][slug] = {"id": pid, "action": "updated", "old_chars": len(old), "new_chars": len(built[slug])}
        else:
            if not args.dry_run:
                page, _ = _req("POST", "/wp/v2/pages", {"title": title, "slug": slug, "content": built[slug], "status": "publish"}, timeout=120)
                pid = page["id"]
            else:
                pid = None
            result["pages"][slug] = {"id": pid, "action": "created", "new_chars": len(built[slug])}
        log(f"{slug}: {result['pages'][slug]['action']}{' (dry run)' if args.dry_run else ''}")
    # Menu: add missing tool links under "Salary & Tools".
    menus, _ = _req("GET", "/wp/v2/menus?per_page=50")
    added, seen = [], []
    for m in menus or []:
        items = _get_all(f"/wp/v2/menu-items?menus={m['id']}")
        seen.append({"menu": m.get("name"), "id": m["id"], "items": len(items),
                     "top": [html.unescape((i.get("title") or {}).get("rendered") or "") for i in items if not i.get("parent")][:15]})
        parent = next((i for i in items if html.unescape((i.get("title") or {}).get("rendered") or "").strip().lower()
                       in ("salary & tools", "salary &amp; tools")), None)
        if not parent:
            continue
        kids = [i for i in items if i.get("parent") == parent["id"]]
        have = {(i.get("url") or "").rstrip("/").split("/")[-1] for i in kids}
        if "salary-calculator" in have:   # the CTC Hike Calculator link already covers the hike tool
            have.add("tech-salary-calculator")
        order = max([i.get("menu_order") or 0 for i in kids] or [0])
        for label, slug in TOOL_MENU:
            if slug in have:
                continue
            order += 1
            if not args.dry_run:
                _req("POST", "/wp/v2/menu-items", {"title": label, "type": "custom", "url": f"{WP_URL.rstrip('/')}/{slug}/",
                                                    "menus": m["id"], "parent": parent["id"], "menu_order": order, "status": "publish"})
            added.append(f"{m.get('name')}: {label}")
    result["menu_added"] = added
    result["menus_seen"] = seen
    log(f"Menu items {'to add' if args.dry_run else 'added'}: {added}")
    with open(os.path.join(os.path.dirname(STATS_PATH), "tools_publish.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    if not args.dry_run:
        purge_cache(args)


def schema_check(args):
    """Read-only: for the 10 newest job listings, save each page's live JobPosting block(s) in full
    next to the listing's own location, company and job types, plus whether the page was served
    from cache. Answers "does each job page carry a valid location for Google for Jobs?"
    (jobLocation, or jobLocationType TELECOMMUTE with applicantLocationRequirements). -> stats/schema_check.json"""
    rows, _ = _req("GET", "/wp/v2/job-listings?per_page=10&_fields=id,link,date,meta,job-types")
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": []}
    for j in rows or []:
        meta = j.get("meta") or {}
        item = {"id": j["id"], "link": j["link"], "date": j.get("date"),
                "location": meta.get("_job_location"), "company": meta.get("_company_name"),
                "job_types": j.get("job-types")}
        for variant, url in (("as_served", j["link"]), ("uncached", j["link"] + ("&" if "?" in j["link"] else "?") + "tj360nocache=" + str(int(time.time())))):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": wp_headers()["User-Agent"]})
                with urllib.request.urlopen(req, timeout=45) as res:
                    page = res.read().decode("utf-8", "replace")
                    cache = res.headers.get("x-litespeed-cache") or res.headers.get("X-LiteSpeed-Cache")
                blocks = []
                for m in re.finditer(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, re.S):
                    try:
                        data = json.loads(m.group(1))
                    except ValueError:
                        continue
                    nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
                    for node in nodes if isinstance(nodes, list) else []:
                        if isinstance(node, dict) and node.get("@type") == "JobPosting":
                            node = dict(node)
                            node["description"] = f"<{len(node.get('description') or '')} chars>"
                            blocks.append(node)
                ok = [b for b in blocks if b.get("jobLocation") or (b.get("jobLocationType") == "TELECOMMUTE" and b.get("applicantLocationRequirements"))]
                item[variant] = {"cache": cache, "blocks": blocks, "location_ok": bool(blocks) and len(ok) == len(blocks)}
            except Exception as e:  # report, don't fail
                item[variant] = {"error": str(e)[:160]}
        out["pages"].append(item)
        log(f"{j['id']}: served ok={item.get('as_served', {}).get('location_ok')} uncached ok={item.get('uncached', {}).get('location_ok')}")
    out["location_ok"] = sum(1 for p in out["pages"] if p.get("as_served", {}).get("location_ok"))
    # The live code that writes these fields (snippets are edited on the site, so the repo copy can be stale).
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    # Names only: the repo is public, so snippet code is never saved here.
    out["snippets"] = [{"id": x.get("id"), "name": x.get("name"), "active": x.get("active"), "modified": x.get("modified")}
                       for x in snippets or []
                       if any(k in (x.get("code") or "") for k in ("applicantLocationRequirements", "TELECOMMUTE"))]
    with open(os.path.join(os.path.dirname(STATS_PATH), "schema_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"{out['location_ok']} of {len(out['pages'])} newest job pages carry a valid location in JobPosting")


JP_SNIPPET_ID = 340
JP_ANCHOR = "        if ( ! $where ) { $where = tj360_jp_countries( wp_strip_all_tags( substr( $raw, 0, 1500 ) ) ); }"
JP_INSERT = r"""        // "Remote (Romania)", "Remote (Algeria, Anguilla)": countries the map above lacks are named in brackets (7 Dec 2026).
        if ( ! $where && preg_match( '~\bremote\s*\(([^)]+)\)~i', $loc, $tj_rm ) ) {
            foreach ( array_filter( array_map( 'trim', explode( ',', $tj_rm[1] ) ) ) as $tj_cn ) {
                if ( preg_match( '~^[\p{L} .&\'-]{3,60}$~u', $tj_cn ) && ! preg_match( '~^(worldwide|anywhere|global|emea|apac|latam|europe|americas|asia|africa)$~i', $tj_cn ) ) { $where[] = array( '', $tj_cn ); }
            }
        }
"""


def remote_location_fix(args):
    """Google for Jobs: a remote job (jobLocationType TELECOMMUTE) must name the countries applicants may live in
    (applicantLocationRequirements). Live snippet #340 only knows ~20 countries, so remote jobs in Romania, Peru,
    Colombia... carried no location at all (4 of the 10 newest on 7 Dec). This adds one fallback to the LIVE code:
    the countries named in "Remote (...)". Old code saved to backups/snippets/ first. Undo: paste it back."""
    snip, _ = _req("GET", f"/code-snippets/v1/snippets/{JP_SNIPPET_ID}")
    code = snip.get("code") or ""

    def save(c):
        # Code Snippets can save new code as inactive; activate it in a second call (same as single-jobposting).
        _req("POST", f"/code-snippets/v1/snippets/{JP_SNIPPET_ID}", {"code": c, "active": True})
        b, _ = _req("GET", f"/code-snippets/v1/snippets/{JP_SNIPPET_ID}")
        if not b.get("active"):
            _req("POST", f"/code-snippets/v1/snippets/{JP_SNIPPET_ID}", {"active": True})
            b, _ = _req("GET", f"/code-snippets/v1/snippets/{JP_SNIPPET_ID}")
        return b

    if "Remote (Romania)" in code:
        if not snip.get("active"):
            back = save(code)
            log(f"Already applied; snippet re-activated: active={back.get('active')}.")
        else:
            log("Already applied and active.")
        schema_check(args)
        return
    if code.count(JP_ANCHOR) != 1:
        if not snip.get("active"):
            back = save(code)
            log(f"Snippet was inactive; re-activated as is: active={back.get('active')}.")
        raise SystemExit(f"Anchor found {code.count(JP_ANCHOR)} times in live snippet {JP_SNIPPET_ID}; not changing it.")
    os.makedirs("backups/snippets", exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with open(f"backups/snippets/{JP_SNIPPET_ID}-{day}.php", "w", encoding="utf-8") as f:
        f.write(code)
    new = code.replace(JP_ANCHOR, JP_INSERT + JP_ANCHOR, 1)
    if args.dry_run:
        log("Dry run: change prepared, not saved."); return
    back = save(new)
    log(f"Saved: active={back.get('active')}, changed={'Remote (Romania)' in (back.get('code') or '')}, error={back.get('code_error')}")
    if not back.get("active") or "Remote (Romania)" not in (back.get("code") or ""):
        again = save(code)
        log(f"Restored old code: active={again.get('active')}")
        raise SystemExit("Snippet came back inactive or unchanged; old code restored.")
    log(f"Snippet {JP_SNIPPET_ID} updated and active.")
    purge_cache(args)
    schema_check(args)


def sitemap_check(_args):
    """Read-only: can Google find the job pages? robots.txt, every sitemap in the Rank Math index (URL count,
    job URLs), whether the newest job pages are listed, and each one's robots meta / X-Robots-Tag. -> stats/sitemap_check.json"""
    base = WP_URL.rstrip("/")
    ua = {"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"}

    def get(url):
        req = urllib.request.Request(url, headers=ua)
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.geturl(), dict(r.headers), r.read().decode("utf-8", "replace")

    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        st, final, hd, body = get(base + "/robots.txt")
        out["robots_txt"] = {"status": st, "text": body[:3000]}
    except Exception as e:
        out["robots_txt"] = {"error": str(e)[:160]}
    maps, all_urls = [], set()
    try:
        st, final, hd, idx = get(base + "/sitemap_index.xml")
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", idx):
            try:
                s2, f2, h2, b2 = get(html.unescape(loc))
                urls = [html.unescape(u) for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", b2)]
                all_urls.update(urls)
                maps.append({"sitemap": loc, "status": s2, "urls": len(urls), "job_urls": sum("/job/" in u for u in urls),
                             "sample": urls[:2]})
            except Exception as e:
                maps.append({"sitemap": loc, "error": str(e)[:160]})
    except Exception as e:
        out["index_error"] = str(e)[:160]
    out["sitemaps"] = maps
    out["total_urls"] = len(all_urls)
    out["job_urls"] = sum("/job/" in u for u in all_urls)
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=10&_fields=id,link")
    pages = []
    for j in newest or []:
        item = {"link": j["link"], "in_sitemap": j["link"] in all_urls}
        try:
            st, final, hd, body = get(j["link"])
            m = re.search(r"<meta[^>]+name=[\"']robots[\"'][^>]*>", body, re.I)
            c = re.search(r"<link[^>]+rel=[\"']canonical[\"'][^>]*>", body, re.I)
            item.update({"status": st, "final_url": final, "x_robots": hd.get("X-Robots-Tag") or hd.get("x-robots-tag"),
                         "robots_meta": m.group(0) if m else None, "canonical": c.group(0) if c else None})
        except Exception as e:
            item["error"] = str(e)[:160]
        pages.append(item)
    out["newest"] = pages
    with open(os.path.join(os.path.dirname(STATS_PATH), "sitemap_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"Sitemaps: {len(maps)}, {out['total_urls']} URLs, {out['job_urls']} job URLs; newest in sitemap: "
        f"{sum(p.get('in_sitemap', False) for p in pages)}/{len(pages)}")


IDX_FACTS_NAME = "TJ360 - temporary indexing settings check"
IDX_FACTS_CODE = r"""/**
 * TEMPORARY (site_ops.py indexing-check). Admins only, read-only. Reports FACTS about the
 * Instant Indexing settings (is a Google key set, which robot, which post types), never the key.
 * The same run deactivates this snippet.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/indexing-facts', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            global $wpdb;
            $o   = get_option( 'rank-math-options-instant-indexing', array() );
            $o   = is_array( $o ) ? $o : array();
            $raw = isset( $o['json_key'] ) ? (string) $o['json_key'] : '';
            $j   = $raw ? json_decode( $raw, true ) : null;
            $facts = array(
                'settings_keys'      => array_keys( $o ),
                'json_key_set'       => '' !== trim( $raw ),
                'json_key_valid'     => is_array( $j ),
                'json_key_type'      => is_array( $j ) && isset( $j['type'] ) ? $j['type'] : null,
                'json_key_robot'     => is_array( $j ) && isset( $j['client_email'] ) ? $j['client_email'] : null,
                'json_key_project'   => is_array( $j ) && isset( $j['project_id'] ) ? $j['project_id'] : null,
                'post_types'         => isset( $o['post_types'] ) ? $o['post_types'] : null,
                'bing_post_types'    => isset( $o['bing_post_types'] ) ? $o['bing_post_types'] : null,
                'indexnow_key_set'   => ! empty( $o['indexnow_api_key'] ) || (bool) get_option( 'rank_math_indexnow_api_key' ),
                'tj360_giapi_count'  => get_option( 'tj360_giapi_count' ),
                'tj360_giapi_since'  => get_option( 'tj360_giapi_since' ),
            );
            // Other indexing options: name and size only, plus entry counts for list-like logs.
            $rows = $wpdb->get_results( "SELECT option_name, LENGTH(option_value) AS len FROM {$wpdb->options} WHERE option_name LIKE '%giapi%' OR option_name LIKE '%instant%index%' OR option_name LIKE '%indexnow%' OR option_name LIKE '%indexing%'", ARRAY_A );
            $facts['options'] = array();
            foreach ( (array) $rows as $r ) {
                if ( false !== strpos( $r['option_name'], 'rank-math-options-instant-indexing' ) ) { continue; }
                $v = get_option( $r['option_name'] );
                $facts['options'][] = array( 'name' => $r['option_name'], 'bytes' => (int) $r['len'],
                    'entries' => is_array( $v ) ? count( $v ) : null );
            }
            // Last results Google gave (URL, time, status, message) from the plugins' own logs; keys never appear in these.
            $facts['recent'] = array();
            foreach ( array( 'giapi_auto_submissions', 'giapi_requests', 'google_indexing_api_log' ) as $name ) {
                $v = get_option( $name );
                if ( ! is_array( $v ) ) { continue; }
                $tail = array_slice( $v, -6, 6, true );
                $txt  = wp_json_encode( $tail );
                $txt  = preg_replace( '~-----BEGIN[^"]*~', '[removed]', (string) $txt );
                $facts['recent'][ $name ] = substr( $txt, 0, 2500 );
            }
            return $facts;
        },
    ) );
} );
"""


def indexing_check(_args):
    """Read-only: the live code of every snippet that talks to Google's Indexing API or IndexNow, and the
    indexing plugins' state. -> stats/indexing_check.json"""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    keys = ("indexing.googleapis", "urlNotifications", "indexnow", "Indexing API", "instant-indexing", "instant_indexing")
    # The repo is public: never save snippet code here (an indexing snippet may hold a key). Facts only.
    out["snippets"] = []
    for x in snippets or []:
        code = x.get("code") or ""
        if not any(k.lower() in code.lower() for k in keys):
            continue
        out["snippets"].append({
            "id": x.get("id"), "name": x.get("name"), "active": x.get("active"), "modified": x.get("modified"),
            "matches": [k for k in keys if k.lower() in code.lower()],
            "endpoints": sorted(set(re.findall(r"https://[a-z0-9.-]*(?:googleapis\.com|indexnow\.org|bing\.com)/[A-Za-z0-9/._:-]*", code))),
            "hooks": sorted(set(re.findall(r"add_action\(\s*'([a-z_]+)'", code)))[:15],
            "option_names": sorted(set(re.findall(r"get_option\(\s*'([A-Za-z0-9_.-]+)'", code)))[:15],
            "holds_key_material": bool(re.search(r"private_key|BEGIN PRIVATE KEY", code)),
            "lines": code.count("\n") + 1,
        })
    try:
        plugins, _ = _req("GET", "/wp/v2/plugins?_fields=plugin,name,status,version")
        out["plugins"] = [p for p in plugins if "index" in (p.get("name") or "").lower()]
    except urllib.error.HTTPError as e:
        out["plugins"] = f"unavailable (HTTP {e.code})"
    try:
        out["instant_indexing"], out["temp_snippet"] = _with_temp_snippet(
            IDX_FACTS_NAME, IDX_FACTS_CODE, "Temporary read-only indexing settings check. Safe to delete.",
            lambda: _req("GET", "/tj360/v1/indexing-facts")[0])
    except Exception as e:
        out["instant_indexing"] = f"unavailable ({str(e)[:160]})"
    with open(os.path.join(os.path.dirname(STATS_PATH), "indexing_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"{len(out['snippets'])} indexing snippets; plugins: {out['plugins']}")


SC_PROBE_NAME = "TJ360 - temporary share card probe"
SC_PROBE_CODE = r"""/**
 * TEMPORARY (site_ops.py share-card-probe). Admins only, read-only. Facts for building job share
 * pictures: image library support, fonts on the server, and how FS Poster picks a post's picture
 * (hook NAMES and media-related channel setting values only; no tokens). Deactivated by the same run.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/share-card-probe', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            global $wpdb;
            $o = array();
            $o['gd'] = function_exists( 'gd_info' ) ? gd_info() : null;
            $o['imagick'] = class_exists( 'Imagick' );
            $o['fonts'] = array();
            foreach ( array( '/usr/share/fonts', '/usr/local/share/fonts' ) as $dir ) {
                if ( ! is_dir( $dir ) ) { continue; }
                $it = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $dir, FilesystemIterator::SKIP_DOTS ) );
                foreach ( $it as $f ) { if ( preg_match( '~\.(ttf|otf)$~i', $f ) && count( $o['fonts'] ) < 40 ) { $o['fonts'][] = (string) $f; } }
            }
            $up = wp_upload_dir();
            $o['upload_dir_writable'] = wp_is_writable( $up['basedir'] );
            // FS Poster: filter/action names that mention image, media, thumb or attachment.
            $root = WP_PLUGIN_DIR . '/fs-poster';
            $hooks = array(); $calls = array();
            if ( is_dir( $root ) ) {
                $it = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $root, FilesystemIterator::SKIP_DOTS ) );
                foreach ( $it as $f ) {
                    if ( substr( $f, -4 ) !== '.php' ) { continue; }
                    $t = file_get_contents( $f );
                    if ( preg_match_all( "~(apply_filters|do_action)\\(\\s*['\"]([A-Za-z0-9_\\-/]+)['\"]~", $t, $m ) ) {
                        foreach ( $m[2] as $h ) { if ( preg_match( '~image|media|thumb|attach|share|schedul|post_data~i', $h ) ) { $hooks[ $h ] = true; } }
                    }
                    if ( preg_match_all( '~(get_post_thumbnail_id|wp_get_attachment_url|get_the_post_thumbnail_url|_thumbnail_id)~', $t, $m2 ) ) {
                        $calls[ str_replace( $root, '', (string) $f ) ] = array_values( array_unique( $m2[1] ) );
                    }
                }
            }
            $o['fsp_hooks'] = array_keys( $hooks );
            // Call sites (3 lines each) of the hooks a share picture would use.
            $o['call_sites'] = array();
            if ( is_dir( $root ) ) {
                $it = new RecursiveIteratorIterator( new RecursiveDirectoryIterator( $root, FilesystemIterator::SKIP_DOTS ) );
                foreach ( $it as $f ) {
                    if ( substr( $f, -4 ) !== '.php' ) { continue; }
                    $lines = file( $f );
                    foreach ( (array) $lines as $i => $ln ) {
                        if ( preg_match( '~fsp_schedule_media_list_to_upload|fsp_schedule_posting_data~', $ln ) ) {
                            $o['call_sites'][] = array( 'file' => str_replace( $root, '', (string) $f ), 'line' => $i + 1,
                                'code' => trim( implode( '', array_slice( $lines, max( 0, $i - 6 ), 10 ) ) ) );
                        }
                    }
                }
            }
            $o['fsp_thumbnail_calls'] = array_slice( $calls, 0, 25, true );
            // LinkedIn channel media settings (keys/values about media only).
            $P = $wpdb->prefix;
            $rows = $wpdb->get_results( "SELECT id, custom_settings FROM {$P}fsp_channels WHERE is_deleted=0", ARRAY_A );
            $o['channels'] = array();
            foreach ( (array) $rows as $r ) {
                $cs = json_decode( $r['custom_settings'], true );
                $keep = array();
                $walk = function ( $a, $pre ) use ( &$walk, &$keep ) {
                    foreach ( (array) $a as $k => $v ) {
                        $key = $pre . $k;
                        if ( is_array( $v ) ) { $walk( $v, $key . '.' ); }
                        elseif ( preg_match( '~media|image|thumb|attach|link_card|upload~i', $key ) ) { $keep[ $key ] = $v; }
                    }
                };
                $walk( $cs, '' );
                $o['channels'][ $r['id'] ] = $keep;
            }
            $o['fsp_settings'] = array();
            foreach ( $wpdb->get_results( "SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'fsp%' AND (option_name LIKE '%media%' OR option_name LIKE '%image%' OR option_name LIKE '%thumb%' OR option_name LIKE '%interval%' OR option_name LIKE '%delay%' OR option_name LIKE '%schedule%')", ARRAY_A ) as $r ) {
                $o['fsp_settings'][ $r['option_name'] ] = substr( $r['option_value'], 0, 300 );
            }
            return $o;
        },
    ) );
} );
"""


def share_card_probe(_args):
    """Read-only facts for building job share pictures (image library, fonts, how FS Poster picks a
    picture). Writes stats/share_card_probe.json. Hook names and media settings only, never tokens."""
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        out["site"], out["temp_snippet"] = _with_temp_snippet(
            SC_PROBE_NAME, SC_PROBE_CODE, "Temporary read-only share card probe. Safe to delete.",
            lambda: _req("GET", "/tj360/v1/share-card-probe")[0])
    except Exception as e:
        out["error"] = str(e)[:300]
    with open(os.path.join(os.path.dirname(STATS_PATH), "share_card_probe.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"share card probe: {str(out)[:400]}")


SHARE_CARDS_NAME = "TJ360 - job share cards"


def _share_cards_snippet(live=None, ids=""):
    """Upsert the share-card snippet (code from snippets/job_share_cards.php), keep it active, then call its route."""
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "job_share_cards.php"), encoding="utf-8").read()
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == SHARE_CARDS_NAME), None)
    if not existing or (existing.get("code") or "").strip() != code.strip() or not existing.get("active"):
        body = {"name": SHARE_CARDS_NAME, "code": code, "scope": "global", "active": True,
                "desc": "Sharp 1200x627 LinkedIn/Telegram pictures for job shares (FS Poster). Switch: tj360_share_cards_live."}
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
        if not saved.get("active"):
            saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
        log(f"Snippet #{saved.get('id')} saved, active={saved.get('active')}, error={saved.get('code_error')}")
        if not saved.get("active"):
            raise SystemExit("Share-card snippet did not activate; site unchanged otherwise.")
    q = []
    if live is not None:
        q.append(f"live={1 if live else 0}")
    if ids:
        q.append(f"id={ids}&force=1")
    res, _ = _req("POST", "/tj360/v1/share-card?" + "&".join(q), {})
    return res


def share_cards_preview(_args):
    """Deploy the share-card snippet switched OFF for FS Poster, draw cards for the newest jobs
    (plus TJ360_SC_IDS if set) and save them to stats/share_cards/ for review."""
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=6&_fields=id")
    ids = [str(j["id"]) for j in newest or []] + [x for x in (os.getenv("TJ360_SC_IDS") or "").split(",") if x.strip()]
    res = _share_cards_snippet(live=False, ids=",".join(ids))
    outdir = os.path.join(os.path.dirname(STATS_PATH), "share_cards")
    os.makedirs(outdir, exist_ok=True)
    for pid, c in (res.get("cards") or {}).items():
        if not c:
            log(f"{pid}: no card"); continue
        req = urllib.request.Request(c["url"] + f"?v={int(time.time())}", headers={"User-Agent": wp_headers()["User-Agent"]})
        with urllib.request.urlopen(req, timeout=60) as r:
            open(os.path.join(outdir, f"{pid}.png"), "wb").write(r.read())
        log(f"{pid}: {c['url']} ({c['ms']} ms)")
    json.dump(res, open(os.path.join(outdir, "result.json"), "w"), indent=1)


def share_cards_live(_args):
    """Switch FS Poster to the share cards for job listings (undo: share-cards-off)."""
    log(f"live: {_share_cards_snippet(live=True)}")


def share_cards_off(_args):
    log(f"off: {_share_cards_snippet(live=False)}")


def noindex_check(_args):
    """Read-only: are posts that the site tells Google not to index still listed in the sitemap?
    Samples 40 URLs from the Rank Math post sitemaps and records each page's robots meta, and records
    FACTS about the noindex snippet (hooks and function names, never code). -> stats/noindex_check.json"""
    base = WP_URL.rstrip("/")
    ua = {"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"}

    def get(url):
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=40) as r:
                    return r.read().decode("utf-8", "replace")
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(5)

    idx = get(base + "/sitemap_index.xml")
    post_maps = [html.unescape(x) for x in re.findall(r"<loc>\s*(.*?)\s*</loc>", idx) if "/post-sitemap" in x]
    urls = []
    missing = []
    for m in post_maps:
        try:
            urls += [html.unescape(u) for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", get(m))]
        except urllib.error.HTTPError as e:
            missing.append({"sitemap": m, "status": e.code})
    step = max(1, len(urls) // 40)
    rows = []
    for u in urls[::step][:40]:
        try:
            page = get(u)
            m = re.search(r"<meta[^>]+name=[\"']robots[\"'][^>]*content=[\"']([^\"']*)", page, re.I)
            rows.append({"url": u, "robots": m.group(1) if m else None})
        except Exception as e:
            rows.append({"url": u, "error": str(e)[:100]})
    # Which cache answered? Headers of the first post sitemap, plain and cache-busted.
    heads = {}
    if post_maps:
        for label, u in (("plain", post_maps[0]), ("busted", post_maps[0] + "?tj=" + str(int(time.time())))):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=ua), timeout=40) as r:
                    body = r.read().decode("utf-8", "replace")
                    heads[label] = {k: r.headers.get(k) for k in ("cf-cache-status", "x-litespeed-cache", "age", "last-modified", "cache-control", "x-robots-tag")}
                    heads[label]["urls"] = len(re.findall(r"<loc>", body))
                    heads[label]["generated_comment"] = (re.findall(r"<!--(.{0,120}?)-->", body) or [None])[-1]
            except Exception as e:
                heads[label] = {"error": str(e)[:120]}
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "headers": heads,
           "post_sitemaps": len(post_maps), "post_sitemaps_missing": missing,
           "post_sitemap_urls": len(urls), "sampled": len(rows),
           "noindex_in_sample": sum(1 for r in rows if "noindex" in (r.get("robots") or "")), "pages": rows}
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    out["snippets"] = []
    for x in snippets or []:
        code = x.get("code") or ""
        if "noindex" not in code.lower() or not x.get("active"):
            continue
        out["snippets"].append({"id": x.get("id"), "name": x.get("name"),
                                "filters": sorted(set(re.findall(r"add_(?:filter|action)\(\s*'([^']+)'", code))),
                                "functions": sorted(set(re.findall(r"function\s+([a-z0-9_]+)\s*\(", code))),
                                "option_names": sorted(set(re.findall(r"get_option\(\s*'([A-Za-z0-9_.-]+)'", code))),
                                "meta_keys": sorted(set(re.findall(r"_post_meta\([^,]+,\s*'([^']+)'", code)))})
    with open(os.path.join(os.path.dirname(STATS_PATH), "noindex_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log(f"post sitemap URLs {len(urls)}; noindex in sample {out['noindex_in_sample']}/{len(rows)}")


SMAP_FIX_NAME = "TJ360 - temporary sitemap cache check"
SMAP_FIX_CODE = r"""/**
 * TEMPORARY (site_ops.py sitemap-noindex-fix). Admins only. Tests whether the sitemap entry filter
 * already drops noindexed old job-copy posts, and only then empties Rank Math's sitemap cache so
 * the sitemap is rebuilt without them. Deactivated by the same run.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/sitemap-noindex', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $req ) {
            global $wpdb;
            $out = array( 'tests' => array() );
            $all_dropped = true; $n = 0;
            foreach ( (array) $req->get_param( 'urls' ) as $u ) {
                $id = url_to_postid( $u );
                if ( ! $id ) { $out['tests'][] = array( 'url' => $u, 'id' => 0 ); continue; }
                $p = get_post( $id );
                $is_copy = function_exists( 'tj360_is_old_job_copy' ) ? (bool) tj360_is_old_job_copy( $p ) : null;
                $entry = apply_filters( 'rank_math/sitemap/entry', array( 'loc' => get_permalink( $id ), 'mod' => $p->post_modified_gmt ), 'post', $p );
                $dropped = ( false === $entry || empty( $entry ) );
                $out['tests'][] = array( 'url' => $u, 'id' => $id, 'old_job_copy' => $is_copy, 'dropped_by_filter' => $dropped );
                $n++;
                if ( ! $dropped ) { $all_dropped = false; }
            }
            $out['filter_drops_all'] = $n > 0 && $all_dropped;
            if ( $out['filter_drops_all'] && $req->get_param( 'apply' ) ) {
                if ( class_exists( '\\RankMath\\Sitemap\\Cache' ) ) { \RankMath\Sitemap\Cache::invalidate_storage(); $out['rank_math_cache'] = 'invalidated'; }
                $out['transients_deleted'] = (int) $wpdb->query( "DELETE FROM {$wpdb->options} WHERE option_name LIKE '\\_transient\\_rank\\_math\\_sitemap\\_%' OR option_name LIKE '\\_transient\\_timeout\\_rank\\_math\\_sitemap\\_%' OR option_name LIKE 'rank_math_sitemap_cache%'" );
                do_action( 'litespeed_purge_all' );
                $out['litespeed'] = 'purged';
            }
            return $out;
        },
    ) );
} );
"""


def sitemap_noindex_fix(args):
    """Search Console 'Submitted URL marked noindex': ~1,120 old job-copy posts are noindexed (snippet #376)
    but still listed in the Rank Math post sitemaps. If #376's sitemap filter already drops them, the
    sitemap is stale: empty Rank Math's sitemap cache (and LiteSpeed) so it is rebuilt, then re-check."""
    sample = []
    try:
        d = json.load(open(os.path.join(os.path.dirname(STATS_PATH), "noindex_check.json"), encoding="utf-8"))
        sample = [p["url"] for p in d.get("pages", []) if "noindex" in (p.get("robots") or "")][:5]
    except Exception:
        pass
    res, note = _with_temp_snippet(SMAP_FIX_NAME, SMAP_FIX_CODE, "Temporary sitemap cache check. Safe to delete.",
                                   lambda: _req("POST", "/tj360/v1/sitemap-noindex", {"urls": sample, "apply": not args.dry_run})[0])
    log(f"sitemap-noindex: {json.dumps(res)[:1500]} ({note})")
    with open(os.path.join(os.path.dirname(STATS_PATH), "sitemap_noindex_fix.json"), "w", encoding="utf-8") as f:
        json.dump({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "result": res}, f, indent=1)
    if res.get("filter_drops_all") and not args.dry_run:
        time.sleep(20)
        noindex_check(args)


SMAP_SKIP_NAME = "TJ360 - sitemap skips noindexed job copies"
SMAP_SKIP_CODE = r"""/**
 * Search Console 'Submitted URL marked noindex' (7 Dec 2026). Snippet #376 hides the old job-copy
 * posts (noindex) and also filters rank_math/sitemap/entry, but Rank Math passes a slim post row
 * without the content #376 needs, so the posts stayed in the sitemap. This loads the full post
 * and applies the same rule. Undo: deactivate.
 */
add_filter( 'rank_math/sitemap/entry', function ( $url, $type, $object ) {
    if ( false === $url || 'post' !== $type || ! function_exists( 'tj360_is_old_job_copy' ) ) { return $url; }
    $id = ( is_object( $object ) && isset( $object->ID ) ) ? (int) $object->ID : 0;
    if ( ! $id ) { return $url; }
    $p = get_post( $id );
    return ( $p && tj360_is_old_job_copy( $p ) ) ? false : $url;
}, 20, 3 );
"""


def sitemap_noindex_live(args):
    """Install the sitemap rule (full post for #376's test), empty Rank Math's sitemap cache, re-check."""
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    existing = next((x for x in snippets if (x.get("name") or "") == SMAP_SKIP_NAME), None)
    body = {"name": SMAP_SKIP_NAME, "code": SMAP_SKIP_CODE, "scope": "global", "active": True,
            "desc": "Keeps noindexed old job-copy posts out of the Rank Math sitemap."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} active={saved.get('active')} error={saved.get('code_error')}")
    if not saved.get("active"):
        raise SystemExit("Sitemap snippet did not activate.")
    sitemap_noindex_fix(args)


RM_META_NAME = "TJ360 - temporary noindex meta sync"
RM_META_CODE = r"""/**
 * TEMPORARY (site_ops.py noindex-meta). Admins only. Arun approved 7 Dec 2026: record the noindex of the
 * old job-copy posts (snippet #376) in Rank Math's own per-post robots setting, so Rank Math builds the
 * sitemap index without empty pages. Old values are backed up in option tj360_noindex_meta_backup;
 * undo=1 restores them. Works in batches (offset, limit). Deactivated by the same run.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/noindex-meta', array(
        'methods'             => 'POST',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function ( $req ) {
            $backup = get_option( 'tj360_noindex_meta_backup', array() );
            $backup = is_array( $backup ) ? $backup : array();
            if ( $req->get_param( 'undo' ) ) {
                $n = 0;
                foreach ( $backup as $id => $old ) {
                    if ( '' === $old || null === $old ) { delete_post_meta( (int) $id, 'rank_math_robots' ); }
                    else { update_post_meta( (int) $id, 'rank_math_robots', $old ); }
                    $n++;
                }
                delete_option( 'tj360_noindex_meta_backup' );
                return array( 'restored' => $n );
            }
            if ( ! function_exists( 'tj360_is_old_job_copy' ) ) { return array( 'error' => 'tj360_is_old_job_copy missing' ); }
            $offset = (int) $req->get_param( 'offset' ); $limit = max( 1, min( 400, (int) $req->get_param( 'limit' ) ) );
            $ids = get_posts( array( 'post_type' => 'post', 'post_status' => 'publish', 'fields' => 'ids', 'orderby' => 'ID', 'order' => 'ASC',
                                     'posts_per_page' => $limit, 'offset' => $offset, 'no_found_rows' => true ) );
            $changed = 0; $copies = 0; $kept = 0;
            foreach ( $ids as $id ) {
                $p = get_post( $id );
                if ( ! $p || ! tj360_is_old_job_copy( $p ) ) { $kept++; continue; }
                $copies++;
                $cur = get_post_meta( $id, 'rank_math_robots', true );
                $arr = is_array( $cur ) ? $cur : array();
                if ( in_array( 'noindex', $arr, true ) ) { continue; }
                if ( ! array_key_exists( $id, $backup ) ) { $backup[ $id ] = $cur; }
                $arr = array_values( array_diff( $arr, array( 'index' ) ) );
                $arr[] = 'noindex';
                if ( ! in_array( 'follow', $arr, true ) && ! in_array( 'nofollow', $arr, true ) ) { $arr[] = 'follow'; }
                update_post_meta( $id, 'rank_math_robots', $arr );
                $changed++;
            }
            update_option( 'tj360_noindex_meta_backup', $backup, false );
            return array( 'batch' => count( $ids ), 'copies' => $copies, 'changed' => $changed, 'kept_indexable' => $kept, 'backup_size' => count( $backup ) );
        },
    ) );
} );
"""


def noindex_meta(args):
    """Arun approved 7 Dec: set Rank Math's per-post robots to noindex on the old job-copy posts (already noindexed
    by #376), so the sitemap index is built without empty pages. Backup kept on the site; TJ360_UNDO=1 restores."""
    def run():
        if os.getenv("TJ360_UNDO") or getattr(args, "task", "") == "noindex-meta-undo":
            return [_req("POST", "/tj360/v1/noindex-meta", {"undo": 1})[0]]
        out, offset = [], 0
        while True:
            r, _ = _req("POST", "/tj360/v1/noindex-meta", {"offset": offset, "limit": 300}, timeout=180)
            out.append(r)
            log(f"offset {offset}: {r}")
            if not r.get("batch") or r.get("error"):
                break
            offset += r["batch"]
        return out
    res, note = _with_temp_snippet(RM_META_NAME, RM_META_CODE, "Temporary noindex meta sync. Safe to delete.", run)
    tot = {k: sum(int(x.get(k) or 0) for x in res) for k in ("copies", "changed", "kept_indexable")}
    log(f"noindex-meta: {tot} ({note})")
    with open(os.path.join(os.path.dirname(STATS_PATH), "noindex_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "totals": tot, "batches": res}, f, indent=1)
    if not args.dry_run and not os.getenv("TJ360_UNDO") and getattr(args, "task", "") != "noindex-meta-undo":
        sitemap_noindex_fix(args)


def tidy_locations(args):
    """Job locations as employers' systems sent them ("IN-HARYANA-GURUGRAM-10th Floor, Tower 10B...", "bengaluru, in")
    -> "Gurugram, Haryana, India", "Bengaluru, India", using ats_scraper.tidy_location (the same rule new jobs get).
    Shown on the page and in Google's jobLocation. At most 500 listings a run. Old values saved to
    stats/tidy_locations.json (public place names only); undo by writing them back."""
    from ats_scraper import tidy_location
    listings = _get_all("/wp/v2/job-listings?status=publish&_fields=id,meta", max_pages=60)
    todo = []
    for j in listings:
        old = str((j.get("meta") or {}).get("_job_location") or "")
        new = tidy_location(old)
        if new and new != old.strip():
            todo.append({"id": j["id"], "old": old, "new": new})
    log(f"{len(listings)} live listings; {len(todo)} locations to tidy.")
    for t in todo[:15]:
        log(f"  #{t['id']}: {t['old'][:70]!r} -> {t['new']!r}")
    done = []
    if not args.dry_run:
        for t in todo[:500]:
            try:
                _req("POST", f"/wp/v2/job-listings/{t['id']}", {"meta": {"_job_location": t["new"]}})
                done.append(t)
            except Exception as e:
                log(f"  #{t['id']} failed: {str(e)[:120]}")
        log(f"Tidied {len(done)} of {len(todo)}.")
        if done:
            purge_cache(args)
    with open(os.path.join(os.path.dirname(STATS_PATH), "tidy_locations.json"), "w", encoding="utf-8") as f:
        json.dump({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "live": len(listings),
                   "to_tidy": len(todo), "changed": done, "dry_run": bool(args.dry_run),
                   "sample": todo[:40] if args.dry_run else [],
                   "distinct": sorted({(t["old"][:80], t["new"]) for t in todo})[:300] if args.dry_run else []},
                  f, ensure_ascii=False, indent=1)
    if done:
        schema_check(args)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task", choices=["report", "fix-locations", "parent-core", "single-jobposting", "fix-salary-claims",
                                     "check-secrets", "find-tag", "draft-off-topic", "diagnose", "employer-fixes",
                                     "push-check", "push-fix", "stale-imports", "site-fixes", "ads-check", "new-jobs", "cat-check", "apify-status", "apify-sync", "ad-slot", "purge-cache", "guest-mode", "guest-mode-on", "sr-backfill", "draft-no-apply", "category-cards-preview", "category-cards-live", "category-cards-off",
                                     "ad-css-fix", "ad-css-undo", "speed-fixes", "speed-fixes-off", "draft-remote-dupes", "apify-days", "ls-conf", "delay-3p", "delay-3p-off", "page-dump", "tools-publish", "tool-page-fix", "hike-fix", "schema-check", "remote-location-fix", "sitemap-check", "indexing-check", "share-card-probe", "share-cards-preview", "share-cards-live", "share-cards-off", "noindex-check", "sitemap-noindex-fix", "sitemap-noindex-live", "noindex-meta", "noindex-meta-undo", "tidy-locations", "heading-font", "heading-font-off", "post-a-job"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    {"report": report, "fix-locations": fix_locations, "parent-core": parent_core,
     "single-jobposting": single_jobposting, "fix-salary-claims": fix_salary_claims,
     "check-secrets": check_secrets, "find-tag": find_tag, "draft-off-topic": draft_off_topic, "diagnose": diagnose,
     "employer-fixes": employer_fixes, "push-check": push_check, "push-fix": push_fix, "stale-imports": stale_imports, "site-fixes": site_fixes,
     "ads-check": ads_check, "new-jobs": new_jobs, "cat-check": cat_check, "apify-status": apify_status, "apify-sync": apify_sync, "ad-slot": ad_slot, "purge-cache": purge_cache, "guest-mode": guest_mode, "guest-mode-on": guest_mode_on, "sr-backfill": sr_backfill, "draft-no-apply": draft_no_apply, "category-cards-preview": category_cards_preview,
     "category-cards-live": category_cards_live, "category-cards-off": category_cards_off,
     "ad-css-fix": ad_css_fix, "ad-css-undo": ad_css_undo, "speed-fixes": speed_fixes, "speed-fixes-off": speed_fixes_off,
     "draft-remote-dupes": draft_remote_dupes, "apify-days": apify_days, "ls-conf": ls_conf, "delay-3p": delay_3p, "delay-3p-off": delay_3p_off, "page-dump": page_dump, "tools-publish": tools_publish, "tool-page-fix": tool_page_fix, "hike-fix": hike_fix, "schema-check": schema_check, "remote-location-fix": remote_location_fix, "sitemap-check": sitemap_check, "indexing-check": indexing_check, "share-card-probe": share_card_probe, "share-cards-preview": share_cards_preview, "share-cards-live": share_cards_live, "share-cards-off": share_cards_off, "noindex-check": noindex_check, "sitemap-noindex-fix": sitemap_noindex_fix, "sitemap-noindex-live": sitemap_noindex_live, "noindex-meta": noindex_meta, "noindex-meta-undo": noindex_meta, "tidy-locations": tidy_locations, "heading-font": heading_font, "heading-font-off": heading_font_off, "post-a-job": post_a_job}[args.task](args)


if __name__ == "__main__":
    sys.exit(main())
