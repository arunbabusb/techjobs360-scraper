#!/usr/bin/env python3
"""
Deploy the TechJobs360 PHP fixes WITHOUT wp-admin access, via the Code
Snippets plugin's REST API.

Why this path: this WP install's core REST plugins endpoint only installs
plugins from the wordpress.org directory (custom zip uploads 404 with
"plugins_api_failed"), and the customizer custom_css endpoint is disabled.
But "code-snippets" IS on wordpress.org — so we install it remotely, then
use its own REST API (code-snippets/v1, ships since 3.4) to inject our PHP
as snippets:

  1. TJ360 Ad Revenue Fix        (techjobs360-ad-revenue-fix.php body)
  2. TJ360 URL & SEO Hygiene     (techjobs360-url-hygiene.php body)
  3. TJ360 Jobs Page SEO Head Fix + one-shot LiteSpeed purge (inline below)

Safety:
  - every snippet is scope "front-end": if one ever fatals it breaks the
    front end only — REST/admin stay up, and this script (or wp-admin)
    can deactivate it. Global scope would brick REST too.
  - snippets are created INACTIVE, then activated one at a time with a
    front-page health check between each; on a 5xx the snippet is
    deactivated again and the script exits non-zero.
  - payloads are php -l validated in CI before any API call.

Idempotent: snippets are matched by name and updated in place.
"""

import os
import sys
import time
import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Actions runners intermittently get connection-throttled by the host
# (QUIC.cloud), which killed run #1 with a ConnectTimeout after the plugin
# install had already succeeded. Retry aggressively; every call here is
# idempotent (upserts by name, activate/deactivate are state-setting).
http = requests.Session()
http.mount("https://", HTTPAdapter(max_retries=Retry(
    total=6, connect=6, read=4, backoff_factor=3,
    status_forcelist=[429, 502, 503, 504],
    allowed_methods=None)))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("deploy_code_snippets")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

try:
    _probe = http.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
CS_API = f"{WP_URL}/wp-json/code-snippets/v1/snippets"
UA = {"User-Agent": "Mozilla/5.0 (TJ360 snippet deploy)"}


def php_body(path: str) -> str:
    """Read a single-file plugin and return its body sans the opening <?php
    (Code Snippets stores code without it)."""
    src = open(path, "r", encoding="utf-8").read()
    if src.lstrip().startswith("<?php"):
        src = src.lstrip()[len("<?php"):]
    return src.lstrip("\n")


JOBS_SEO_SNIPPET = r"""
// Force the correct SEO head on the /jobs/ page regardless of which live
// plugin overrides it with the Job Dashboard values (repo issue #121).
// PHP_INT_MAX priority so these run after any other filter.

// is_page('jobs') is NOT reliable here: the rogue override confuses the
// queried object (that's the whole bug), so detect the page from the
// request path instead.
function tj360s_is_jobs_request(): bool {
    $uri = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
    $path = strtok($uri, '?');
    $path = '/' . trim($path, '/') . '/';
    return $path === '/jobs/' || strpos($path, '/jobs/page/') === 0;
}

function tj360s_jobs_title($title) {
    if (tj360s_is_jobs_request()) {
        return 'Browse 20,000+ Tech Jobs - Software, Data, AI, DevOps & Remote | TechJobs360';
    }
    return $title;
}
add_filter('pre_get_document_title', 'tj360s_jobs_title', PHP_INT_MAX);
add_filter('rank_math/frontend/title', 'tj360s_jobs_title', PHP_INT_MAX);

add_filter('rank_math/frontend/canonical', function ($canonical) {
    if (tj360s_is_jobs_request()) {
        return home_url('/jobs/');
    }
    return $canonical;
}, PHP_INT_MAX);

add_filter('rank_math/frontend/description', function ($desc) {
    if (tj360s_is_jobs_request()) {
        return 'Search and filter thousands of live tech jobs updated daily: '
             . 'software engineering, data & AI, DevOps, cloud and remote roles '
             . 'across India and worldwide. Apply directly.';
    }
    return $desc;
}, PHP_INT_MAX);

// The rogue override doesn't go through Rank Math's canonical filter, so
// also rewrite the final HTML: every /job-dashboard/ reference in the
// head of the /jobs/ page becomes /jobs/ (canonical, og:url, rel
// next/prev pagination). Buffer opens as early as possible so it wraps
// any later buffers other plugins start.
add_action('template_redirect', function () {
    if (!tj360s_is_jobs_request()) return;
    ob_start(function ($html) {
        if (!is_string($html) || $html === '') return $html;
        $html .= "\n<!-- tj360-jobs-head-fix ran -->";
        $home = home_url('/');
        return str_replace(
            array($home . 'job-dashboard/page/',
                  'href="' . $home . 'job-dashboard/"',
                  'content="' . $home . 'job-dashboard/"'),
            array($home . 'jobs/page/',
                  'href="' . $home . 'jobs/"',
                  'content="' . $home . 'jobs/"'),
            $html
        );
    });
}, -999);

// One-shot LiteSpeed purge so all snippet fixes reach cached pages now
// instead of after the TTL. Flag name is versioned — bumping it
// re-purges on the next deploy. Targeted (not purge_all) to avoid
// the cache-stampede measured on 2026-07-15.
add_action('init', function () {
    if (get_option('tj360_snippets_purged_v5')) return;
    update_option('tj360_snippets_purged_v5', 1, false);
    do_action('litespeed_purge_url', home_url('/'));
    do_action('litespeed_purge_url', home_url('/jobs/'));
});
"""

