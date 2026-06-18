<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the scrambled homepage quick-filter chips (location / category / skill) to the correct destinations. Every chip's label was wired to an unrelated keyword search (e.g. "Bengaluru" ran a Python search); this rewrites each one on the front page, server-side.
 * Version: 2.1.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The homepage (TJ360 Pro theme) quick-filter chips were wired to a
// misaligned list of keyword searches: every chip's LABEL pointed at
// an unrelated ?search_keywords=... target. Clicking "Bengaluru" ran
// a Python search, "Hyderabad" ran Data Science, "Fresher" ran React,
// and so on. Observed live (label -> stale href -> correct target):
//
//   Bengaluru         /jobs/?search_keywords=Python            -> Bengaluru jobs
//   Hyderabad         /jobs/?search_keywords=Data+Science      -> Hyderabad jobs
//   Remote India      /jobs/?search_keywords=AI+ML             -> India region
//   Fresher Jobs      /jobs/?search_keywords=React             -> fresher category
//   Off-Campus        /jobs/?search_keywords=DevOps            -> off-campus category
//   Software Engineer /jobs/?search_keywords=Cloud             -> Software Engineer
//   Data Science      /jobs/?search_keywords=Renewable+Energy  -> Data Science
//   Internships       /jobs/?search_keywords=Cybersecurity     -> Internship
//
// The scraper files jobs under the fresher / off-campus categories
// (archives at /?job_listing_category=...) and the india region
// taxonomy (/?job_listing_region=india) is already live, so those
// deep-links work. City + skill chips keep the confirmed-working
// ?search_keywords= mechanism, pointed at a term that matches the
// label. Cities use "Bengaluru" / "Hyderabad"; the scraper normalises
// the legacy "Bangalore" spelling to "Bengaluru" (normalize_city_name
// in job_scraper.py) and backfill_location_bengaluru.py fixes the
// existing backlog, so the keyword search actually matches.
//
// The rewrite is front-page only and server-side (so Google indexes
// the corrected links). Shipping it as a snippet — rather than
// hand-editing the theme — means a theme update can't revert it.
//
// HOW TO DEPLOY (pick one)
//   - Code Snippets plugin: new PHP snippet, paste this whole file,
//     "Run everywhere", Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme: paste the code below into functions.php.
// Then PURGE the page cache (LiteSpeed / QUIC.cloud) so the cached
// homepage is regenerated with the corrected hrefs.
// ============================================================

// Stale chip URL (path + query)  =>  correct destination. Keyed on the
// path+query so it matches whether the theme renders the href relative
// ("/jobs/?search_keywords=Python") or absolute
// ("https://www.techjobs360.com/jobs/?search_keywords=Python"), and so
// chips that need a different base path (category / region archives,
// which live at the site root) can drop "/jobs/" cleanly.
//
// Applied with strtr(): one simultaneous pass that never re-scans text
// it just replaced, so there are no ordering collisions even though
// one chip's corrected target (...=Data+Science) equals another chip's
// stale target.
function tj360_homepage_chip_rewrites() {
    return array(
        '/jobs/?search_keywords=Python'           => '/jobs/?search_keywords=Bengaluru',
        '/jobs/?search_keywords=Data+Science'     => '/jobs/?search_keywords=Hyderabad',
        '/jobs/?search_keywords=AI+ML'            => '/?job_listing_region=india',
        '/jobs/?search_keywords=React'            => '/?job_listing_category=fresher',
        '/jobs/?search_keywords=DevOps'           => '/?job_listing_category=off-campus',
        '/jobs/?search_keywords=Cloud'            => '/jobs/?search_keywords=Software+Engineer',
        '/jobs/?search_keywords=Renewable+Energy' => '/jobs/?search_keywords=Data+Science',
        '/jobs/?search_keywords=Cybersecurity'    => '/jobs/?search_keywords=Internship',
    );
}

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
 * Rewrite every stale chip URL to its correct destination in one pass.
 */
function tj360_homepage_chips_rewrite($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    return strtr($html, tj360_homepage_chip_rewrites());
}
