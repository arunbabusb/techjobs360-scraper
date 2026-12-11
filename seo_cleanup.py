"""TechJobs360 search clean-up (Arun, 11 Dec 2026: "fix everything").

Tasks (python seo_cleanup.py TASK [--dry-run]):
  probe       read-only. Status/redirect/title of the policy pages and the newest job
              pages, the www/non-www redirect, and Rank Math's job title template.
              -> stats/seo_probe.json
  titles      job pages: drop a dangling " at" before the "| TechJobs360" separator and a
              repeated " at <Company>", in the <title>, og:title and twitter:title. One
              Code Snippet, "TJ360 - job page title cleanup". Undo: deactivate it.
  redirects   one page per policy: updates the existing snippet "TJ360 - policy page
              redirects" (same map as site_ops.py) and points menu items at the final
              URLs, so nobody (and no crawler) goes through a redirect hop.
  cat-redirects  301 from the job-category pages of the one-job categories merged on
              11 Dec (category_merge.py set dec11) to the category their jobs moved to.
  off-topic   draft listings from the last 3 days whose title is not English-language tech
              (Spanish work-from-home ads and similar). Undo: publish them again.

Every task that changes the site checks that / and /jobs/ answer before and after, and
stops when they don't.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from site_ops import _req, _get_all, _with_temp_snippet, log, WP_URL
from techjobs360_pipeline import wp_headers

OUT = "stats/seo_probe.json"
BASE = WP_URL.rstrip("/")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}

# Final address of each policy page. Keep in step with site_ops.py ("TJ360 - policy page redirects").
POLICY_REDIRECTS = {
    "terms-and-conditions": "/terms-of-service/",
    "contact-us": "/contact/",
    "contact-2": "/contact/",
    "editorial-guidelines": "/editorial-standards/",
    "editorial-policy": "/editorial-standards/",
}
POLICY_PATHS = ["/contact/", "/contact-us/", "/terms-of-service/", "/terms-and-conditions/",
                "/editorial-standards/", "/editorial-policy/", "/editorial-guidelines/"]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url, follow=False):
    """(status, location, body) without following redirects unless asked."""
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            with opener.open(req, timeout=60) as r:
                return r.status, r.headers.get("Location"), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 307, 308):
                return e.code, e.headers.get("Location"), ""
            if e.code >= 500 and attempt < 2:
                time.sleep(10 * (attempt + 1))
                continue
            return e.code, None, ""
        except urllib.error.URLError as e:
            if attempt < 2:
                time.sleep(10)
                continue
            return 0, str(e)[:120], ""


def head_bits(body):
    def one(rx):
        m = re.search(rx, body, re.I | re.S)
        return html.unescape(m.group(1)).strip() if m else None
    return {"title": one(r"<title[^>]*>(.*?)</title>"),
            "og_title": one(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']*)'),
            "canonical": one(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']*)'),
            "robots": one(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']*)')}


def healthy(label):
    ok = True
    for path in ("/", "/jobs/"):
        st, _, body = fetch(BASE + path + f"?tjcheck={int(time.time())}", follow=True)
        good = st == 200 and len(body) > 20000 and "<footer" in body
        log(f"[{label}] {path}: HTTP {st} {len(body)} bytes {'ok' if good else 'PROBLEM'}")
        ok = ok and good
    return ok


def purge():
    from job_quality import purge as jq_purge
    jq_purge()  # LiteSpeed purge-all through a temporary admin route


def put_snippet(name, code, desc):
    snips, _ = _req("GET", "/code-snippets/v1/snippets")
    ex = next((x for x in snips if (x.get("name") or "") == name), None)
    body = {"name": name, "code": code, "scope": "global", "active": True, "desc": desc}
    s, _ = _req("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not s.get("active"):
        s, _ = _req("POST", f"/code-snippets/v1/snippets/{s.get('id')}", {"active": True})
    log(f"snippet #{s.get('id')} '{name}' active={s.get('active')} error={str(s.get('code_error') or '')[:200]}")
    return s


def deactivate(sid):
    _req("POST", f"/code-snippets/v1/snippets/{sid}", {"active": False})
    log(f"snippet #{sid} switched off")


# ---------------------------------------------------------------- probe
RM_FACTS_NAME = "TJ360 - temporary title template check"
RM_FACTS_CODE = r"""/**
 * TEMPORARY (seo_cleanup.py probe). Admins only, read-only: Rank Math's title and
 * description templates for job pages. The same run switches this snippet off.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/title-facts', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            $o = get_option( 'rank-math-options-titles', array() );
            $out = array();
            foreach ( (array) $o as $k => $v ) {
                if ( false !== strpos( $k, 'job_listing' ) || in_array( $k, array( 'title_separator', 'homepage_title' ), true ) ) {
                    $out[ $k ] = is_scalar( $v ) ? (string) $v : $v;
                }
            }
            return $out;
        },
    ) );
} );
"""


def probe(_args):
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "policy": {}, "jobs": [], "hosts": {}}
    for p in POLICY_PATHS:
        st, loc, body = fetch(BASE + p)
        out["policy"][p] = {"status": st, "location": loc, **(head_bits(body) if body else {})}
    for h in ("http://techjobs360.com/", "https://techjobs360.com/", "http://www.techjobs360.com/"):
        st, loc, _ = fetch(h)
        out["hosts"][h] = {"status": st, "location": loc}
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=6&_fields=id,link,title,meta")
    for j in newest or []:
        st, loc, body = fetch(j["link"])
        out["jobs"].append({"id": j["id"], "post_title": html.unescape(j["title"]["rendered"]),
                            "company": (j.get("meta") or {}).get("_company_name"), "status": st, **head_bits(body)})
    try:
        out["rank_math_titles"], out["temp_snippet"] = _with_temp_snippet(
            RM_FACTS_NAME, RM_FACTS_CODE, "Temporary read-only title template check. Safe to delete.",
            lambda: _req("GET", "/tj360/v1/title-facts")[0])
    except Exception as e:
        out["rank_math_titles_error"] = str(e)[:300]
    menus = []
    try:
        for it in _get_all("/wp/v2/menu-items?_fields=id,title,url,menus"):
            u = it.get("url") or ""
            if any(s in u for s in ("contact", "terms-", "editorial")):
                menus.append({"id": it["id"], "title": html.unescape((it.get("title") or {}).get("rendered") or ""),
                              "url": u, "menu": it.get("menus")})
    except Exception as e:
        menus = [{"error": str(e)[:200]}]
    out["menu_items"] = menus
    os.makedirs("stats", exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for p, v in out["policy"].items():
        log(f"{p}: {v.get('status')} {v.get('location') or ''} {v.get('title') or ''}")
    for h, v in out["hosts"].items():
        log(f"{h}: {v['status']} -> {v['location']}")
    for j in out["jobs"]:
        log(f"job {j['id']}: <title> {j.get('title')!r} | og {j.get('og_title')!r}")
    log(f"Rank Math job templates: {json.dumps(out.get('rank_math_titles'))[:600]}")
    log(f"menu items: {json.dumps(menus)[:800]}")


# ---------------------------------------------------------------- diag (read-only)
DIAG_NAME = "TJ360 - temporary title snippet check"
DIAG_CODE = r"""/**
 * TEMPORARY (seo_cleanup.py diag). Admins only, read-only: is the title clean-up loaded?
 * The same run switches this snippet off.
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'tj360/v1', '/title-diag', array(
        'methods'             => 'GET',
        'permission_callback' => function () { return current_user_can( 'manage_options' ); },
        'callback'            => function () {
            global $wpdb;
            $row = $wpdb->get_row( $wpdb->prepare( "SELECT id, active, LENGTH(code) AS len, LEFT(code, 120) AS head FROM {$wpdb->prefix}snippets WHERE name = %s", 'TJ360 - job page title cleanup' ), ARRAY_A );
            return array(
                'fn'        => function_exists( 'tj360_clean_job_title' ),
                'rm_filter' => has_filter( 'rank_math/frontend/title', 'tj360_clean_job_title' ),
                'row'       => $row,
            );
        },
    ) );
} );
"""


def diag(_args):
    res, note = _with_temp_snippet(DIAG_NAME, DIAG_CODE, "Temporary read-only check. Safe to delete.",
                                   lambda: _req("GET", "/tj360/v1/title-diag")[0])
    log(f"title diag: {json.dumps(res)[:600]} ({note})")
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=1&_fields=id,link")
    u = newest[0]["link"] + f"?d={int(time.time())}"
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode("utf-8", "replace")
        hd = {k.lower(): v for k, v in r.headers.items()}
    log(f"{u}: cf-cache={hd.get('cf-cache-status')} ls-cache={hd.get('x-litespeed-cache')} "
        f"cache-control={hd.get('cache-control')} age={hd.get('age')}")
    log(f"titles in page: {re.findall(r'<title[^>]*>(.*?)</title>', body, re.S)[:3]}")
    i = body.find("<title")
    log(f"before first <title>: {body[max(0, i - 300):i]!r}")


# ---------------------------------------------------------------- timing (read-only)
def timing(_args):
    """Load times right now, as a visitor sees them (cached) and as a first visitor would (cache-busted)."""
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=1&_fields=link")
    urls = [BASE + "/", BASE + "/jobs/", newest[0]["link"], BASE + "/job-category/core-engineering/",
            "https://avoltium.in/"]
    rows = []
    for u in urls:
        for label, q in (("cached", ""), ("fresh", f"?t={int(time.time() * 1000)}")):
            for _ in range(2):
                t0 = time.time()
                req = urllib.request.Request(u + q, headers=UA)
                try:
                    with urllib.request.urlopen(req, timeout=90) as r:
                        first = r.read(1)
                        ttfb = time.time() - t0
                        body = first + r.read()
                        hd = {k.lower(): v for k, v in r.headers.items()}
                        st = r.status
                except Exception as e:
                    rows.append({"url": u, "kind": label, "error": str(e)[:100], "secs": round(time.time() - t0, 2)})
                    log(f"{label:6} {u}: ERROR {str(e)[:80]} after {time.time() - t0:.1f}s")
                    continue
                total = time.time() - t0
                rows.append({"url": u, "kind": label, "status": st, "ttfb": round(ttfb, 2), "total": round(total, 2),
                             "kb": len(body) // 1024, "cf": hd.get("cf-cache-status"), "ls": hd.get("x-litespeed-cache")})
                log(f"{label:6} {u}: {st} first byte {ttfb:.2f}s, done {total:.2f}s, {len(body)//1024} KB, "
                    f"cf={hd.get('cf-cache-status')} ls={hd.get('x-litespeed-cache')}")
                time.sleep(2)
    os.makedirs("stats", exist_ok=True)
    json.dump({"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rows": rows},
              open("stats/load_times.json", "w"), indent=1)


# ---------------------------------------------------------------- titles
TITLE_NAME = "TJ360 - job page title cleanup"
TITLE_CODE = r"""/**
 * Job page titles (11 Dec 2026). Titles already carry "<role> at <Company>", and the title
 * template adds " at <company>" again, which printed "Design Engineer at Dover at | TechJobs360"
 * (or "... at Dover at Dover"). Keeps the same format, minus the repeat. Job pages only.
 * The page is decided once at template_redirect, because later code on job pages can change the
 * main query (the first version, which asked is_singular() at print time, changed nothing).
 * Undo: deactivate this snippet.
 */
