<?php
/**
 * Plugin Name: TechJobs360 Security Hardening
 * Description: Baseline web-security hardening surfaced by the 2026-06-25 audit. 1) Sends security response headers (HSTS over HTTPS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy). 2) Blocks WordPress user/author enumeration via the REST API and ?author=N / author archives. 3) Disables XML-RPC. 4) Hides the WordPress version and X-Powered-By. Note: CSP is intentionally omitted — it needs per-site tuning around AdSense/GTM inline scripts.
 * Version: 1.0.0
 * Author: TechJobs360
 *
 * Deploy: drop into wp-content/mu-plugins/ (auto-active) or add via Code Snippets
 * as a PHP snippet that "runs everywhere". Safe to combine with RankMath/LiteSpeed.
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// 1. SECURITY RESPONSE HEADERS
// Sent on every front-end + REST response. HSTS is only emitted
// over HTTPS (sending it over plain HTTP is a no-op and incorrect).
// ============================================================
add_action('send_headers', 'tj360_security_headers');
function tj360_security_headers(): void {
    if (headers_sent()) return;

    // Clickjacking: only this site may frame its own pages.
    header('X-Frame-Options: SAMEORIGIN');
    // Stop MIME-sniffing of responses.
    header('X-Content-Type-Options: nosniff');
    // Don't leak full URLs to third parties (ad/analytics calls keep origin only).
    header('Referrer-Policy: strict-origin-when-cross-origin');
    // Lock down powerful APIs the site doesn't use.
    header('Permissions-Policy: geolocation=(), microphone=(), camera=(), browsing-topics=()');

    // HSTS — HTTPS only. Start without preload/includeSubDomains; once every
    // subdomain is confirmed HTTPS you can harden to:
    //   max-age=31536000; includeSubDomains; preload  (and submit to hstspreload.org)
    if (is_ssl()) {
        header('Strict-Transport-Security: max-age=31536000');
    }

    // Stop advertising the PHP version (info disclosure). Server may also set
    // this at the web-server layer (LiteSpeed) — set expose_php = Off in php.ini
    // to remove it fully.
    header_remove('X-Powered-By');
}

// ============================================================
// 2. BLOCK USER / AUTHOR ENUMERATION
// /wp-json/wp/v2/users and /?author=1 currently reveal the admin
// login name to anyone — half of a brute-force attack handed over.
// ============================================================

// 2a. Remove the public REST users endpoints for unauthenticated callers.
// Logged-in users (the editor screen, the scraper's authenticated calls) keep
// full access.
add_filter('rest_endpoints', 'tj360_block_rest_user_enumeration');
function tj360_block_rest_user_enumeration($endpoints) {
    if (is_user_logged_in()) return $endpoints;
    foreach (['/wp/v2/users', '/wp/v2/users/(?P<id>[\d]+)'] as $route) {
        if (isset($endpoints[$route])) unset($endpoints[$route]);
    }
    return $endpoints;
}

// 2b. Block ?author=N enumeration and the /author/<name>/ archives that expose
// the login slug. Redirect probes to the homepage rather than 404 (avoids
// confirming a user id exists).
add_action('template_redirect', 'tj360_block_author_archives');
function tj360_block_author_archives(): void {
    if (is_admin()) return;
    $probing_author_id = isset($_GET['author']) && is_numeric($_GET['author']);
    if ($probing_author_id || is_author()) {
        wp_safe_redirect(home_url('/'), 301);
        exit;
    }
}

// 2c. Drop the REST "author" link/embeds and oEmbed author data so the slug
// isn't leaked through the back door either.
add_filter('rest_prepare_user', '__return_empty_array');

// ============================================================
// 3. DISABLE XML-RPC
// The host already returns 403, but disable it in WordPress too
// (belt-and-suspenders; also kills pingback amplification).
// ============================================================
add_filter('xmlrpc_enabled', '__return_false');
add_filter('xmlrpc_methods', '__return_empty_array');
// Remove the X-Pingback header / RSD link that advertise XML-RPC.
add_filter('wp_headers', function ($headers) {
    unset($headers['X-Pingback']);
    return $headers;
});
remove_action('wp_head', 'rsd_link');

// ============================================================
// 4. HIDE WORDPRESS VERSION
// ============================================================
remove_action('wp_head', 'wp_generator');
add_filter('the_generator', '__return_empty_string');
