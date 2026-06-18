<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the homepage "Fresher" and "Off-Campus" chips from stale keyword searches (search_keywords=React / =DevOps) to the correct job-category archives (job_listing_category=fresher / =off-campus). Front-page only; rewrites just those two hrefs, server-side.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The homepage (TJ360 Pro theme) shows experience-level chips
// labelled "Fresher" and "Off-Campus", but their links were left
// pointing at unrelated keyword searches that returned every job:
//
//     Fresher    -> /?search_keywords=React
//     Off-Campus -> /?search_keywords=DevOps
//
// The scraper now files every job under proper WP Job Manager
// job-categories ("fresher" / "off-campus"), and
// backfill_job_categories.py has populated the backlog, so those
// archives are full. This rewrites the two chip links on the front
// page so they deep-link to the right archive instead:
//
//     Fresher    -> /?job_listing_category=fresher
//     Off-Campus -> /?job_listing_category=off-campus
//
// Shipping it as a snippet (instead of hand-editing the theme) means a
// theme update can't silently revert it, and the rewrite happens
// server-side so Google indexes the corrected links.
//
// HOW TO DEPLOY (pick one)
//   - Code Snippets plugin: new PHP snippet, paste this whole file,
//     "Run everywhere", Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme: paste the code below into functions.php.
// Then PURGE the page cache (LiteSpeed / QUIC.cloud) so the cached
// homepage is regenerated with the corrected hrefs.
// ============================================================

// Stale chip href  =>  correct category-archive href. Keyed on the
// query-string fragment so it matches regardless of what path/host
// precedes it: "/?search_keywords=React",
// "https://www.techjobs360.com/?search_keywords=React", or a link with
// a trailing "&search_location=..." all rewrite cleanly.
const TJ360_CHIP_HREF_REWRITES = [
    'search_keywords=React'  => 'job_listing_category=fresher',
    'search_keywords=DevOps' => 'job_listing_category=off-campus',
];

/**
 * Buffer the front page so we can rewrite the chip hrefs in the final
 * HTML. Scoped to is_front_page() so no other request pays the cost,
 * and skipped for feeds/AJAX which never render these chips.
 */
function tj360_homepage_chips_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax() || !is_front_page()) {
        return;
    }
    ob_start('tj360_homepage_chips_rewrite');
}
add_action('template_redirect', 'tj360_homepage_chips_buffer_start');

/**
 * str_replace every stale chip href with its category-archive target.
 * Replaces ALL occurrences on purpose: the theme renders the chips in
 * both the desktop and mobile layouts, so both copies get fixed.
 */
function tj360_homepage_chips_rewrite($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    return str_replace(
        array_keys(TJ360_CHIP_HREF_REWRITES),
        array_values(TJ360_CHIP_HREF_REWRITES),
        $html
    );
}