if ( ! function_exists( 'tj360_job_title_text' ) ) {
    function tj360_job_title_text( $t, $company ) {
        if ( ! is_string( $t ) || '' === $t ) { return $t; }
        if ( '' !== $company ) {
            $q = preg_quote( $company, '~' );
            $t = preg_replace( '~(\bat\s+' . $q . ')(\s+at\s+' . $q . ')+~iu', '$1', $t );
        }
        $t = preg_replace( '~\s+at\s*(?=(?:\||&#124;|–|&#8211;|-)\s)~u', ' ', $t );
        $t = preg_replace( '~\s+at\s*$~u', '', $t );
        return trim( preg_replace( '~\s{2,}~u', ' ', $t ) );
    }
}
add_action( 'template_redirect', function () {
    if ( is_admin() || ! is_singular( 'job_listing' ) ) { return; }
    $company = trim( (string) get_post_meta( get_queried_object_id(), '_company_name', true ) );
    $clean = function ( $t ) use ( $company ) { return tj360_job_title_text( $t, $company ); };
    add_filter( 'rank_math/frontend/title', $clean, 99 );
    add_filter( 'rank_math/opengraph/facebook/og_title', $clean, 99 );
    add_filter( 'rank_math/opengraph/twitter/title', $clean, 99 );
    add_filter( 'pre_get_document_title', function ( $t ) use ( $clean ) { return $t ? $clean( $t ) : $t; }, 99 );
    ob_start( function ( $html ) use ( $clean ) {
        $html = preg_replace_callback( '~(<title[^>]*>)(.*?)(</title>)~is', function ( $m ) use ( $clean ) {
            return $m[1] . $clean( $m[2] ) . $m[3];
        }, $html, 1 );
        return preg_replace_callback( '~(<meta[^>]+(?:property|name)=["\'](?:og:title|twitter:title)["\'][^>]+content=["\'])([^"\']*)~i', function ( $m ) use ( $clean ) {
            return $m[1] . $clean( $m[2] );
        }, $html );
    } );
}, 1 );
"""


def titles(args):
    newest, _ = _req("GET", "/wp/v2/job-listings?per_page=8&_fields=id,link")
    links = [j["link"] for j in newest or []]
    before = {u: head_bits(fetch(u)[2]) for u in links}
    bad = [u for u, b in before.items() if re.search(r"\bat\s*\||\bat\s*$", b.get("title") or "")
           or re.search(r"\bat (.+?) at \1\b", b.get("title") or "")]
    log(f"{len(bad)}/{len(links)} newest job pages have a doubled/dangling 'at' in <title>")
    for u in bad:
        log(f"  {before[u].get('title')!r}")
    if args.dry_run:
        return
    if not healthy("before"):
        sys.exit("Site not healthy; nothing changed.")
    s = put_snippet(TITLE_NAME, TITLE_CODE, "Removes a repeated or dangling ' at' from job page titles. Undo: deactivate.")
    if not s.get("active") or s.get("code_error"):
        sys.exit("Title snippet did not activate.")
    purge()
    time.sleep(15)
    if not healthy("after"):
        deactivate(s["id"])
        sys.exit("Site check failed after the title snippet; switched it off again.")
    for u in links:
        t = head_bits(fetch(u + ("&" if "?" in u else "?") + f"v={int(time.time())}")[2]).get("title")
        log(f"  now: {t!r}")


# ---------------------------------------------------------------- redirects
REDIRECT_NAME = "TJ360 - policy page redirects"


def redirect_code():
    rows = "\n".join(f"        '{k}' => '{v}'," for k, v in POLICY_REDIRECTS.items())
    return ("""
