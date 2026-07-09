<?php
/**
 * Plugin Name: TechJobs360 Navigation & Category Routing Fix
 * Description: Repoints every scrambled/broken homepage navigation link (quick-filter chips, "Explore" category cards, and legacy category slugs) to the correct WP Job Manager taxonomy archive. Fixes e.g. "Remote India" running an "AI ML" keyword search, the Explore cards using the wrong ?job_category= query var, and links to merged/empty category slugs.
 * Version: 3.1.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The TJ360 Pro theme renders three kinds of broken links:
//
//  1) Quick-filter CHIPS wired to unrelated keyword searches:
//       "Remote India"      -> /jobs/?search_keywords=AI+ML       (!!)
//       "Fresher Jobs"      -> /jobs/?search_keywords=React
//       "Off-Campus"        -> /jobs/?search_keywords=DevOps
//       "Software Engineer" -> /jobs/?search_keywords=Cloud
//       "Data Science"      -> /jobs/?search_keywords=Renewable+Energy
//       "Hyderabad"         -> /jobs/?search_keywords=Data+Science
//       "Bengaluru"         -> /jobs/?search_keywords=Python
//       "Internships"       -> /jobs/?search_keywords=Cybersecurity
//
//  2) "Explore" cards using the WRONG query var ?job_category= (WP Job
//     Manager only understands ?job_listing_category=), so every one of
//     them silently shows ALL jobs instead of the category:
//       /jobs/?job_category=ai-ml, =cloud-devops, =mobile, =design, ...
//
//  3) Category links pointing at legacy/empty/merged slugs:
//       data-science-ai (14)  -> data-ai (2023)
//       full-stack (0)        -> full-stack-development (234)
//       mobile (0)            -> mobile-development (176)
//       cloud-devops (162)    -> devops-sre (829)   [consolidated]
//       product-design (16)   -> ui-ux-design (18)  [consolidated]
//
// Best practice for a job board is for category/location navigation to
// deep-link to the taxonomy ARCHIVE (/?job_listing_category=slug,
// /?job_listing_region=slug), not to approximate keyword searches. The
// proper long-term fix is in the theme template, but rewriting the hrefs
// server-side corrects them for both visitors AND Google's crawler without
// touching the theme (so a theme update can't revert it).
//
// HOW TO DEPLOY (pick one), then PURGE the page cache:
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

/**
 * Stale href (path + query, INCLUDING the closing double-quote so the match
 * is exact and can't partially hit a longer slug) => correct destination.
 *
 * Keying on the path+query+`"` matches whether the theme prints the href
 * relative ("/jobs/?...") or absolute ("https://.../jobs/?..."), because the
 * absolute URL ends with the same path+query+quote. The trailing quote also
 * stops "...=mobile\"" from corrupting "...=mobile-development\"".
 */
function tj360_nav_rewrites() {
    return array(
        // --- 1) Quick-filter chips wired to the wrong keyword search ---
        '/jobs/?search_keywords=AI+ML"'            => '/jobs/?tjf_region=india"',
        '/jobs/?search_keywords=React"'            => '/jobs/?search_category=fresher&tjf_cat=fresher"',
        '/jobs/?search_keywords=DevOps"'           => '/jobs/?search_category=off-campus&tjf_cat=off-campus"',
        '/jobs/?search_keywords=Cloud"'            => '/jobs/?search_category=software-engineering&tjf_cat=software-engineering"',
        '/jobs/?search_keywords=Renewable+Energy"' => '/jobs/?search_category=data-ai&tjf_cat=data-ai"',
        '/jobs/?search_keywords=Python"'           => '/jobs/?search_keywords=Bengaluru"',
        '/jobs/?search_keywords=Data+Science"'     => '/jobs/?search_keywords=Hyderabad"',
        '/jobs/?search_keywords=Cybersecurity"'    => '/jobs/?search_keywords=Internship"',

        // --- 2) "Explore" cards: wrong ?job_category= var + bad slugs ---
        '/jobs/?job_category=software-dev"'     => '/jobs/?search_category=software-engineering&tjf_cat=software-engineering"',
        '/jobs/?job_category=cloud-devops"'     => '/jobs/?search_category=devops-sre&tjf_cat=devops-sre"',
        '/jobs/?job_category=data-analytics"'   => '/jobs/?search_category=data-ai&tjf_cat=data-ai"',
        '/jobs/?job_category=ai-ml"'            => '/jobs/?tjf_region=india"',
        '/jobs/?job_category=cybersecurity"'    => '/jobs/?search_category=cybersecurity&tjf_cat=cybersecurity"',
        '/jobs/?job_category=mobile"'           => '/jobs/?search_category=mobile-development&tjf_cat=mobile-development"',
        '/jobs/?job_category=design"'           => '/jobs/?search_category=ui-ux-design&tjf_cat=ui-ux-design"',
        '/jobs/?job_category=renewable-energy"' => '/jobs/?search_category=data-ai&tjf_cat=data-ai"',
        '/jobs/?job_category=research"'         => '/jobs/?search_category=other-tech&tjf_cat=other-tech"',
        '/jobs/?job_category=networking"'       => '/jobs/?search_category=devops-sre&tjf_cat=devops-sre"',
        '/jobs/?job_category=fintech"'          => '/jobs/?search_keywords=Fintech"',
        '/jobs/?job_category=healthtech"'       => '/jobs/?search_keywords=Healthtech"',

        // --- 3) Legacy / merged / empty category slugs -> canonical ---
        '?job_listing_category=data-science-ai"' => '/jobs/?search_category=data-ai&tjf_cat=data-ai"',
        '?job_listing_category=full-stack"'      => '/jobs/?search_category=full-stack-development&tjf_cat=full-stack-development"',
        '?job_listing_category=mobile"'          => '/jobs/?search_category=mobile-development&tjf_cat=mobile-development"',
        '?job_listing_category=cloud-devops"'    => '/jobs/?search_category=devops-sre&tjf_cat=devops-sre"',
        '?job_listing_category=product-design"'  => '/jobs/?search_category=ui-ux-design&tjf_cat=ui-ux-design"',
    );
}

/**
 * Buffer front-end HTML so chip/card hrefs can be corrected in the final
 * markup. Scoped to GET front-end requests (skips admin / feeds / AJAX /
 * REST). The cost is a single strtr() pass over the page, run before the
 * page cache stores it.
 */
function tj360_nav_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax()) {
        return;
    }
    if (defined('REST_REQUEST') && REST_REQUEST) {
        return;
    }
    if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'GET') {
        return;
    }
    ob_start('tj360_nav_rewrite_html');
}
add_action('template_redirect', 'tj360_nav_buffer_start', 1);

/**
 * Rewrite every stale nav URL to its correct destination in one pass.
 * strtr() replaces the longest keys first and never re-scans replaced text,
 * so there are no ordering collisions.
 */
function tj360_nav_rewrite_html($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    return strtr($html, tj360_nav_rewrites());
}
