<?php
/**
 * Plugin Name: TechJobs360 Speed Fix
 * Description: Cuts per-page HTML weight and raises cache hit-ratio. 1) Ad Inserter: serve its ~83 KB frontend JS as one cacheable external file (official AI_EXTERNAL_JS switch) instead of inlining it into every page — LiteSpeed's inline-JS defer was base64-inflating that to ~110 KB of uncacheable payload per page view. 2) Front page: remove the legacy pro-v9 "tj360-pro-core-css"/"tj360-fixes-css" style blocks (~43 KB) that Job Board Pro's takeover dequeue cannot catch because they are echoed straight into wp_head. 3) Single job pages: raise the LiteSpeed TTL to 8 h — job content is static once published, and the sitewide 1 h TTL made the first visitor each hour eat a full uncached render. 4) One-shot LiteSpeed purge per plugin version so already-cached pages regenerate with the lighter markup. 5) Deleted /job/ URLs: serve a ~3 KB branded "job no longer available" page with 410 status instead of the full 380 KB themed 404 render (crawlers hit thousands of removed jobs; each hit was an uncached 3-5 s PHP render). 6) Flush Job Board Pro's section transients when a job is TRASHED, not just deleted — the maintenance cleanup trashes junk jobs, and the stale transients kept dead links in "Latest Jobs" on freshly cached homepages.
 * Version: 1.2.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

define('TJ360_SPEEDFIX_VERSION', '1.2.0');

// ============================================================
// 1. Ad Inserter: external JS file instead of inline.
//
// Ad Inserter inlines every frontend module (mobile-detect, lists,
// rotation, tracking...) into the footer of EVERY page when its
// "JavaScript code" setting is Inline (the default). LiteSpeed's
// "Load Inline JS: Deferred" then converts that blob to a base64
// data URI, inflating it ~33% — measured ~110 KB per page on the
// live homepage, re-downloaded on every single page view.
//
// AI_EXTERNAL_JS is Ad Inserter's own override: with it defined,
// only the small per-page config stubs stay inline and the heavy
// code loads once from js/ai-functions.min.js (async, immutable,
// browser/CDN-cached across all pages).
//
// No-op safety: Ad Inserter ignores this constant while its "Wait
// for jQuery" setting is enabled — verified OFF on the live site
// (the inline blob carries no jquery-wait wrapper), so the switch
// takes effect; if that setting is ever turned on, pages simply
// fall back to today's inline behaviour.
// ============================================================

if (!defined('AI_EXTERNAL_JS')) {
    define('AI_EXTERNAL_JS', true);
}

// ============================================================
// 2. Front page: drop the legacy pro-v9 inline CSS (~43 KB).
//
// Job Board Pro's takeover mode dequeues the 'tj360-pro-core' /
// 'tj360-fixes' handles on the front page, yet the live homepage
// still ships <style id="tj360-pro-core-css"> — the block is
// echoed directly into wp_head (WP-registered inline styles get an
// id ending in "-inline-css", this one doesn't), so no dequeue can
// reach it. Every front-page section is Job Board Pro's own markup
// and pro-core only fights it (it's the block that ghosts category
// icons with opacity:.15, which the Ad Revenue Fix has to
// !important its way past).
//
// Belt and braces: try the dequeues anyway, then strip whatever
// still made it into the output. The buffer runs only on guest
// front-page requests, i.e. only on a LiteSpeed cache MISS — cached
// hits never execute PHP.
// ============================================================

add_action('wp_print_styles', 'tj360_speedfix_dequeue_legacy', 0);
function tj360_speedfix_dequeue_legacy(): void {
    if (!is_front_page()) return;
    foreach (array('tj360-pro-core', 'tj360-fixes') as $handle) {
        wp_dequeue_style($handle);
        wp_deregister_style($handle);
    }
}

add_action('template_redirect', 'tj360_speedfix_buffer_start', 2);
function tj360_speedfix_buffer_start(): void {
    if (is_admin() || is_user_logged_in()) return;
    if (defined('DOING_AJAX') && DOING_AJAX) return;
    if (!is_front_page()) return;
    ob_start('tj360_speedfix_strip_legacy_css');
}

function tj360_speedfix_strip_legacy_css($html) {
    if (!is_string($html) || stripos($html, 'tj360-pro-core-css') === false) {
        return $html;
    }
    $out = preg_replace(
        '#<style\b[^>]*\bid=(["\'])(?:tj360-pro-core-css|tj360-fixes-css)\1[^>]*>.*?</style>#si',
        '',
        $html
    );
    return null === $out ? $html : $out;
}

// ============================================================
// 3. Single job pages: 8 h LiteSpeed TTL.
//
// The live cache-fix snippet forces public caching with a 1 h TTL
// for all guest pages (template_redirect @999). Job posts never
// change after publish (expiry is handled by the backfill jobs), so
// re-rendering each one every hour just burns PHP workers and gives
// the first visitor per hour a 3-5 s TTFB. Runs at 1000 so it wins
// the last-call on litespeed_control_set_ttl for job singles only;
// homepage and archives keep the 1 h TTL + publish-purge they
// already have. Harmless no-op if LiteSpeed is absent.
// ============================================================

add_action('template_redirect', 'tj360_speedfix_job_ttl', 1000);
function tj360_speedfix_job_ttl(): void {
    if (is_admin() || is_user_logged_in()) return;
    if (defined('DOING_AJAX') && DOING_AJAX) return;
    if (!is_singular('job_listing')) return;
    do_action('litespeed_control_set_ttl', 8 * HOUR_IN_SECONDS);
}

// ============================================================
// 4. One-shot cache purge per version — TARGETED, not purge-all.
//
// Cached pages still contain the old markup until they expire or are
// purged. v1.1.0 used litespeed_purge_all here: emptying ~20k cached
// job pages at once sent every crawler/visitor to an uncached PHP
// render and starved the workers (measured 120s+ TTFB during the
// refill stampede, 2026-07-15 11:20). Purge only the front page and
// jobs archive; job singles age out naturally via their 8 h TTL.
// ============================================================

add_action('init', 'tj360_speedfix_purge_once', 99);
function tj360_speedfix_purge_once(): void {
    if (get_option('tj360_speedfix_purge_done') === TJ360_SPEEDFIX_VERSION) return;
    if (!has_action('litespeed_purge_url')) return; // LiteSpeed not loaded (yet)
    update_option('tj360_speedfix_purge_done', TJ360_SPEEDFIX_VERSION, false);
    do_action('litespeed_purge_url', home_url('/'));
    do_action('litespeed_purge_url', home_url('/jobs/'));
}

// ============================================================
// 5. Keep the homepage cache warm between publishes.
//
// Job Board Pro purges the front page + jobs archive on every job
// publish, debounced by a 3-minute transient lock. With jobs
// publishing about once a minute, the homepage cache lives only
// ~3 minutes — measured 2026-07-15: most homepage hits were misses
// with 3-5 s TTFB, and only the lucky ones inside the window got the
// <1 s cached response. Re-arm the lock to 10 minutes right after
// JBP's own handler runs (priority 11 > its default 10), so purges
// happen at most every 10 minutes. Cost: "Latest Jobs" on the
// homepage can lag up to 10 minutes — the same freshness trade the
// 3-minute debounce already accepted, just sized to the real publish
// rate.
// ============================================================

add_action('save_post_job_listing', 'tj360_speedfix_stretch_purge_lock', 11);
function tj360_speedfix_stretch_purge_lock(): void {
    if (get_transient('tj360p_purge_lock')) {
        set_transient('tj360p_purge_lock', 1, 10 * MINUTE_IN_SECONDS);
    }
}

// ============================================================
// 6. Deleted /job/ URLs: lightweight 410 instead of a full render.
//
// The SEO Enhancer's template_redirect@10 handler correctly sends
// status 410 for removed job URLs, but then lets WordPress render
// the entire themed 404 page — 380 KB of HTML, never cached
// (nocache_headers), 2.7-4.7 s TTFB measured 2026-07-18. With
// ~20k jobs cycling through publish→expire→delete, crawlers hit
// removed URLs constantly and each hit burned a full PHP render.
//
// Run at priority 5 (before the enhancer's 10): send the 410 with
// a ~3 KB self-contained page that routes the visitor to /jobs/,
// ask LiteSpeed to cache it for a day (harmless no-op if LiteSpeed
// refuses to cache non-200s), and exit before the theme loads.
// The 410 status itself is unchanged — Google de-indexing behaviour
// stays exactly as the SEO Enhancer set it up.
// ============================================================

add_action('template_redirect', 'tj360_speedfix_light_410', 5);
function tj360_speedfix_light_410(): void {
    if (is_admin() || is_user_logged_in()) return;
    if (defined('DOING_AJAX') && DOING_AJAX) return;
    if (!is_404()) return;
    $method = isset($_SERVER['REQUEST_METHOD']) ? strtoupper((string) $_SERVER['REQUEST_METHOD']) : 'GET';
    if ($method !== 'GET' && $method !== 'HEAD') return;
    $base = apply_filters('tj360_job_url_base', '/job/');
    $path = (string) parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
    if ($base === '' || strpos($path, $base) !== 0) return;

    status_header(410);
    header('Content-Type: text/html; charset=utf-8');
    // Let LiteSpeed keep a copy so repeat crawler hits don't re-render.
    do_action('litespeed_control_force_cacheable');
    do_action('litespeed_control_set_ttl', DAY_IN_SECONDS);

    $jobs_url = esc_url(home_url('/jobs/'));
    $home_url = esc_url(home_url('/'));
    echo '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width, initial-scale=1">'
        . '<meta name="robots" content="noindex">'
        . '<title>Job no longer available | TechJobs360</title>'
        . '<style>'
        . ':root{color-scheme:light dark}'
        . 'body{font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f8f7ff;color:#1f2937}'
        . '@media (prefers-color-scheme:dark){body{background:#111827;color:#e5e7eb}}'
        . '.card{max-width:480px;margin:24px;padding:40px 32px;text-align:center;background:#fff;border-radius:16px;box-shadow:0 10px 40px rgba(101,76,246,.10)}'
        . '@media (prefers-color-scheme:dark){.card{background:#1f2937;box-shadow:0 10px 40px rgba(0,0,0,.4)}}'
        . 'h1{font-size:22px;margin:0 0 8px}'
        . 'p{margin:0 0 24px;line-height:1.6;opacity:.8}'
        . '.btn{display:inline-block;margin:4px;padding:12px 22px;border-radius:10px;text-decoration:none;font-weight:600}'
        . '.btn-primary{background:#654cf6;color:#fff}'
        . '.btn-ghost{color:#654cf6;border:1.5px solid #654cf6}'
        . '</style></head><body><div class="card">'
        . '<h1>This job is no longer available</h1>'
        . '<p>The listing has expired or been filled. Thousands of fresh tech jobs are posted on TechJobs360 every day &mdash; your next role is one click away.</p>'
        . '<a class="btn btn-primary" href="' . $jobs_url . '">Browse live jobs</a>'
        . '<a class="btn btn-ghost" href="' . $home_url . '">Go to homepage</a>'
        . '</div></body></html>';
    exit;
}

// ============================================================
// 7. Flush Job Board Pro's transients when a job is TRASHED.
//
// JBP flushes its "Latest Jobs"/counts transients on
// save_post_job_listing and deleted_post — but the daily
// maintenance cleanup TRASHES junk jobs (reversible, 30-day
// retention), and trashing fires neither hook. Result observed
// 2026-07-18: a freshly cached homepage (cache age < 1 min) still
// listed a job that 410s. Flush on trash too, once per request
// (the cleanup trashes in batches), and drop the cached front
// page so the next visitor gets a clean list.
// ============================================================

add_action('trashed_post', 'tj360_speedfix_flush_on_trash');
function tj360_speedfix_flush_on_trash($post_id): void {
    static $done = false;
    if ($done) return;
    if (get_post_type($post_id) !== 'job_listing') return;
    if (!function_exists('tj360p_flush_caches')) return;
    $done = true;
    tj360p_flush_caches();
    do_action('litespeed_purge_url', home_url('/'));
    do_action('litespeed_purge_url', home_url('/jobs/'));
}