COMPANY_BOX_SNIPPET = r"""
// Fix the company box on single job pages: the modern card style lays it
// out with display:flex, but WP Job Manager's stock rule still makes the
// logo position:absolute — ripping it out of the flex flow so it paints
// on top of the company name (name renders clipped, logo overlaps text).
// Make the logo a normal flex item again.
add_action('wp_head', function () {
    ?>
    <style id="tj360-company-box-fix">
    html body .single_job_listing .company img.company_logo,
    html body .single_job_listing .company .company_logo {
        position: static !important;
        float: none !important;
        left: auto !important;
        width: 56px !important;
        height: 56px !important;
        flex-shrink: 0;
        border-radius: 10px;
        object-fit: cover;
    }
    html body .single_job_listing .company .company_header {
        margin: 0 !important;
        min-height: 0 !important;
    }
    html body .single_job_listing .company .name {
        margin: 0 !important;
        padding: 0 !important;
        line-height: 1.4 !important;
    }
    </style>
    <?php
}, 9999);
"""

MENU_UNBLOCK_SNIPPET = r"""
// The Customizer "Additional CSS" carries an old modal-blocker rule that
// force-hides any div whose class or id contains "popup" — which also nukes
// Astra's mobile menu drawer (#ast-mobile-popup / .ast-mobile-popup-*): the
// hamburger works, the drawer opens, and this rule instantly hides it.
// Patch the stored CSS once to exclude the menu, then purge LiteSpeed so
// every cached page picks the fix up. Token-level replaces are whitespace-
// immune; the guard string keeps this idempotent across re-deploys.
add_action('init', function () {
    if (get_option('tj360_menu_unblock_v1')) return;
    if (!function_exists('wp_get_custom_css') || !function_exists('wp_update_custom_css_post')) return;
    $css = wp_get_custom_css();
    if ($css && strpos($css, 'ast-mobile-popup') === false) {
        $patched = str_replace(
            'div[class*="popup"]',
            'div[class*="popup"]:not([class*="ast-mobile-popup"])',
            $css
        );
        $patched = str_replace(
            'div[id*="popup"]',
            'div[id*="popup"]:not(#ast-mobile-popup)',
            $patched
        );
        if ($patched !== $css) {
            $r = wp_update_custom_css_post($patched);
            if (is_wp_error($r)) return; // leave the flag unset so we retry
            do_action('litespeed_purge_all');
        }
    }
    update_option('tj360_menu_unblock_v1', 1, false);
});

// Hamburger hardening. Astra hides #ast-mobile-header with display:none and
// the ONLY rule that reveals it is `.ast-header-break-point #ast-mobile-header`
// — a body class added by its deferred frontend JS. On a slow mobile
// connection (six deferred bundles from a weak shared host) that JS can land
// late or not at all, and the header then never appears. Make visibility
// CSS-only at Astra's own 921px breakpoint; the JS class just re-confirms it.
add_action('wp_head', function () {
    ?>
    <style id="tj360-menu-hardening">
    @media (max-width: 921.98px) {
        html body #ast-mobile-header { display: block !important; }
        html body #ast-desktop-header { display: none !important; }
    }
    </style>
    <?php
}, 9998);

// Same failure mode for the click: the drawer only opens via that same
// deferred bundle. A tiny self-contained fallback binds the toggle when
// Astra's JS demonstrably did not run (body never got ast-header-break-point
// on a mobile viewport). The guard prevents double-binding when Astra works.
// data-no-optimize keeps LiteSpeed from deferring/rewriting this script.
add_action('wp_footer', function () {
    ?>
    <script id="tj360-menu-fallback" data-no-optimize="1">
    (function () {
        function arm() {
            try {
                if (!window.matchMedia('(max-width: 921.98px)').matches) return;
                if (document.body.classList.contains('ast-header-break-point')) return; // Astra JS ran
                document.body.classList.add('ast-header-break-point');
                var pop = document.getElementById('ast-mobile-popup');
                if (!pop) return;
                function setOpen(open) {
                    pop.classList.toggle('active', open);
                    pop.classList.toggle('show', open);
                    document.body.classList.toggle('ast-popup-nav-open', open);
                }
                var toggles = document.querySelectorAll('#ast-mobile-header .menu-toggle, .ast-mobile-header-wrap .menu-toggle');
                for (var i = 0; i < toggles.length; i++) {
                    toggles[i].addEventListener('click', function (e) {
                        e.preventDefault();
                        setOpen(!pop.classList.contains('active'));
                    });
                }
                var close = document.getElementById('menu-toggle-close');
                if (close) close.addEventListener('click', function () { setOpen(false); });
                var overlay = pop.querySelector('.ast-mobile-popup-overlay');
                if (overlay) overlay.addEventListener('click', function () { setOpen(false); });
            } catch (err) {}
        }
        if (document.readyState === 'complete') setTimeout(arm, 1500);
        else window.addEventListener('load', function () { setTimeout(arm, 1500); });
    })();
    </script>
    <?php
}, 9998);
"""

