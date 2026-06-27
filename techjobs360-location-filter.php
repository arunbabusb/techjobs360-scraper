<?php
/**
 * Plugin Name: TechJobs360 Location Filter for Job Search
 * Description: Adds a "Location" dropdown to the /jobs/ archive's search form, filtering results by the job_listing_region taxonomy (continent > country) that every scraped job already carries. Without this, region data was only reachable via static homepage links to taxonomy archives -- visitors searching on the jobs page itself had no way to narrow by location.
 * Version: 2.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// job_scraper.py's classify_region() + post_to_wp() already assign every job
// a job_listing_region term (continent or, more specifically, country), and
// ensure_region_hierarchy() nests countries under their continent for a
// two-level location menu. techjobs360-homepage-chips-fix.php links the
// homepage's static chips/cards to those taxonomy archives
// (/?job_listing_region=india), but that's only useful if you already know
// the URL -- the /jobs/ page's own search form has no location control, so
// visitors searching/filtering there can't also narrow by region.
//
// v1.0.0 targeted WP Job Manager's documented [jobs]-shortcode extension
// points (job_manager_job_filters_search_jobs_end / job_manager_get_listings).
// Confirmed live this isn't what /jobs/ actually runs: the page is a custom
// archive template with its own plain GET form (class "tj-archive-search",
// fields search_keywords + search_location) and its own ad-hoc query-var
// handling -- ?job_category=slug and ?job_type=slug filter results (proven:
// /jobs/?job_category=other-tech returns the category's own count instead of
// the unfiltered total), but the real taxonomy query var
// ?job_listing_region= does NOT filter /jobs/ at all (it only filters the
// dedicated taxonomy archive at /?job_listing_region=). So neither the WPJM
// hooks nor the native query var apply here -- the only thing that reaches
// this page's results is whatever its own query building code reads off
// $_GET, plus WordPress's pre_get_posts action, which every WP_Query
// (including a custom one built straight from $_GET, like job_category
// clearly is) still fires.
//
// v2.0.0 rewrites this to match that reality:
//   - render the <select> by buffering the page HTML and splicing it into the
//     real search form, right before its Search button (same technique as
//     techjobs360-location-sidebar.php / techjobs360-homepage-chips-fix.php)
//   - filter results via pre_get_posts on any job_listing query, merging our
//     tax_query clause in rather than replacing whatever the theme's own
//     job_category/job_type handling already set
//   - start that buffer from wp_head (priority 9000), not template_redirect:
//     confirmed live on this site's WPCode that "Run Everywhere" PHP
//     snippets run too late for template_redirect to still fire, but a
//     wp_head hook added during the same page load reliably still does.
//
// HOW TO DEPLOY (pick one), then PURGE the page cache:
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

define('TJ360_REGION_FILTER_FIELD', 'filter_by_region');
define('TJ360_REGION_TAXONOMY', 'job_listing_region');
define('TJ360_REGION_FILTER_ANCHOR', '<button type="submit">Search</button>');

function tj360_get_selected_region_slug() {
    if (!empty($_GET[TJ360_REGION_FILTER_FIELD])) {
        return sanitize_title(wp_unslash($_GET[TJ360_REGION_FILTER_FIELD]));
    }
    return '';
}

/**
 * Buffer front-end HTML so the <select> can be spliced into the real search
 * form. Scoped to GET front-end requests, same guard as the sidebar/nav-fix
 * snippets. wp_head (not template_redirect) is the hook proven to still fire
 * when WPCode runs a "Run Everywhere" PHP snippet on this site.
 */
function tj360_region_filter_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax()) {
        return;
    }
    if (defined('REST_REQUEST') && REST_REQUEST) {
        return;
    }
    if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'GET') {
        return;
    }
    ob_start('tj360_region_filter_inject_html');
}
add_action('wp_head', 'tj360_region_filter_buffer_start', 9000);

/**
 * Splice the <select> into the search form right before its Search button. A
 * cheap strpos() guards the (more expensive) render, so pages without this
 * exact form -- i.e. everything except /jobs/ -- pay almost nothing.
 */
function tj360_region_filter_inject_html($html) {
    if (!is_string($html) || $html === '' || strpos($html, TJ360_REGION_FILTER_ANCHOR) === false) {
        return $html;
    }
    $select = tj360_render_region_filter();
    if ($select === '') {
        return $html;
    }
    return str_replace(TJ360_REGION_FILTER_ANCHOR, $select . TJ360_REGION_FILTER_ANCHOR, $html);
}

/**
 * Build the Location <select>. pad_counts rolls child (country) post counts
 * up into their continent parent, so a continent with zero *directly* tagged
 * jobs still shows up whenever any country nested under it has jobs --
 * otherwise hide_empty would hide most continents, since classify_region()
 * prefers the most specific country match and only falls back to the
 * continent itself.
 */
function tj360_render_region_filter() {
    if (!taxonomy_exists(TJ360_REGION_TAXONOMY)) {
        return '';
    }
    return wp_dropdown_categories(array(
        'taxonomy'         => TJ360_REGION_TAXONOMY,
        'name'             => TJ360_REGION_FILTER_FIELD,
        'id'               => TJ360_REGION_FILTER_FIELD,
        'class'            => 'job-manager-filter',
        'show_option_all'  => __('All Locations', 'wp-job-manager'),
        'hide_empty'       => true,
        'pad_counts'       => true,
        'hierarchical'     => true,
        'value_field'      => 'slug',
        'selected'         => tj360_get_selected_region_slug(),
        'orderby'          => 'name',
        'echo'             => false,
    ));
}

/**
 * Narrow /jobs/'s own query to the selected region. Matches the term AND its
 * children (term_id-based tax_query, not slug-based) so picking a continent
 * (e.g. "Asia") also surfaces jobs tagged with countries nested under it
 * (e.g. "India"), not just jobs tagged with the continent term itself.
 *
 * Priority 20 (the theme's own job_category/job_type handling is presumably
 * default priority 10) so we merge our clause into whatever tax_query the
 * theme already built instead of racing it to overwrite the whole array.
 */
function tj360_filter_listings_by_region($query) {
    if (is_admin() || $query->get('post_type') !== 'job_listing') {
        return;
    }
    $slug = tj360_get_selected_region_slug();
    if ($slug === '') {
        return;
    }
    $term = get_term_by('slug', $slug, TJ360_REGION_TAXONOMY);
    if (!$term || is_wp_error($term)) {
        return;
    }

    $tax_query = $query->get('tax_query');
    if (!is_array($tax_query)) {
        $tax_query = array();
    }
    $tax_query[] = array(
        'taxonomy'         => TJ360_REGION_TAXONOMY,
        'field'            => 'term_id',
        'terms'            => array($term->term_id),
        'include_children' => true,
    );
    if (count($tax_query) > 1 && empty($tax_query['relation'])) {
        $tax_query['relation'] = 'AND';
    }
    $query->set('tax_query', $tax_query);
}
add_action('pre_get_posts', 'tj360_filter_listings_by_region', 20);