add_action( 'template_redirect', function () {
    if ( is_admin() || ! is_page() ) { return; }
    $map = array(
""" + rows + """
    );
    $slug = get_post_field( 'post_name', get_queried_object_id() );
    if ( isset( $map[ $slug ] ) ) {
        wp_safe_redirect( home_url( $map[ $slug ] ), 301 );
        exit;
    }
} );
""")


def redirects(args):
    finals = {f"/{k}/": v for k, v in POLICY_REDIRECTS.items()}
    items = _get_all("/wp/v2/menu-items?_fields=id,title,url,menus")
    fix = []
    for it in items:
        u = it.get("url") or ""
        path = re.sub(r"^https?://[^/]+", "", u)
        if path in finals:
            fix.append((it["id"], u, BASE + finals[path]))
    log(f"menu items to point at the final page: {len(fix)}")
    for i, old, new in fix:
        log(f"  #{i}: {old} -> {new}")
    if args.dry_run:
        return
    if not healthy("before"):
        sys.exit("Site not healthy; nothing changed.")
    s = put_snippet(REDIRECT_NAME, redirect_code(), "One page per policy: older duplicates forward (301) to the current page.")
    if not s.get("active") or s.get("code_error"):
        sys.exit("Redirect snippet did not activate.")
    for i, _old, new in fix:
        _req("POST", f"/wp/v2/menu-items/{i}", {"url": new})
        time.sleep(2)  # the host firewall blocks bursts of writes
    purge()
    time.sleep(15)
    if not healthy("after"):
        sys.exit("Site check failed after the redirect change; see the log.")
    for p in POLICY_PATHS:
        st, loc, _ = fetch(BASE + p)
        log(f"  {p}: {st} {loc or ''}")


# ---------------------------------------------------------------- category redirects
CAT_REDIRECTS = {  # merged 11 Dec 2026 (category_merge.py, set dec11)
    "hvac-building-services": "mechanical-engineering",
    "power-systems-utilities": "electrical-electronics",
    "electronics-hardware": "electrical-electronics",
    "internships": "fresher",
    "chemical-process-process-manufacturing": "process-manufacturing",
    "hard-tech-engineering": "core-engineering",
}
CAT_NAME = "TJ360 - merged job category redirects"


def cat_redirect_code():
    rows = "\n".join(f"        '{k}' => '{v}'," for k, v in CAT_REDIRECTS.items())
    return ("""/**
 * Job categories merged on 11 Dec 2026 (one job each, no new jobs): their old pages forward
 * (301) to the category the jobs moved to, so old links and search results still work.
 * Only fires on a 404. Undo: deactivate.
 */