TABLE_CLEANUP_SNIPPET = r"""
// Run-once: purge legacy rows from the snippets table by direct SQL.
// The wp_snippets table survived an old uninstall of Code Snippets and its
// ~190 legacy rows break the plugin's own delete path (REST DELETE returns
// HTTP 500 on them, and the plugin's cached listing goes stale), so the
// normal cleanup route can't finish the job. Deleting at the SQL level
// bypasses the broken handler. Safety: only rows with active = 0 are
// touched — the live TJ360 fixes are all active — plus an explicit ID
// exclusion as a second belt. Owner approved deleting all inactive
// snippets on 2026-07-12 (full backups in the cleanup workflow artifacts).
add_action('init', function () {
    if (get_option('tj360_snippets_sql_cleanup_v1')) return;
    global $wpdb;
    $table = $wpdb->prefix . 'snippets';
    if ($wpdb->get_var($wpdb->prepare('SHOW TABLES LIKE %s', $table)) !== $table) {
        update_option('tj360_snippets_sql_cleanup_v1', 'no-table', false);
        return;
    }
    $keep_ids = implode(',', array_map('intval', [192, 193, 194, 195, 196, 197]));
    $deleted = $wpdb->query("DELETE FROM {$table} WHERE active = 0 AND id NOT IN ({$keep_ids})");
    wp_cache_flush(); // drop the plugin's stale cached snippet list
    update_option('tj360_snippets_sql_cleanup_v1', 'deleted:' . (int) $deleted, false);
});
"""


JUNK_POSTS_SNIPPET = r"""
// Run-once: trash the 4 junk job-posts the dead WP-side pipeline saved as
// REGULAR blog posts (type post, no category) before it stopped on
// 2026-06-22. They surfaced on the rogue Job Dashboard archive and are thin
// duplicate content for Google. Explicit ID allowlist — the only other blog
// post (19981, Career Guide) is real and untouched. wp_trash_post is
// reversible from wp-admin for 30 days.
add_action('init', function () {
    if (get_option('tj360_junk_posts_trashed_v1')) return;
    $trashed = 0;
    foreach (array(99493, 93231, 88309, 75787) as $pid) {
        $p = get_post($pid);
        if ($p && $p->post_type === 'post' && $p->post_status === 'publish') {
            if (wp_trash_post($pid)) $trashed++;
        }
    }
    update_option('tj360_junk_posts_trashed_v1', 'trashed:' . $trashed, false);
});
"""


