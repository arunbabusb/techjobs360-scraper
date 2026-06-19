<?php
/**
 * Plugin Name: TechJobs360 Homepage Chips Fix
 * Description: Repoints the scrambled homepage quick-filter chips (location / category / skill) AND the "Browse by Category" cards to their correct destinations. Chips were wired to an unrelated keyword search (e.g. "Bengaluru" ran a Python search); category cards used a query param WP Job Manager doesn't recognize (?job_category=) and pointed at slugs that don't exist in the real taxonomy. Rewrites ONLY the two homepage shortcodes' output (cache-friendly, no full-page output buffer).
 * Version: 3.1.0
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
// The "Browse by Category" cards further down have a worse bug: their
// links use ?job_category=, a query param WP Job Manager has never
// recognized (the real one is ?job_listing_category=), so every card
// silently returned the unfiltered "every job" page. On top of that,
// most cards point at slugs (software-dev, data-analytics, design,
// research, networking, fintech, healthtech, renewable-energy) that
// were never created as real "job-categories" terms, so they could
// never have shown a job. tj360_homepage_category_card_rewrites()
// repoints all 12 cards at real, populated terms (keeping each card's
// icon/color slot) and relabels the few whose name no longer matches;
// tj360_category_card_live_counts() fills each card's "N jobs" badge
// from the term's live post count so it never goes stale.
//
// HOW THIS RUNS (and why it is safe for the cache)
// The chips live inside the [tj360_search_hero] shortcode and the
// cards inside [tj360_categories]. We hook 'do_shortcode_tag' and
// rewrite ONLY those two shortcodes' rendered HTML — small fragments,
// no whole-page output buffer. That means it runs WITH LiteSpeed /
// QUIC.cloud page cache (the corrected HTML is cached on first render,
// zero overhead after) and never touches any other URL on the site.
//
// HOW TO DEPLOY
//   wp-admin -> Plugins -> Add New -> Upload Plugin -> pick the zip
//   -> Install Now -> Activate. Then LiteSpeed Cache -> Toolbox ->
//   Purge All so the homepage is regenerated with the corrected HTML.
//   (Also installable via apply_homepage_chips_fix.py / the matching
//   GitHub Action, but wp-admin upload is the reliable path.)
// ============================================================

// Stale chip URL (path + query)  =>  correct destination. Keyed on the
// path+query so it matches whether the theme renders the href relative
// or absolute, and so chips that need a different base path (category /
// region archives, which live at the site root) can drop "/jobs/".
// Applied with strtr(): one simultaneous pass, no ordering collisions.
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
// (or null if the label is already correct), correct label HTML].
// Every card keeps its existing icon/color slot; only the href and
// (where needed) the visible name change. Target slugs are real
// "job-categories" terms with live jobs, chosen as the closest match
// to each card's original (fictional or scrambled) slug.
function tj360_homepage_category_card_rewrites() {
    $cards = array(
        array('job_category=software-dev',      'job_listing_category=software-engineering',  'Software Dev',         'Software Engineering'),
        array('job_category=cloud-devops',       'job_listing_category=cloud-devops',           null,                   null),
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
 * Rewrite ONLY the two homepage shortcodes that render the chips and
 * the category cards. Surgical (small fragments, not the whole page)
 * and cache-friendly: the corrected HTML is what LiteSpeed caches, so
 * there is no per-request output buffer and no other URL is affected.
 */
function tj360_homepage_rewrite_shortcode($output, $tag, $attr) {
    static $targets = array('tj360_search_hero', 'tj360_categories');
    if (!in_array($tag, $targets, true) || !is_string($output) || $output === '') {
        return $output;
    }
    $rewrites = tj360_homepage_chip_rewrites() + tj360_homepage_category_card_rewrites();
    $output = strtr($output, $rewrites);
    return tj360_category_card_live_counts($output);
}
add_filter('do_shortcode_tag', 'tj360_homepage_rewrite_shortcode', 20, 3);

/**
 * Replace each category card's "Explore" / stale job count with the
 * live post count for the term its (already-corrected) href points to.
 * Each card anchor is matched as a self-contained unit bounded by its
 * own </a> (always present a few hundred chars in), so the match can
 * never run away across the document — and it only runs on the small
 * [tj360_categories] fragment, never the full page.
 */
function tj360_category_card_live_counts($html) {
    if (!function_exists('get_term_by') || strpos($html, 'tj-category-card') === false) {
        return $html;
    }
    return preg_replace_callback(
        '#<a\s+href="[^"]*\?job_listing_category=([a-z0-9-]+)"\s+class="tj-category-card"[^>]*>.*?</a>#s',
        function ($m) {
            $term = get_term_by('slug', $m[1], 'job_listing_category');
            $count = ($term && !is_wp_error($term)) ? (int) $term->count : 0;
            $label = $count > 0 ? number_format_i18n($count) . ' jobs' : 'Explore';
            return preg_replace(
                '#(<span class="tj-category-card__count">)[^<]*(</span>)#',
                '${1}' . $label . '${2}',
                $m[0]
            );
        },
        $html
    );
}