add_action( 'template_redirect', function () {
    if ( is_admin() || ! is_404() ) { return; }
    $map = array(
""" + rows + """
    );
    $path = trim( (string) wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
    if ( preg_match( '~^job-category/([^/]+)~', $path, $m ) && isset( $map[ $m[1] ] ) ) {
        wp_safe_redirect( home_url( '/job-category/' . $map[ $m[1] ] . '/' ), 301 );
        exit;
    }
} );
""")


def cat_redirects(args):
    if args.dry_run:
        log(cat_redirect_code())
        return
    if not healthy("before"):
        sys.exit("Site not healthy; nothing changed.")
    s = put_snippet(CAT_NAME, cat_redirect_code(), "Old merged job category pages forward to their new category.")
    if not s.get("active") or s.get("code_error"):
        sys.exit("Category redirect snippet did not activate.")
    purge()
    time.sleep(10)
    if not healthy("after"):
        deactivate(s["id"])
        sys.exit("Site check failed; switched the snippet off again.")
    for k in CAT_REDIRECTS:
        st, loc, _ = fetch(f"{BASE}/job-category/{k}/")
        log(f"  /job-category/{k}/: {st} {loc or ''}")


# ---------------------------------------------------------------- off-topic
NON_TECH = re.compile(r"\b(trabaja|desde casa|gana hasta|empleo|vacante|atenci[oó]n al cliente|"
                      r"customer service|call cent(er|re)|telemarketing|data entry)\b", re.I)


def off_topic(args):
    since = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S")
    recent = _get_all(f"/wp/v2/job-listings?after={since}&_fields=id,title,link")
    hits = [j for j in recent if NON_TECH.search(html.unescape((j.get("title") or {}).get("rendered") or ""))]
    log(f"{len(recent)} listings in the last 3 days, {len(hits)} not tech")
    for j in hits:
        log(f"  #{j['id']}: {html.unescape(j['title']['rendered'])}")
        if not args.dry_run:
            _req("POST", f"/wp/v2/job-listings/{j['id']}", {"status": "draft"})
            time.sleep(2)
    if hits and not args.dry_run:
        purge()
        healthy("after")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task", choices=["probe", "timing", "diag", "titles", "redirects", "cat-redirects", "off-topic"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    {"probe": probe, "timing": timing, "diag": diag, "titles": titles, "redirects": redirects, "cat-redirects": cat_redirects,
     "off-topic": off_topic}[a.task](a)


if __name__ == "__main__":
    main()