def install_code_snippets_plugin() -> bool:
    r = http.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=90)
    r.raise_for_status()
    for p in r.json():
        if p.get("plugin", "").startswith("code-snippets/"):
            log.info("code-snippets already installed (status=%s v%s)",
                     p.get("status"), p.get("version"))
            if p.get("status") != "active":
                a = http.post(f"{WP_URL}/wp-json/wp/v2/plugins/{p['plugin']}",
                                  auth=AUTH, json={"status": "active"}, timeout=90)
                log.info("activate -> HTTP %s", a.status_code)
                return a.status_code in (200, 201)
            return True

    log.info("Installing code-snippets from wordpress.org…")
    r = http.post(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH,
                      json={"slug": "code-snippets", "status": "active"}, timeout=120)
    log.info("install -> HTTP %s: %s", r.status_code, r.text[:300])
    return r.status_code in (200, 201)


def list_snippets():
    r = http.get(CS_API, auth=AUTH, timeout=90)
    if r.status_code != 200:
        log.error("Cannot list snippets (HTTP %s): %s", r.status_code, r.text[:300])
        return None
    return r.json()


def upsert_snippet(existing, name: str, desc: str, code: str):
    # PRESERVE the live active state on updates. The old behaviour (always
    # upsert as inactive, reactivate afterwards) meant a cancelled run left
    # every snippet after the cancellation point OFF — exactly what happened
    # on 2026-07-15 (two cancelled runs) and silently disabled the Speed Fix
    # for three days. Payloads are php -l linted in CI before this runs, the
    # snippets are front-end scope (a fatal can't take down REST/admin), and
    # the caller health-checks the front page right after each upsert.
    match = next((s for s in existing if s.get("name") == name), None)
    was_active = bool(match.get("active")) if match else False
    payload = {"name": name, "desc": desc, "code": code,
               "scope": "front-end", "priority": 10, "active": was_active}
    if match:
        r = http.put(f"{CS_API}/{match['id']}", auth=AUTH, json=payload, timeout=90)
    else:
        r = http.post(CS_API, auth=AUTH, json=payload, timeout=90)
    if r.status_code not in (200, 201):
        log.error("upsert %r failed (HTTP %s): %s", name, r.status_code, r.text[:300])
        return None
    sid = r.json().get("id")
    log.info("upserted %r as snippet #%s (%s)", name, sid,
             "kept active" if was_active else "inactive")
    if was_active:
        time.sleep(1)
        code_now = front_page_status()
        if code_now >= 500 or code_now == 0:
            log.error("Front end unhealthy right after updating %r — rolling "
                      "back to inactive.", name)
            http.patch(f"{CS_API}/{sid}", auth=AUTH, json={"active": False}, timeout=90)
            return None
    return sid


def front_page_status() -> int:
    try:
        r = http.get(f"{WP_URL}/", headers=UA, timeout=90,
                         params={"snipcheck": str(int(time.time()))})
        return r.status_code
    except Exception:
        return 0


def activate_with_healthcheck(sid: int, name: str) -> bool:
    r = http.patch(f"{CS_API}/{sid}", auth=AUTH, json={"active": True}, timeout=90)
    if r.status_code not in (200, 201):
        log.error("activate %r failed (HTTP %s): %s", name, r.status_code, r.text[:300])
        return False
    time.sleep(2)
    code = front_page_status()
    log.info("activated %r — front page now HTTP %s", name, code)
    if code >= 500 or code == 0:
        log.error("Front end unhealthy after activating %r — rolling back.", name)
        http.patch(f"{CS_API}/{sid}", auth=AUTH, json={"active": False}, timeout=90)
        return False
    return True


