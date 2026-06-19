<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the scrambled homepage quick-filter chips (location / category / skill) AND the "Browse by Category" cards to their correct destinations, server-side. Chips were wired to an unrelated keyword search (e.g. "Bengaluru" ran a Python search); category cards used a query param WP Job Manager doesn't recognize (?job_category=) and pointed at slugs that don't exist in the real taxonomy at all.
 * Version: 3.0.0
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
// The "Browse by Category" cards further down the homepage have a
// worse bug: their links use ?job_category=, a query param WP Job
// Manager has never recognized (the real one is ?job_listing_category=),
// so EVERY card silently returns the unfiltered "every job" page. On
// top of that, most cards point at slugs (software-dev, data-analytics,
// design, research, networking, fintech, healthtech, renewable-energy)
// that were never created as real "job-categories" terms — the scraper
// only ever files jobs under the terms in ROLE_CATEGORY_LABELS / the
// fresher+off-campus pair (job_scraper.py), so those slugs could never
// have shown a job no matter how the link was fixed. tj360_homepage_
// category_card_rewrites() repoints all 12 cards at real, populated
// terms (keeping each card's existing icon/color slot) and relabels the
// few whose card name no longer matches; tj360_category_card_live_counts()
// then fills in each card's "N jobs" badge from the term's live post
// count so it never goes stale as the scraper adds jobs.
//
// HOW TO DEPLOY
//   Run `python3 apply_homepage_chips_fix.py` (or the "Apply Homepage
//   Chips & Category Card Fix" GitHub Action) to install this file as
//   an active WordPress plugin via the REST API — no manual Code
//   Snippets / wp-admin paste needed. It uses the same WP_URL /
//   WP_USERNAME / WP_APP_PASSWORD credentials as the scraper.
//   (Manual alternative: paste into Code Snippets, "Run everywhere",
//   Activate — or drop this file in wp-content/mu-plugins/.)
// Either way, PURGE the page cache (LiteSpeed / QUIC.cloud) afterward
// so the cached homepage is regenerated with the corrected hrefs.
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

// Each "Browse by Category" card => [stale href path+query, correct
// href path+query, stale <span class="tj-category-card__name">...</span>
// HTML (or null if the label is already correct), correct label HTML].
// Keyed by the card's position so every card keeps its existing
// icon/color slot; only the href and (where needed) the visible name
// change. Target slugs are real "job-categories" terms with live jobs
// (counts as of this fix: software-engineering 554, data-ai 365,
// backend-development 245, full-stack-development 32, cloud-devops 29,
// frontend-development 28, devops-sre 24, data-engineering 22,
// product-design 18, mobile-development 16, data-science-ai 15,
// security-compliance 11) — chosen as the closest real match to each
// card's original (fictional or scrambled) slug.
function tj360_homepage_category_card_rewrites() {
    $cards = array(
        array('job_category=software-dev',      'job_listing_category=software-engineering',  'Software Dev',        'Software Engineering'),
        array('job_category=cloud-devops',       'job_listing_category=cloud-devops',           null,                  null),
        array('job_category=data-analytics',     'job_listing_category=data-ai',                'Data &amp; Analytics', 'Data &amp; AI'),
        array('job_category=ai-ml',               'job_listing_category=data-science-ai',        'Remote India',         'Data Science &amp; AI'),
        array('job_category=cybersecurity',       'job_listing_category=security-compliance',    'Internships',          'Security &amp; Compliance'),
        array('job_category=mobile',              'job_listing_category=mobile-development',     'Mobile Dev',           'Mobile Development'),
        array('job_category=design',              'job_listing_category=product-design',         'UI/UX Design',         'Product &amp; Design'),
        array('job_category=renewable-energy',    'job_listing_category=devops-sre',             'Data Science',         'DevOps &amp; SRE'),
        array('job_category=research',            'job_listing_category=backend-development',    'R&amp;D',              'Backend Development'),
        array('job_category=networking',          'job_listing_category=data-engineering',       'Networking',           'Data Engineering'),
        array('job_category=fintech',              'job_listing_category=frontend-development',   'FinTech',              'Frontend Development'),
        array('job_category=healthtech',           'job_listing_category=full-stack-development', 'HealthTech',           'Full Stack Development'),
    );

    $rewrites = array();
    foreach ($cards as list($stale_query, $fixed_query, $stale_name, $fixed_name)) {
        $rewrites["/jobs/?{$stale_query}"] = "/?{$fixed_query}";
        if ($stale_name !== null) {
            $rewrites["<span class=\"tj-category-card__name\">{$stale_name}</span>"] =
                "<span class=\"tj-category-card__name\">{$fixed_name}</span>";
        }
    }
    return $rewrites;
}

/**
 * Buffer the front page so we can rewrite the chip/card hrefs in the
 * final HTML. Scoped to is_front_page() so no other request pays the
 * cost, and skipped for feeds/AJAX which never render these elements.
 */
function tj360_homepage_chips_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax() || !is_front_page()) {
        return;
    }
    ob_start('tj360_homepage_chips_rewrite');
}
add_action('template_redirect', 'tj360_homepage_chips_buffer_start');

/**
 * Rewrite every stale chip/category-card URL (and the card labels that
 * no longer match their corrected target) in one pass, then fill in
 * each category card's "N jobs" badge from the term's live post count.
 */
function tj360_homepage_chips_rewrite($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    $rewrites = tj360_homepage_chip_rewrites() + tj360_homepage_category_card_rewrites();
    $html = strtr($html, $rewrites);
    return tj360_category_card_live_counts($html);
}

/**
 * Replace each category card's "Explore" / stale job count with the
 * live post count for the term its (already-corrected) href now points
 * to, so the badge never drifts out of sync as the scraper adds jobs.
 * Only touches .tj-category-card anchors — the "Jobs by Role" nav menu
 * also links via ?job_listing_category= but has no count badge to fill.
 */
function tj360_category_card_live_counts($html) {
    if (!function_exists('get_term_by') || strpos($html, 'tj-category-card') === false) {
        return $html;
    }
    return preg_replace_callback(
        '/(<a\s+href="[^"]*\?job_listing_category=([a-z0-9-]+)"\s+class="tj-category-card"[^>]*>.*?<span class="tj-category-card__count">)[^<]*(<\/span>)/s',
        function ($m) {
            $term = get_term_by('slug', $m[2], 'job_listing_category');
            $count = ($term && !is_wp_error($term)) ? (int) $term->count : 0;
            $label = $count > 0 ? number_format_i18n($count) . ' jobs' : 'Explore';
            return $m[1] . $label . $m[3];
        },
        $html
    );
}
