<?php
/**
 * Plugin Name: TechJobs360 URL & SEO Hygiene
 * Description: Collapses accidental double-slash URLs (…techjobs360.com//jobs/…) with a 301 redirect and normalizes them in rendered HTML so every category link resolves to one canonical, cacheable URL. Renders Rank Math breadcrumbs above single job listings when the theme doesn't. 301s the broken "/?job_listing_category=slug" homepage-card links (WordPress ignores that unregistered query var and served the rogue Job Dashboard blog archive instead — junk posts, wrong content) to the real filtered job search at /jobs/?search_category=slug, and rewrites those links in the page HTML so crawlers never see the redirecting form.
 * Version: 1.1.1
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// 1) SERVER-SIDE: 301 any request whose PATH contains "//" to
//    the collapsed path. Fixes the duplicate-URL problem for
//    SEO and the LiteSpeed cache no matter which component
//    generates the bad link (the "//jobs/?search_category=…"
//    links come from a live-only link builder, so this is the
//    durable, source-agnostic fix).
// ============================================================
add_action('init', 'tj360h_collapse_double_slash', 0);
function tj360h_collapse_double_slash(): void {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || (defined('REST_REQUEST') && REST_REQUEST)) return;
    if (empty($_SERVER['REQUEST_URI'])) return;

    $uri = $_SERVER['REQUEST_URI'];
    $qpos  = strpos($uri, '?');
    $path  = $qpos === false ? $uri : substr($uri, 0, $qpos);
    $query = $qpos === false ? ''   : substr($uri, $qpos);

    if (strpos($path, '//') === false) return;

    $clean = preg_replace('#/{2,}#', '/', $path);
    if ($clean === $path) return;

    wp_safe_redirect(home_url($clean) . $query, 301);
    exit;
}

// ============================================================
// 1b) SERVER-SIDE: route broken taxonomy query-var links to the
//     real filtered job search. The homepage "Browse by Category"
//     cards link to /?job_listing_category=slug (Job Board Pro's
//     fallback because this site's WPJM taxonomies have no public
//     rewrites). WordPress does not register that query var, so
//     the request fell through to the rogue "Job Dashboard" blog
//     archive — a page of junk type-post entries, nothing to do
//     with the clicked category (observed live 2026-07-18).
//     301 to /jobs/?search_category=slug: WPJM's [jobs] filter
//     form reads search_category and the AJAX results honour it.
//     Also catches the raw ?taxonomy=…&term=… fallback form.
//     Covers every link already baked into cached pages.
// ============================================================
add_action('init', 'tj360h_route_taxonomy_queries', 1);
function tj360h_route_taxonomy_queries(): void {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || (defined('REST_REQUEST') && REST_REQUEST)) return;

    $path = strtok((string) ($_SERVER['REQUEST_URI'] ?? ''), '?');
    if (rtrim($path, '/') === '/jobs') return; // never rewrite the target page

    $slug = '';
    if (isset($_GET['job_listing_category']) && is_string($_GET['job_listing_category']) && $_GET['job_listing_category'] !== '') {
        $slug = wp_unslash($_GET['job_listing_category']);
    } elseif (
        isset($_GET['taxonomy'], $_GET['term'])
        && is_string($_GET['taxonomy']) && is_string($_GET['term']) && $_GET['term'] !== ''
        && in_array($_GET['taxonomy'], array('job_listing_category', 'job_listing_type', 'job_listing_region'), true)
    ) {
        $slug = $_GET['taxonomy'] === 'job_listing_category' ? wp_unslash($_GET['term']) : '';
        if ($slug === '') { // type/region: no matching /jobs/ facet param — send to the search page unfiltered
            wp_safe_redirect(home_url('/jobs/'), 301);
            exit;
        }
    } elseif (!empty($_GET['job_listing_type']) || !empty($_GET['job_listing_region'])) {
        wp_safe_redirect(home_url('/jobs/'), 301);
        exit;
    } else {
        return;
    }

    $slug = strtolower(preg_replace('/[^A-Za-z0-9\-_]/', '', $slug));
    $to   = $slug !== ''
        ? home_url('/jobs/?search_category=' . rawurlencode($slug))
        : home_url('/jobs/');
    wp_safe_redirect($to, 301);
    exit;
}

// ============================================================
// 2) OUTPUT: normalize double slashes after the domain inside
//    the rendered HTML so users/crawlers never follow the bad
//    URL in the first place. Deliberately narrow — only our own
//    domain is touched, so protocol-relative third-party URLs
//    ("//pagead2.googlesyndication.com/…") are left alone.
//    Also rewrites the broken /?job_listing_category=slug links
//    (see 1b) to their /jobs/?search_category=slug destination
//    so crawlers never crawl through the 301.
// ============================================================
add_action('template_redirect', 'tj360h_buffer_start', 1);
function tj360h_buffer_start(): void {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || (defined('REST_REQUEST') && REST_REQUEST)) return;
    ob_start('tj360h_normalize_links');
}

function tj360h_normalize_links($html) {
    if (!is_string($html) || $html === '') return $html;
    // techjobs360.com//anything -> techjobs360.com/anything (repeat for /// etc.)
    $html = preg_replace('#(techjobs360\.com)/{2,}#', '$1/', $html);
    // /?job_listing_category=slug -> /jobs/?search_category=slug (href/content attrs only)
    $html = preg_replace(
        '#(href|content)=("|\')https://(www\.)?techjobs360\.com/\?job_listing_category=([A-Za-z0-9\-_]+)\2#',
        '$1=$2https://www.techjobs360.com/jobs/?search_category=$4$2',
        $html
    );
    return $html;
}

// ============================================================
// Purge the LiteSpeed page cache when this plugin (de)activates
// so already-cached pages with double-slash links refresh now
// instead of after the 7-day TTL.
// ============================================================
register_activation_hook(__FILE__, 'tj360h_purge_cache');
register_deactivation_hook(__FILE__, 'tj360h_purge_cache');
function tj360h_purge_cache(): void {
    do_action('litespeed_purge_all');
}

// ============================================================
// 3) BREADCRUMBS: Rank Math breadcrumbs above single job pages
//    and job archives via Astra's content hook. Guarded so a
//    missing Rank Math or non-Astra theme can never fatal.
// ============================================================
add_action('astra_entry_content_before', 'tj360h_breadcrumbs', 5);
add_action('astra_primary_content_top', 'tj360h_breadcrumbs_archive', 5);

function tj360h_breadcrumbs(): void {
    if (!is_singular('job_listing')) return;
    tj360h_render_breadcrumbs();
}

function tj360h_breadcrumbs_archive(): void {
    if (!is_post_type_archive('job_listing') && !is_tax(array('job_listing_category', 'job_listing_type', 'job_listing_region'))) return;
    tj360h_render_breadcrumbs();
}

function tj360h_render_breadcrumbs(): void {
    static $done = false; // both hooks can fire on some layouts — print once
    if ($done || !function_exists('rank_math_the_breadcrumbs')) return;
    $done = true;
    echo '<div class="tj360h-breadcrumbs" style="font-size:.82rem;opacity:.85;margin:0 0 14px">';
    rank_math_the_breadcrumbs();
    echo '</div>';
}
