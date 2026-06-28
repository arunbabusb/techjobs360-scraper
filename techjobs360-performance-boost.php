<?php
/**
 * Plugin Name: TechJobs360 Performance Boost
 * Description: Conservative front-end performance trims for the job board -- removes WordPress request/markup bloat that adds no value to a public job listing (emoji script, oEmbed/embed script, RSD/WLW/shortlink/generator <head> tags), throttles the admin-ajax Heartbeat to cut shared-hosting CPU load, and adds DNS-prefetch/preconnect hints for the font/CDN origins the theme already uses. No JS deferral, no asset combining, no cache changes -- nothing that reorders or removes scripts the theme depends on, so it is safe to activate without per-page testing. The big remaining win (server TTFB on a LiteSpeed cache hit) is a host-level concern this plugin intentionally does not touch.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// A re-check of the live homepage showed brotli compression already on
// (~105KB on the wire) and emoji scripts already absent, but the page still
// pulls ~22 render-affecting requests and TTFB sits near 3s on a LiteSpeed
// cache *hit* -- a sign the shared host is under CPU/process pressure rather
// than the page being heavy. This plugin only removes universally-safe
// WordPress overhead and lightens recurring server load (Heartbeat); it does
// NOT attempt asset combining/deferral (that belongs to the LiteSpeed Cache
// plugin's optimizer, which can reorder dependencies and break rendering if
// driven blindly from custom code) and does NOT touch caching or the theme.
// ============================================================

// ------------------------------------------------------------
// 1. Drop the emoji detection script + styles site-wide.
//    Standard, reversible; the same hooks the popular "Disable Emojis"
//    plugin uses. Saves an inline script, an external wp-emoji-release.min.js
//    request, and a DNS lookup to s.w.org on every page.
// ------------------------------------------------------------
add_action('init', function () {
    remove_action('wp_head', 'print_emoji_detection_script', 7);
    remove_action('admin_print_scripts', 'print_emoji_detection_script');
    remove_action('wp_print_styles', 'print_emoji_styles');
    remove_action('admin_print_styles', 'print_emoji_styles');
    remove_filter('the_content_feed', 'wp_staticize_emoji');
    remove_filter('comment_text_rss', 'wp_staticize_emoji');
    remove_filter('wp_mail', 'wp_staticize_emoji_for_email');

    // Stop the emoji DNS-prefetch hint WordPress injects for s.w.org.
    add_filter('emoji_svg_url', '__return_false');
});

// ------------------------------------------------------------
// 2. Remove the front-end oEmbed/embed plumbing.
//    A job board does not embed its own posts elsewhere, so wp-embed.min.js
//    and the oEmbed discovery <link>s are dead weight. (The homepage HTML
//    showed 3 embed references with no functional use.)
// ------------------------------------------------------------
add_action('init', function () {
    // wp-embed.min.js on the front end.
    add_action('wp_footer', function () {
        wp_dequeue_script('wp-embed');
    });
    // oEmbed discovery links + host JS in <head>.
    remove_action('wp_head', 'wp_oembed_add_discovery_links');
    remove_action('wp_head', 'wp_oembed_add_host_js');
}, 9);

// ------------------------------------------------------------
// 3. Strip non-functional <head> meta WordPress prints by default.
//    Tiny HTML savings, but also removes endpoints (RSD/WLW, shortlink)
//    that bots probe. None are needed by the site or its SEO plugin.
// ------------------------------------------------------------
add_action('init', function () {
    remove_action('wp_head', 'rsd_link');
    remove_action('wp_head', 'wlwmanifest_link');
    remove_action('wp_head', 'wp_shortlink_wp_head');
    remove_action('wp_head', 'wp_generator');
    remove_action('wp_head', 'feed_links_extra', 3);
});

// ------------------------------------------------------------
// 4. Throttle the Heartbeat API.
//    Heartbeat pings admin-ajax.php on a timer; on a contended shared host
//    that recurring PHP work competes with page rendering (a likely
//    contributor to the high TTFB). Disable it entirely on the front end,
//    and slow it to 60s in the dashboard -- autosave/post-locking still work,
//    just less chattily. Conservative: never fully disabled in wp-admin.
// ------------------------------------------------------------
add_action('init', function () {
    if (!is_admin()) {
        wp_deregister_script('heartbeat');
    }
}, 1);

add_filter('heartbeat_settings', function ($settings) {
    $settings['interval'] = 60; // seconds (WP clamps to 15-120)
    return $settings;
});

// ------------------------------------------------------------
// 5. Resource hints: preconnect/dns-prefetch for the origins the theme
//    already fetches from, so the browser can warm those connections
//    earlier. Purely additive (a hint the browser may ignore); cannot
//    break rendering. Adjust the list if the theme stops using an origin.
// ------------------------------------------------------------
add_filter('wp_resource_hints', function ($hints, $relation_type) {
    if ('preconnect' === $relation_type) {
        $hints[] = ['href' => 'https://fonts.gstatic.com', 'crossorigin'];
        $hints[] = 'https://fonts.googleapis.com';
    }
    if ('dns-prefetch' === $relation_type) {
        $hints[] = '//fonts.googleapis.com';
        $hints[] = '//fonts.gstatic.com';
    }
    return $hints;
}, 10, 2);

// ------------------------------------------------------------
// 6. Disable self-pingbacks (a job board linking within itself should not
//    notify itself, which spawns extra outbound HTTP on save).
// ------------------------------------------------------------
add_action('pre_ping', function (&$links) {
    $home = home_url();
    foreach ($links as $i => $link) {
        if (0 === strpos($link, $home)) {
            unset($links[$i]);
        }
    }
});
