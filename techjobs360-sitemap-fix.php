<?php
/**
 * Plugin Name: TechJobs360 Sitemap Fix
 * Description: Forces sitemap_index.xml and sitemap.xml to return proper XML — bypasses LiteSpeed/QUIC.cloud cache and fixes "Sitemap is HTML" error in Google Search Console.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// 1. INTERCEPT SITEMAP REQUESTS EARLY — before any cache serves HTML
// ============================================================
add_action('init', 'tj360_sitemap_intercept', 1);
function tj360_sitemap_intercept() {
    $request = $_SERVER['REQUEST_URI'] ?? '';

    // Strip query string for matching
    $path = strtok($request, '?');

    $is_sitemap = (
        preg_match('#/(sitemap_index|sitemap[\w\-]*|[a-z\-]+-sitemap)\.xml$#i', $path) ||
        strpos($path, 'sitemap') !== false && substr($path, -4) === '.xml'
    );

    if (!$is_sitemap) return;

    // Force correct XML content-type header — overrides any cached HTML header
    if (!headers_sent()) {
        header('Content-Type: application/xml; charset=UTF-8');
        header('X-Robots-Tag: noindex, follow');

        // Tell LiteSpeed Cache NOT to cache this response
        header('X-LiteSpeed-Cache-Control: no-cache');
        header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0');
        header('Pragma: no-cache');
    }
}

// ============================================================
// 2. FORCE XML CONTENT-TYPE ON RANK MATH SITEMAP OUTPUT
// ============================================================
add_filter('rank_math/sitemap/content_type', function() {
    return 'application/xml; charset=UTF-8';
});

// Also hook into send_headers to ensure it's set before output
add_action('send_headers', 'tj360_force_sitemap_xml_headers');
function tj360_force_sitemap_xml_headers() {
    if (!isset($_SERVER['REQUEST_URI'])) return;
    $path = strtok($_SERVER['REQUEST_URI'], '?');
    if (strpos($path, 'sitemap') !== false && substr($path, -4) === '.xml') {
        header('Content-Type: application/xml; charset=UTF-8');
        header('X-LiteSpeed-Cache-Control: no-cache');
        header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0');
    }
}

// ============================================================
// 3. EXCLUDE SITEMAPS FROM LITESPEED CACHE (via filter)
// ============================================================
add_filter('litespeed_is_forced_cacheable', 'tj360_sitemap_not_cacheable');
add_filter('litespeed_is_cacheable',        'tj360_sitemap_not_cacheable');
function tj360_sitemap_not_cacheable($cacheable) {
    if (!isset($_SERVER['REQUEST_URI'])) return $cacheable;
    $path = strtok($_SERVER['REQUEST_URI'], '?');
    if (strpos($path, 'sitemap') !== false && substr($path, -4) === '.xml') {
        return false;
    }
    return $cacheable;
}

// ============================================================
// 4. CLEAR LITESPEED CACHE FOR SITEMAPS ON JOB PUBLISH
// ============================================================
add_action('publish_job_listing', 'tj360_purge_sitemap_cache', 5);
add_action('publish_post',        'tj360_purge_sitemap_cache', 5);
function tj360_purge_sitemap_cache() {
    // LiteSpeed Cache purge
    if (class_exists('\LiteSpeed\Purge')) {
        \LiteSpeed\Purge::purge_url(home_url('/sitemap_index.xml'));
        \LiteSpeed\Purge::purge_url(home_url('/sitemap.xml'));
    }
    // QUIC.cloud / LiteSpeed via do_action
    if (function_exists('litespeed_purge_all')) {
        litespeed_purge_all();
    }
    // WP Super Cache
    if (function_exists('wp_cache_clear_cache')) {
        wp_cache_clear_cache();
    }
    // W3 Total Cache
    if (function_exists('w3tc_flush_all')) {
        w3tc_flush_all();
    }
    // WP Rocket
    if (function_exists('rocket_clean_domain')) {
        rocket_clean_domain();
    }
    // Rank Math sitemap cache clear
    if (class_exists('RankMath\Sitemap\Cache')) {
        \RankMath\Sitemap\Cache::invalidate();
    }
}

// ============================================================
// 5. ADD .HTACCESS RULES (runs once on activation)
// ============================================================
register_activation_hook(__FILE__, 'tj360_sitemap_add_htaccess');
function tj360_sitemap_add_htaccess() {
    $htaccess = get_home_path() . '.htaccess';
    if (!file_exists($htaccess) || !is_writable($htaccess)) return;

    $rules = '
# BEGIN TechJobs360 Sitemap Fix
<FilesMatch "sitemap.*\.xml$">
    Header set Content-Type "application/xml; charset=UTF-8"
    Header set Cache-Control "no-store, no-cache, must-revalidate, max-age=0"
    Header set X-LiteSpeed-Cache-Control "no-cache"
    Header unset ETag
</FilesMatch>
# END TechJobs360 Sitemap Fix
';

    $content = file_get_contents($htaccess);
    if (strpos($content, 'BEGIN TechJobs360 Sitemap Fix') === false) {
        // Insert before # BEGIN WordPress
        $content = str_replace('# BEGIN WordPress', $rules . "\n# BEGIN WordPress", $content);
        file_put_contents($htaccess, $content);
    }
}

// Remove htaccess rules on deactivation
register_deactivation_hook(__FILE__, 'tj360_sitemap_remove_htaccess');
function tj360_sitemap_remove_htaccess() {
    $htaccess = get_home_path() . '.htaccess';
    if (!file_exists($htaccess) || !is_writable($htaccess)) return;
    $content = file_get_contents($htaccess);
    $content = preg_replace('/\n?# BEGIN TechJobs360 Sitemap Fix.*?# END TechJobs360 Sitemap Fix\n?/s', '', $content);
    file_put_contents($htaccess, $content);
}

// ============================================================
// 6. ADMIN NOTICE — show status and test link
// ============================================================
add_action('admin_notices', 'tj360_sitemap_admin_notice');
function tj360_sitemap_admin_notice() {
    if (!current_user_can('manage_options')) return;
    $screen = get_current_screen();
    if (!in_array($screen->id ?? '', ['dashboard', 'plugins'])) return;

    $sitemap_url = home_url('/sitemap_index.xml');
    echo '<div class="notice notice-info">'
        . '<p><strong>TechJobs360 Sitemap Fix active.</strong> '
        . 'Test your sitemap: <a href="' . esc_url($sitemap_url) . '" target="_blank">' . esc_html($sitemap_url) . '</a> '
        . '— it must show raw XML (not HTML). '
        . 'Then re-submit in <a href="https://search.google.com/search-console/sitemaps" target="_blank">Google Search Console</a>.</p>'
        . '</div>';
}
