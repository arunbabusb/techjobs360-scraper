<?php
/**
 * Plugin Name: TechJobs360 Location Filter for Job Search
 * Description: Adds an interactive "Location" dropdown to the WP Job Manager [jobs] search form, filtering results by the job_listing_region taxonomy (continent > country) that every scraped job already carries. Without this, region data was only reachable via static homepage links to taxonomy archives -- visitors searching/filtering on the jobs page itself had no way to narrow by location.
 * Version: 1.0.0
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
// the URL -- the actual job search page (the [jobs] shortcode's search form,
// CSS class "job_filters") has no location control at all, so visitors
// filtering by keyword/category there can't also narrow by region.
//
// This file adds that missing filter using WP Job Manager's documented
// extension points for custom search-form filters (see "Adding a salary
// filter to the job search form" in the WPJM developer docs, same pattern
// used here for a taxonomy instead of a meta range):
//   - job_manager_job_filters_search_jobs_end  -> render the <select>
//   - job_manager_get_listings                 -> add a tax_query clause
//   - job_manager_get_listings_custom_filter   -> show WPJM's "reset" link
//
// HOW TO DEPLOY (pick one), then PURGE the page cache:
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

define('TJ360_REGION_FILTER_FIELD', 'filter_by_region');
define('TJ360_REGION_TAXONOMY', 'job_listing_region');

/**
 * The submitted region slug, checked in every shape WP Job Manager's search
 * form can deliver it:
 *   - AJAX re-filter: the whole .job_filters form is jQuery-serialized into a
 *     single $_POST['form_data'] string (per the official salary-filter doc),
 *     so it has to be parse_str()'d to get our field back out.
 *   - Direct/deep-linked page load (e.g. a future /jobs/?filter_by_region=india
 *     link) or any other submission shape: read the field directly off
 *     $_REQUEST, which covers both $_GET and a plain (non form_data) $_POST.
 * Checking both rather than committing to one is deliberate: there is no live
 * WP install to test against here, and the two paths aren't mutually
 * exclusive in different WPJM versions/skins.
 */
function tj360_get_selected_region_slug() {
    if (!empty($_POST['form_data'])) {
        $form_data = array();
        parse_str((string) $_POST['form_data'], $form_data);
        if (!empty($form_data[TJ360_REGION_FILTER_FIELD])) {
            return sanitize_title(wp_unslash($form_data[TJ360_REGION_FILTER_FIELD]));
        }
    }
    if (!empty($_REQUEST[TJ360_REGION_FILTER_FIELD])) {
        return sanitize_title(wp_unslash($_REQUEST[TJ360_REGION_FILTER_FIELD]));
    }
    return '';
}

/**
 * Render the Location <select>, wrapped the same way WPJM wraps its built-in
 * filters (a "search_categories"-style div) so the theme's existing
 * .job_filters CSS lays it out consistently with the other fields.
 *
 * pad_counts rolls child (country) post counts up into their continent
 * parent's count, so a continent with zero *directly* tagged jobs still
 * shows up whenever any country nested under it has jobs -- otherwise
 * hide_empty would hide most continents, since classify_region() prefers the
 * most specific country match and only falls back to the continent itself.
 */
function tj360_render_region_filter() {
    if (!taxonomy_exists(TJ360_REGION_TAXONOMY)) {
        return;
    }
    $selected = tj360_get_selected_region_slug();
    ?>
    <div class="search_regions">
        <?php
        wp_dropdown_categories(array(
            'taxonomy'         => TJ360_REGION_TAXONOMY,
            'name'             => TJ360_REGION_FILTER_FIELD,
            'id'               => TJ360_REGION_FILTER_FIELD,
            'class'            => 'job-manager-filter',
            'show_option_all'  => __('All Locations', 'wp-job-manager'),
            'hide_empty'       => true,
            'pad_counts'       => true,
            'hierarchical'     => true,
            'value_field'      => 'slug',
            'selected'         => $selected,
            'orderby'          => 'name',
        ));
        ?>
    </div>
    <?php
}
add_action('job_manager_job_filters_search_jobs_end', 'tj360_render_region_filter');

/**
 * Narrow the listings query to the selected region. Matches the term AND its
 * children (term_id-based tax_query, not slug-based) so picking a continent
 * (e.g. "Asia") also surfaces jobs tagged with countries nested under it
 * (e.g. "India"), not just jobs tagged with the continent term itself.
 */
function tj360_filter_listings_by_region($query_args, $args) {
    $slug = tj360_get_selected_region_slug();
    if ($slug === '') {
        return $query_args;
    }
    $term = get_term_by('slug', $slug, TJ360_REGION_TAXONOMY);
    if (!$term || is_wp_error($term)) {
        return $query_args;
    }

    if (empty($query_args['tax_query'])) {
        $query_args['tax_query'] = array();
    }
    $query_args['tax_query'][] = array(
        'taxonomy'         => TJ360_REGION_TAXONOMY,
        'field'            => 'term_id',
        'terms'            => array($term->term_id),
        'include_children' => true,
    );
    if (count($query_args['tax_query']) > 1 && empty($query_args['tax_query']['relation'])) {
        $query_args['tax_query']['relation'] = 'AND';
    }

    add_filter('job_manager_get_listings_custom_filter', '__return_true');

    return $query_args;
}
add_filter('job_manager_get_listings', 'tj360_filter_listings_by_region', 10, 2);
