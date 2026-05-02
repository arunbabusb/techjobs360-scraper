<?php
/**
 * Snippet #186: TJ360 Speed Optimisations v5
 * - Enables LiteSpeed JS delay, HTML minification, CSS/JS combine, guest opt
 * - Disables WordPress heartbeat on frontend
 * - Forces Ad Inserter JS to load from external file (AI_EXTERNAL_JS)
 * - Preloads LCP logo image
 * - Removes unused <head> links (shortlink, wlwmanifest, etc.)
 */

// 1. LiteSpeed settings (one-time)
add_action('init', function() {
    if (get_transient('tj360_speed_v5')) return;
    update_option('litespeed.conf.optm-html', 1);
    update_option('litespeed.conf.optm-js_defer', 1);
    update_option('litespeed.conf.optm-js_combine', 1);
    update_option('litespeed.conf.optm-css_combine', 1);
    update_option('litespeed.conf.media-lazy_iframe', 1);
    update_option('litespeed.conf.guest-optm', 1);
    update_option('litespeed.conf.optm-emoji_rm', 1);
    update_option('litespeed.conf.optm-noscript_rm', 1);
    set_transient('tj360_speed_v5', 1, YEAR_IN_SECONDS * 10);
}, 5);

// 2. Heartbeat — disable on frontend
add_action('init', function() {
    if (!is_admin() && !is_user_logged_in()) {
        wp_deregister_script('heartbeat');
    }
});
add_filter('heartbeat_settings', function($s) { $s['interval'] = 120; return $s; });

// 3. Ad Inserter external JS (moves 84KB inline → cacheable external file)
if (!defined('AI_EXTERNAL_JS')) define('AI_EXTERNAL_JS', true);

// 4. Preload LCP logo
add_action('wp_head', function() {
    $logo = get_theme_mod('neve_logo') ?: 'https://www.techjobs360.com/wp-content/uploads/2026/01/cropped-techjobs360-logo-1.jpg';
    echo '<link rel="preload" as="image" href="' . esc_url($logo) . '" fetchpriority="high">';
}, 3);

// 5. Remove jQuery Migrate
add_action('wp_default_scripts', function($scripts) {
    if (!is_admin() && isset($scripts->registered['jquery'])) {
        $scripts->registered['jquery']->deps = array_diff(
            $scripts->registered['jquery']->deps, ['jquery-migrate']
        );
    }
});

// 6. Remove unused head tags
remove_action('wp_head', 'wp_shortlink_wp_head', 10);
remove_action('wp_head', 'wlwmanifest_link');
remove_action('wp_head', 'rsd_link');
remove_action('wp_head', 'wp_generator');