def verify_live() -> bool:
    ok = True
    try:
        home = http.get(f"{WP_URL}/", headers=UA, timeout=90,
                            params={"vfy": str(int(time.time()))}).text
        got_css = 'tj360-ad-recovery' in home
        log.info("verify: ad-recovery CSS on homepage: %s", got_css)
        ok &= got_css

        # Speed fix: the legacy pro-v9 block must be stripped from the front
        # page (deterministic — the ?vfy= param forces an uncached render, so
        # the output buffer runs). The Ad Inserter external-JS switch is
        # logged but not gated: LiteSpeed's JS optimizer may rewrite the tag.
        procore_gone = 'tj360-pro-core-css' not in home
        log.info("verify: legacy pro-v9 CSS stripped from homepage: %s", procore_gone)
        ok &= procore_gone
        log.info("verify: Ad Inserter external ai-functions script seen: %s "
                 "(informational)", 'ai-functions' in home)
        log.info("verify: homepage HTML size: %d KB", len(home) // 1024)

        jobs = http.get(f"{WP_URL}/jobs/", headers=UA, timeout=90,
                            params={"vfy": str(int(time.time()))}).text
        title_ok = "<title>Job Dashboard" not in jobs
        canon_ok = f'rel="canonical" href="{WP_URL}/job-dashboard/"' not in jobs
        log.info("verify: /jobs/ title fixed: %s, canonical fixed: %s", title_ok, canon_ok)
        ok &= title_ok and canon_ok

        # Speed Fix v1.2.0: a removed /job/ URL must return the lightweight
        # 410 page (~3 KB), not the full themed 404 render (~380 KB). A
        # made-up slug is always a cache miss, so this exercises live PHP.
        gone = http.get(f"{WP_URL}/job/tj360-verify-gone-{int(time.time())}/",
                        headers=UA, timeout=90)
        gone_ok = gone.status_code == 410 and len(gone.text) < 20000
        log.info("verify: removed-job URL -> HTTP %s, %d KB (light-410 ok: %s)",
                 gone.status_code, len(gone.text) // 1024, gone_ok)
        ok &= gone_ok
    except Exception as e:
        log.error("verification fetch failed: %s", e)
        ok = False
    return ok


def main() -> int:
    if not install_code_snippets_plugin():
        log.error("Could not install/activate the Code Snippets plugin.")
        return 1

    existing = list_snippets()
    if existing is None:
        log.error("Code Snippets REST API not reachable — is the plugin active "
                  "and >= 3.4? (GET %s failed)", CS_API)
        return 1
    log.info("Existing snippets: %s", [(s.get("id"), s.get("name"), s.get("active"))
                                       for s in existing])

    plan = [
        ("TJ360 Ad Revenue Fix",
         "Un-clips mobile ads + excludes ad/analytics scripts from JS delay. "
         "Source: techjobs360-ad-revenue-fix.php (repo).",
         php_body("techjobs360-ad-revenue-fix.php")),
        ("TJ360 URL & SEO Hygiene",
         "301-collapses double-slash URLs, normalizes output links, Rank Math "
         "breadcrumbs on job pages. Source: techjobs360-url-hygiene.php (repo).",
         php_body("techjobs360-url-hygiene.php")),
        ("TJ360 Jobs Page SEO Head Fix",
         "Forces correct title/canonical on /jobs/ (issue #121) + one-shot "
         "LiteSpeed purge.",
         JOBS_SEO_SNIPPET),
        ("TJ360 Company Box Fix",
         "Single job pages: stops the WPJM absolute-positioned logo from "
         "painting over the company name in the flex company card.",
         COMPANY_BOX_SNIPPET),
        ("TJ360 Menu Unblock",
         "Run-once: excludes Astra's #ast-mobile-popup menu drawer from the "
         "legacy modal-blocker selectors in Customizer Additional CSS, then "
         "purges LiteSpeed.",
         MENU_UNBLOCK_SNIPPET),
        ("TJ360 Snippet Table Cleanup",
         "Run-once: SQL-deletes the legacy inactive rows in wp_snippets that "
         "the plugin's own delete path 500s on (owner-approved 2026-07-12; "
         "backups in the cleanup workflow artifacts).",
         TABLE_CLEANUP_SNIPPET),
        ("TJ360 Speed Fix",
         "Ad Inserter frontend JS as external cacheable file (AI_EXTERNAL_JS) "
         "instead of a ~110 KB inline blob per page, strips the legacy pro-v9 "
         "inline CSS on the front page, 8h LiteSpeed TTL for job singles, "
         "one-shot purge per version. Source: techjobs360-speed-fix.php (repo).",
         php_body("techjobs360-speed-fix.php")),
        ("TJ360 Junk Blog Posts Cleanup",
         "Run-once: trashes the 4 junk job-posts the dead WP-side pipeline "
         "saved as regular blog posts (explicit ID allowlist; reversible "
         "30 days).",
         JUNK_POSTS_SNIPPET),
        ("TJ360 Job Retention",
         "Twice-daily WP-Cron sweep: trashes jobs expired >14 days (already "
         "noindexed), permanently deletes trash >30 days old. Bounded batches. "
         "Source: techjobs360-job-retention.php (repo).",
         php_body("techjobs360-job-retention.php")),
        ("TJ360 UI Guard",
         "Keeps AdSense Ad Intents out of functional UI (google-anno-skip on "
         "hero/stats/company box/breadcrumbs/counters), hides auto 'Discover "
         "more' units injected above the h1, fixes the double breadcrumb "
         "separator, noindexes saved-jobs/job-alerts, meta descriptions for "
         "About/Contact, adds the missing footer nav. "
         "Source: techjobs360-ui-guard.php (repo).",
         php_body("techjobs360-ui-guard.php")),
        ("TJ360 SEO Enhancer",
         "JobPosting schema for Google for Jobs, meta descriptions, OG/Twitter "
         "Card tags, canonical URLs, WebSite/Organisation/BreadcrumbList/FAQPage "
         "schema, font preconnect hints, page title optimisation, noindex for "
         "expired jobs (via Rank Math filter), 410 Gone for deleted job URLs, "
         "Rank Math sitemap exclusion for expired listings, LiteSpeed cache "
         "override for WP Job Manager shortcode pages. "
         "Source: techjobs360-seo-enhancer.php (repo).",
         php_body("techjobs360-seo-enhancer.php")),
        ("TJ360 IndexNow",
         "Serves the IndexNow key file at /{key}.txt for Bing/Yandex "
         "verification. Auto-submits newly published job URLs to "
         "api.indexnow.org on publish for instant crawling across all "
         "IndexNow member search engines. No API credentials needed. "
         "Source: techjobs360-indexnow.php (repo).",
         php_body("techjobs360-indexnow.php")),
    ]

    ids = []
    for name, desc, code in plan:
        sid = upsert_snippet(existing, name, desc, code)
        if sid is None:
            return 1
        ids.append((sid, name))

    for sid, name in ids:
        if not activate_with_healthcheck(sid, name):
            return 1

    # The site's old wp_snippets table survived a previous uninstall of Code
    # Snippets: reinstalling the plugin woke ~30 legacy snippets (old SEO /
    # cache / menu experiments) back up. Unknown dormant code must not run on
    # an unattended site — deactivate everything that isn't ours. (They stay
    # stored; nothing is deleted.)
    ours = {sid for sid, _ in ids}
    legacy_active = [s2 for s2 in (list_snippets() or [])
                     if s2.get("active") and s2.get("id") not in ours]
    log.info("Deactivating %d legacy snippets: %s", len(legacy_active),
             [(s2.get("id"), (s2.get("name") or "")[:40]) for s2 in legacy_active])
    for s2 in legacy_active:
        r = http.patch(f"{CS_API}/{s2['id']}", auth=AUTH,
                       json={"active": False}, timeout=90)
        if r.status_code not in (200, 201):
            log.warning("  could not deactivate legacy #%s (HTTP %s)",
                        s2.get("id"), r.status_code)
    code = front_page_status()
    log.info("Front page after legacy deactivation: HTTP %s", code)
    if code >= 500 or code == 0:
        log.error("Front end unhealthy after legacy deactivation!")
        return 1

    time.sleep(3)
    if not verify_live():
        log.warning("Snippets active but live verification incomplete — cached "
                    "pages may need the one-shot purge a moment longer; re-run "
                    "this workflow to re-verify.")
        return 1

    log.info("SUCCESS: all fixes live.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
