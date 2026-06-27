<?php
/**
 * Plugin Name: TechJobs360 Location Sidebar for /jobs/
 * Description: Adds a "Location" section (continent > country) to the /jobs/ archive page's existing sidebar, deep-linking each term to its job_listing_region taxonomy archive. Every scraped job already carries a region term; this just makes that data browsable from the jobs page itself instead of only reachable via static homepage links.
 * Version: 2.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// The /jobs/ page's sidebar (CSS class "tj-sidebar") already lists
// "Category" and "Job Type" sections, each linking to /jobs/?job_category=...
// or /jobs/?job_type=... so the [jobs] shortcode's own results get filtered.
// There is no equivalent for job_listing_region (continent/country) --
// techjobs360-location-filter.php added a <select> to actually filter the
// /jobs/ results by region, and techjobs360-homepage-chips-fix.php links the
// homepage's static chips to region taxonomy archives, but visitors browsing
// the /jobs/ sidebar itself have no way to discover those archive URLs.
//
// Unlike Category/Job Type (which filter the [jobs] shortcode's own results
// in place), a job_listing_region term doesn't have a query var WPJM's
// shortcode understands for in-place filtering -- the working, confirmed
// destination for a region is its own taxonomy archive page
// (/?job_listing_region=slug), the same URLs techjobs360-homepage-chips-fix.php
// already deep-links to. So this section is a plain nav list to those
// archives, not another in-page filter.
//
// Implementation mirrors techjobs360-homepage-chips-fix.php: buffer the
// rendered front-end HTML and splice the new section in right before the
// sidebar's closing </aside>, matched on the literal markup the theme
// outputs after its last "Job Type" link. If the theme markup ever changes
// enough that this anchor no longer matches, the splice is a no-op (the
// page renders exactly as before) rather than breaking anything.
//
// v1.1.0: the buffer used to start on template_redirect (priority 1), which
// is too early to survive on this site's snippet manager (WPCode) -- when a
// PHP snippet is set to run on every page load, template_redirect has
// already fired by the time the snippet's top-level code executes, so the
// add_action() call registering the buffer was a permanent no-op and
// ob_start() never ran. Confirmed live: the wp_head-hooked CSS below was
// rendering fine while the body splice silently never fired. Fix: start the
// buffer from wp_head instead (priority 9000, just before the CSS at 9999),
// the one hook empirically proven to still fire when this file loads.
//
// v2.0.0: an interim rewrite hooked job_manager_job_filters_end instead of
// buffering, on the assumption /jobs/ renders WP Job Manager's [jobs]
// shortcode filters markup. It doesn't -- confirmed live (see
// techjobs360-location-filter.php v2.0.0's notes) /jobs/ is a custom archive
// template with its own plain GET search form, not the WPJM shortcode, so
// job_manager_job_filters_end never fires there and that hook would have been
// a silent no-op exactly like the original template_redirect bug. Reverted to
// the proven wp_head-buffer + literal-anchor-splice technique below, kept in
// sync with techjobs360-location-filter.php v2.0.0's same approach.
//
// HOW TO DEPLOY (pick one), then PURGE the page cache:
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

define('TJ360_LOC_SIDEBAR_TAXONOMY', 'job_listing_region');
define('TJ360_LOC_SIDEBAR_ANCHOR', '</a></aside><div class="tj-jobs-main">');

/**
 * Buffer front-end HTML so the Location section can be spliced into the
 * final markup. Scoped to GET front-end requests (skips admin / feeds /
 * AJAX / REST), same guard as techjobs360-homepage-chips-fix.php. wp_head
 * (not template_redirect) is the hook proven to still fire when WPCode runs
 * a "Run Everywhere" PHP snippet on this site.
 */
function tj360_loc_sidebar_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax()) {
        return;
    }
    if (defined('REST_REQUEST') && REST_REQUEST) {
        return;
    }
    if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'GET') {
        return;
    }
    ob_start('tj360_loc_sidebar_inject_html');
}
add_action('wp_head', 'tj360_loc_sidebar_buffer_start', 9000);

/**
 * Splice the Location section into the sidebar. A cheap strpos() guards the
 * (more expensive) term lookup, so pages that don't have the sidebar markup
 * at all -- i.e. every page except /jobs/ -- pay almost nothing.
 */
function tj360_loc_sidebar_inject_html($html) {
    if (!is_string($html) || $html === '' || strpos($html, TJ360_LOC_SIDEBAR_ANCHOR) === false) {
        return $html;
    }
    $links = tj360_loc_sidebar_render_links();
    if ($links === '') {
        return $html;
    }
    $replacement = '</a><h3>Location</h3>' . $links . '</aside><div class="tj-jobs-main">';
    return str_replace(TJ360_LOC_SIDEBAR_ANCHOR, $replacement, $html);
}

/**
 * Build the continent > country link list. pad_counts rolls each country's
 * post count up into its continent parent, so a continent with zero
 * *directly* tagged jobs (the common case -- classify_region() prefers the
 * most specific country match) still appears whenever any country nested
 * under it has jobs; without pad_counts, hide_empty would drop most
 * continents from the list entirely. Same rationale as the pad_counts use in
 * techjobs360-location-filter.php's wp_dropdown_categories() call.
 */
function tj360_loc_sidebar_render_links() {
    if (!taxonomy_exists(TJ360_LOC_SIDEBAR_TAXONOMY)) {
        return '';
    }

    $continents = get_terms(array(
        'taxonomy'   => TJ360_LOC_SIDEBAR_TAXONOMY,
        'parent'     => 0,
        'hide_empty' => true,
        'pad_counts' => true,
        'orderby'    => 'count',
        'order'      => 'DESC',
    ));
    if (is_wp_error($continents) || empty($continents)) {
        return '';
    }

    $home = home_url('/');
    $out  = '';
    foreach ($continents as $continent) {
        $out .= tj360_loc_sidebar_link($home, $continent, false);

        $countries = get_terms(array(
            'taxonomy'   => TJ360_LOC_SIDEBAR_TAXONOMY,
            'parent'     => $continent->term_id,
            'hide_empty' => true,
            'orderby'    => 'count',
            'order'      => 'DESC',
        ));
        if (is_wp_error($countries)) {
            continue;
        }
        foreach ($countries as $country) {
            $out .= tj360_loc_sidebar_link($home, $country, true);
        }
    }
    return $out;
}

function tj360_loc_sidebar_link($home, $term, $is_child) {
    $href  = esc_url(add_query_arg(TJ360_LOC_SIDEBAR_TAXONOMY, $term->slug, $home));
    $class = $is_child ? 'tj-loc-sub' : '';
    return sprintf(
        '<a href="%s" class="%s">%s <span class="count">%s</span></a>',
        $href,
        esc_attr($class),
        esc_html($term->name),
        esc_html(number_format_i18n($term->count))
    );
}

/**
 * Indent the nested country links so the continent > country hierarchy reads
 * clearly inside the otherwise-flat .tj-sidebar list, without touching the
 * theme's stylesheet. Printed late (priority 9999) so it wins the cascade,
 * same pattern as techjobs360-ad-revenue-fix.php's wp_head CSS injection.
 */
function tj360_loc_sidebar_css() {
    ?>
    <style id="tj360-loc-sidebar-css">
        .tj-sidebar a.tj-loc-sub { padding-left: 28px; font-size: 0.92em; }
    </style>
    <?php
}
add_action('wp_head', 'tj360_loc_sidebar_css', 9999);
