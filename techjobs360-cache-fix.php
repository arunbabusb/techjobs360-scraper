<?php
/**
 * Plugin Name: TechJobs360 Cache Fix (Vary: User-Agent)
 * Description: Live requests show every distinct visitor User-Agent string gets its own full-page cache entry (curl with UA "A" -> miss then hit; curl with UA "B" against the same URL seconds later -> miss again), because the site sends a "Vary: User-Agent" response header. Per HTTP spec any cache must key on that header, so in the wild -- thousands of distinct browser/OS/version strings -- almost every real visitor causes a fresh, slow PHP+MySQL render instead of a cached hit, even though LiteSpeed page caching is otherwise working. This turns off LiteSpeed's "Cache Mobile" option (the documented source of that header) since the theme is fully responsive and does not serve separate mobile markup, and strips a stray Vary:User-Agent as a defensive fallback for any other source.
 * Version: 1.1.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// Live diagnostic (repeated curl requests against techjobs360.com with
// different desktop/mobile User-Agent strings): every new UA string gets an
// "x-litespeed-cache: miss" on first request and "hit" only on an exact
// repeat of that same string. LiteSpeed Cache's "Cache Mobile" setting adds
// "Vary: User-Agent" to every cached response when enabled; once that header
// is present any spec-compliant cache (the origin's own LSCache tier,
// QUIC.cloud's edge, and browsers) must store a separate copy per exact UA
// string. With a 20,000+ post job board that means most real visitors never
// get a cache hit at all -- effectively the entire page cache is bypassed.
// The theme (Astra + custom tj-hero/tj-* markup) renders identical HTML for
// mobile and desktop and relies on CSS media queries for layout, so there is
// no need for LiteSpeed to keep a separate mobile cache copy in the first
// place -- turning the setting off removes the Vary header at the source.
// ============================================================

// ── Step 1: turn off LiteSpeed's "Cache Mobile" option (adds Vary: User-Agent) ──
add_action('admin_init', 'tj360_disable_cache_mobile_vary');
add_action('init', 'tj360_disable_cache_mobile_vary');
function tj360_disable_cache_mobile_vary(): void {
    if (get_option('tj360_cache_mobile_disabled')) {
        return; // already handled -- idempotent, runs the write path once
    }

    $conf = get_option('litespeed-conf');
    if (is_array($conf) && !empty($conf['cache-mobile'])) {
        $conf['cache-mobile'] = 0;
        update_option('litespeed-conf', $conf);
        if (function_exists('do_action')) {
            do_action('litespeed_purge_all');
        }
    }

    update_option('tj360_cache_mobile_disabled', 1);
}

// ── Step 2: defensive strip -- if anything else on the stack (a different
// plugin, a device-detection snippet) adds a User-Agent token to Vary, drop
// just that token for guest page views so the cache key stays UA-independent
// either way; any other Vary token (e.g. Accept-Encoding) is left alone.
//
// Uses header_register_callback() instead of a WordPress action hook. LiteSpeed
// Cache builds its cached response (and the Vary header that goes with it)
// through its own PHP output-buffering layer, which finalizes and calls
// header() very late -- after normal hooks like send_headers have already
// run. header_register_callback() fires at the true last moment before PHP
// transmits headers to the client, so it sees (and can still overwrite)
// whatever the last writer set, regardless of which hook or buffer added it. ─
if (function_exists('header_register_callback')) {
    header_register_callback('tj360_strip_vary_user_agent');
}
function tj360_strip_vary_user_agent(): void {
    if (is_admin() || is_user_logged_in()) {
        return;
    }
    if (defined('DOING_AJAX') && DOING_AJAX) {
        return;
    }
    $kept = [];
    foreach (headers_list() as $header) {
        if (stripos($header, 'Vary:') !== 0) {
            continue;
        }
        $tokens = array_filter(array_map('trim', explode(',', substr($header, 5))));
        foreach ($tokens as $token) {
            if (strcasecmp($token, 'User-Agent') !== 0) {
                $kept[] = $token;
            }
        }
    }
    header_remove('Vary');
    if ($kept) {
        header('Vary: ' . implode(', ', array_unique($kept)));
    }
    // Diagnostic marker: confirms this file is actually loaded and this
    // callback ran, independent of whether the Vary strip above worked.
    header('X-TJ360-Cache-Fix: v1.1.0');
}
