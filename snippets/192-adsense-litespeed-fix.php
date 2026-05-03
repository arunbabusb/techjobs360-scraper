<?php
/**
 * Snippet #192: AdSense LiteSpeed Fix
 * LiteSpeed delays the AdSense script to type="litespeed/javascript" which means
 * ads never load on initial page view — only after first user interaction.
 * This excludes AdSense from LiteSpeed JS deferral so it loads immediately.
 */

// Tell LiteSpeed: do NOT delay the AdSense script
add_filter('litespeed_optm_js_defer_exc', function($list) {
    $list[] = 'pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';
    return $list;
}, 10, 1);

// Also exclude adsbygoogle.js from JS combine (keeps it separate and un-delayed)
add_filter('litespeed_optm_js_exc', function($list) {
    $list[] = 'pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';
    return $list;
}, 10, 1);
