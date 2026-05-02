<?php
/**
 * TJ360 Performance: preconnect hints, font-display, resource hints
 * Snippet ID: 166 (active on production)
 */
add_action('wp_head', 'tj360_resource_hints', 1);
function tj360_resource_hints() {
    $hints = array(
        'https://pagead2.googlesyndication.com',
        'https://www.googletagmanager.com',
        'https://www.google-analytics.com',
        'https://fonts.googleapis.com',
        'https://fonts.gstatic.com',
        'https://storage.ko-fi.com',
    );
    foreach ($hints as $url) {
        $crossorigin = (strpos($url, 'fonts.gstatic') !== false || strpos($url, 'googleapis') !== false) ? ' crossorigin' : '';
        echo '<link rel="preconnect" href="' . esc_url($url) . '"' . $crossorigin . '>' . "\n";
    }
    $dns = array('https://googlesyndication.com', 'https://googletagmanager.com');
    foreach ($dns as $url) {
        echo '<link rel="dns-prefetch" href="' . esc_url($url) . '">' . "\n";
    }
    echo '<style>@font-face{font-display:swap}</style>' . "\n";
}

remove_action('wp_head',             'print_emoji_detection_script', 7);
remove_action('wp_print_styles',     'print_emoji_styles');
remove_action('wp_head',             'wp_oembed_add_discovery_links');
remove_action('wp_head',             'wp_oembed_add_host_js');
remove_action('wp_head',             'rsd_link');
remove_action('wp_head',             'wlwmanifest_link');
remove_action('wp_head',             'wp_shortlink_wp_head');

add_filter('style_loader_src',  'tj360_remove_query_strings', 10, 2);
add_filter('script_loader_src', 'tj360_remove_query_strings', 10, 2);
function tj360_remove_query_strings($src, $handle) {
    if (strpos($src, site_url()) === false) return $src;
    return remove_query_arg('ver', $src);
}

add_filter('the_content', 'tj360_lazy_images');
function tj360_lazy_images($content) {
    if (is_admin()) return $content;
    return preg_replace('/<img(?![^>]*loading=)([^>]*?)>/', '<img loading="lazy"$1>', $content);
}
