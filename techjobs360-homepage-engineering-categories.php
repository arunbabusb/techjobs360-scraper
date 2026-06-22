<?php
/**
 * Plugin Name: TechJobs360 Homepage Engineering Categories
 * Description: Surfaces the core-engineering job categories (Mechanical, Electrical, Civil, Manufacturing, Hardware) in the homepage "Browse by Category" grid. The jobs are already published and filed under these job_listing_category terms, but the TJ360 Pro theme's curated category grid only lists the software/cloud/data roles, so the engineering archives had no entry point from the front page. This injects matching cards, with live job counts, linking to the working taxonomy archives.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The homepage "Browse by Category" grid (.tj-categories-grid, rendered by
// the TJ360 Pro theme) is a hardcoded, curated list of cards — Software Dev,
// Cloud & DevOps, Data Analytics, … — and never included the core-engineering
// categories. Meanwhile the scraper DOES file mechanical/electrical/civil/
// manufacturing/hardware jobs under the matching `job_listing_category` terms
// (Mechanical Engineering = 98 jobs, Electrical = 24, Manufacturing = 17,
// Hardware = 12, Civil = 11 at time of writing), and those archives work at
// /?job_listing_category=<slug>. They were just undiscoverable from the home
// page — which is what "core-engineering jobs on hold" actually meant.
//
// This snippet buffers the front page and injects one card per engineering
// category into the existing grid, styled to match the theme's markup, with
// the live term count pulled at render time (so it never goes stale) and any
// empty category skipped. Links point at the confirmed-working taxonomy
// archives, not the theme's internal ?job_category= search slugs.
//
// Shipping it as a snippet (rather than editing the theme) means a theme
// update can't revert it.
//
// HOW TO DEPLOY (pick one)
//   - Code Snippets plugin: new PHP snippet, paste this whole file (without
//     the opening <?php line if the editor adds its own), "Run everywhere",
//     Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme: paste the code below into functions.php.
// Then PURGE the page cache (LiteSpeed / QUIC.cloud) so the cached homepage
// is regenerated with the new cards.
// ============================================================

/**
 * The engineering categories to surface: [display name, taxonomy slug, accent].
 * Slugs match the live `job_listing_category` terms the scraper assigns
 * (ROLE_CATEGORY_LABELS in job_scraper.py).
 */
function tj360_engineering_categories() {
    return array(
        array('Mechanical Engineering',    'mechanical-engineering',    '#f59e0b'),
        array('Electrical Engineering',    'electrical-engineering',    '#ef4444'),
        array('Civil Engineering',         'civil-engineering',         '#0ea5e9'),
        array('Manufacturing Engineering', 'manufacturing-engineering', '#14b8a6'),
        array('Hardware Engineering',      'hardware-engineering',      '#8b5cf6'),
    );
}

/**
 * Build the HTML for one engineering category card, matching the theme's
 * .tj-category-card markup. Returns '' for a missing/empty category so we
 * never link to a zero-result archive.
 */
function tj360_engineering_category_card($name, $slug, $color) {
    $term = get_term_by('slug', $slug, 'job_listing_category');
    if (!$term || is_wp_error($term) || (int) $term->count < 1) {
        return '';
    }

    $url   = home_url('/?job_listing_category=' . $slug);
    $count = (int) $term->count;
    $label = $count . ' job' . ($count === 1 ? '' : 's');

    // Feather "tool"/wrench icon — reads as engineering, distinct from the
    // software/cloud/data icons already in the grid.
    $icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">'
          . '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94'
          . 'l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>';

    $arrow = '<svg class="tj-category-card__arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'
           . '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>';

    return '<a href="' . esc_url($url) . '" class="tj-category-card" style="--cat-color: ' . esc_attr($color) . '">'
         . '<div class="tj-category-card__icon">' . $icon . '</div>'
         . '<div class="tj-category-card__info">'
         . '<span class="tj-category-card__name">' . esc_html($name) . '</span>'
         . '<span class="tj-category-card__count">' . esc_html($label) . '</span>'
         . '</div>' . $arrow . '</a>';
}

/**
 * Buffer the front page so we can inject the engineering cards into the
 * category grid. Scoped to is_front_page(); skipped for admin/feeds/AJAX.
 */
function tj360_engineering_categories_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax() || !is_front_page()) {
        return;
    }
    ob_start('tj360_engineering_categories_inject');
}
add_action('template_redirect', 'tj360_engineering_categories_buffer_start');

/**
 * Inject the engineering cards immediately after the grid's opening tag.
 * No-ops if the grid isn't present or the cards are already there (so it is
 * safe even if the theme later adds them itself).
 */
function tj360_engineering_categories_inject($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    if (strpos($html, 'tj-categories-grid') === false) {
        return $html; // grid not on this render — nothing to do
    }
    if (strpos($html, 'job_listing_category=mechanical-engineering') !== false) {
        return $html; // already injected
    }

    $cards = '';
    foreach (tj360_engineering_categories() as $cat) {
        $cards .= tj360_engineering_category_card($cat[0], $cat[1], $cat[2]);
    }
    if ($cards === '') {
        return $html; // no engineering categories have jobs yet
    }

    // Insert right after the grid's opening <div ...>, prepending the cards.
    return preg_replace(
        '/(<div[^>]*class="[^"]*tj-categories-grid[^"]*"[^>]*>)/',
        '$1' . $cards,
        $html,
        1
    );
}
