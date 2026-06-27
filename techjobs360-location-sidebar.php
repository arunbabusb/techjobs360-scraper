<?php
/**
 * Plugin Name: TechJobs360 Location Sidebar for /jobs/
 * Description: Replaces the /jobs/ archive's sidebar (Category, Job Type, and a new Location section) with a faceted version, naukri.com-style: every link carries forward all other currently-active filters instead of resetting them, and every count reflects the intersection with those filters rather than the site-wide total.
 * Version: 3.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS
// /jobs/ already filters correctly when query vars are combined in the URL
// directly -- confirmed live: ?job_category=project-management&filter_by_region=india
// returns exactly the intersection (188 jobs), because techjobs360-location-filter.php's
// pre_get_posts hook merges its tax_query clause into whatever query the theme's
// custom archive template already built from job_category/job_type.
//
// What was missing is in the sidebar markup itself, not the query: the theme's
// own Category and Job Type links are built from a clean /jobs/ base URL, so
// clicking "Project Management" while filter_by_region=india is active drops
// the India filter entirely (confirmed live: the href is a bare
// ?job_category=project-management, no filter_by_region). And every count next
// to a Category/Job Type link is the *site-wide* count for that term, not the
// count within whatever filters are already active -- so the same "1982" next
// to "Other Tech" shows up whether or not a region filter is selected, which is
// misleading once that filter narrows the results to 2,767.
//
// v3.0.0 throws out the old "splice one new section before </aside>" approach
// (that's still fine for the *location filter dropdown* in
// techjobs360-location-filter.php's search form, but not enough here) and
// instead regenerates the entire <aside class="tj-sidebar">...</aside> block:
//   - Category, Job Type, and Location (continent > country) all built the
//     same way, every link is the *current* $_GET with just that one facet
//     swapped, so picking India then Project Management actually combines
//     instead of replacing.
//   - every count is computed via a WP_Query tax_query that ANDs together
//     whatever's already selected in the *other* two facets, so a count next
//     to "Project Management" while India is active means "India AND Project
//     Management", matching what naukri.com-style sub-filters do.
//   - counts are cached 5 minutes via transients (~45 scoped count queries per
//     uncached page load -- one per Category/Job Type/Region term -- would be
//     wasteful to repeat on every request).
//
// Still uses the wp_head-buffer + literal-anchor-splice technique proven in
// techjobs360-location-filter.php v2.0.0 (template_redirect never fires in
// time for this site's WPCode "Run Everywhere" snippets; wp_head priority
// 9000 does).
//
// HOW TO DEPLOY (pick one), then PURGE the page cache (including LiteSpeed
// Cache specifically -- it has its own "Purge All" separate from any
// WPCode/browser cache):
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

define('TJ360_SIDEBAR_START_ANCHOR', '<aside class="tj-sidebar">');
define('TJ360_SIDEBAR_END_ANCHOR', '</aside><div class="tj-jobs-main">');

/** query var => taxonomy slug for every facet shown in the sidebar. */
function tj360_sidebar_facets() {
    return array(
        'job_category'     => 'job_listing_category',
        'job_type'          => 'job_listing_type',
        'filter_by_region'  => 'job_listing_region',
    );
}

function tj360_sidebar_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax()) {
        return;
    }
    if (defined('REST_REQUEST') && REST_REQUEST) {
        return;
    }
    if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'GET') {
        return;
    }
    ob_start('tj360_sidebar_inject_html');
}
add_action('wp_head', 'tj360_sidebar_buffer_start', 9000);

/**
 * Replace the theme's whole sidebar block with the faceted version. Cheap
 * strpos() guards on both anchors so pages without this exact markup --
 * i.e. everything except /jobs/ -- pay almost nothing.
 */
function tj360_sidebar_inject_html($html) {
    if (!is_string($html) || $html === '') {
        return $html;
    }
    $start = strpos($html, TJ360_SIDEBAR_START_ANCHOR);
    if ($start === false) {
        return $html;
    }
    $end = strpos($html, TJ360_SIDEBAR_END_ANCHOR, $start);
    if ($end === false) {
        return $html;
    }

    $body = tj360_sidebar_render_body();
    if ($body === '') {
        return $html;
    }

    $before = substr($html, 0, $start);
    $after  = substr($html, $end + strlen(TJ360_SIDEBAR_END_ANCHOR));
    return $before . TJ360_SIDEBAR_START_ANCHOR . $body . TJ360_SIDEBAR_END_ANCHOR . $after;
}

/** Current facet selections read from $_GET, slug-sanitized. */
function tj360_sidebar_active_filters() {
    $active = array();
    foreach (tj360_sidebar_facets() as $qv => $tax) {
        $active[$qv] = !empty($_GET[$qv]) ? sanitize_title(wp_unslash($_GET[$qv])) : '';
    }
    return $active;
}

/**
 * Build a link URL: current $_GET (so search_keywords/search_location and the
 * other two facets survive) with just $qv set to $slug (or removed if $slug
 * is ''). Pagination is dropped since the result set is changing.
 */
function tj360_sidebar_facet_url($qv, $slug) {
    $args = array();
    foreach ($_GET as $key => $value) {
        if ($key === 'paged') {
            continue;
        }
        $args[sanitize_key($key)] = sanitize_text_field(wp_unslash($value));
    }
    if ($slug === '') {
        unset($args[$qv]);
    } else {
        $args[$qv] = $slug;
    }
    $base = home_url('/jobs/');
    $url  = empty($args) ? $base : add_query_arg($args, $base);
    return esc_url($url);
}

/**
 * Count job_listing posts matching $slug (or all, if '') in $qv's taxonomy,
 * ANDed with whatever's currently selected in the *other* facets. This is
 * what makes counts reflect the intersection instead of the site-wide total.
 * include_children covers the continent roll-up case (counting "Asia" also
 * counts jobs tagged with countries nested under it).
 */
function tj360_sidebar_facet_count($qv, $tax, $slug, $active) {
    $tax_query = array();
    foreach (tj360_sidebar_facets() as $other_qv => $other_tax) {
        if ($other_qv === $qv) {
            if ($slug !== '') {
                $tax_query[] = array(
                    'taxonomy'         => $tax,
                    'field'            => 'slug',
                    'terms'            => array($slug),
                    'include_children' => true,
                );
            }
            continue;
        }
        if (!empty($active[$other_qv])) {
            $tax_query[] = array(
                'taxonomy'         => $other_tax,
                'field'            => 'slug',
                'terms'            => array($active[$other_qv]),
                'include_children' => true,
            );
        }
    }
    if (count($tax_query) > 1) {
        $tax_query['relation'] = 'AND';
    }

    $cache_key = 'tj360_fc_' . md5($qv . '|' . $slug . '|' . wp_json_encode($active));
    $cached = get_transient($cache_key);
    if ($cached !== false) {
        return (int) $cached;
    }

    $query = new WP_Query(array(
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => 1,
        'fields'         => 'ids',
        'no_found_rows'  => false,
        'tax_query'      => $tax_query,
    ));
    $count = (int) $query->found_posts;
    set_transient($cache_key, $count, 5 * MINUTE_IN_SECONDS);
    return $count;
}

function tj360_sidebar_render_link($url, $is_active, $label, $count) {
    return sprintf(
        '<a href="%s" class="%s">%s <span class="count">%s</span></a>',
        $url,
        $is_active ? 'active' : '',
        esc_html($label),
        esc_html(number_format_i18n($count))
    );
}

/** Flat facet section (Category or Job Type): one "All ..." link plus one per term, hidden if its scoped count is 0. */
function tj360_sidebar_render_flat_section($heading, $all_label, $qv, $tax, $active) {
    if (!taxonomy_exists($tax)) {
        return '';
    }
    $terms = get_terms(array('taxonomy' => $tax, 'hide_empty' => false, 'orderby' => 'name'));
    if (is_wp_error($terms)) {
        return '';
    }

    $out = '<h3>' . esc_html($heading) . '</h3>';
    $all_count = tj360_sidebar_facet_count($qv, $tax, '', $active);
    $out .= tj360_sidebar_render_link(tj360_sidebar_facet_url($qv, ''), $active[$qv] === '', $all_label, $all_count);

    foreach ($terms as $term) {
        $count = tj360_sidebar_facet_count($qv, $tax, $term->slug, $active);
        if ($count < 1) {
            continue;
        }
        $out .= tj360_sidebar_render_link(
            tj360_sidebar_facet_url($qv, $term->slug),
            $active[$qv] === $term->slug,
            $term->name,
            $count
        );
    }
    return $out;
}

/** Hierarchical Location section: continent links followed by their nested country links. */
function tj360_sidebar_render_location_section($active) {
    $qv  = 'filter_by_region';
    $tax = 'job_listing_region';
    if (!taxonomy_exists($tax)) {
        return '';
    }
    $continents = get_terms(array('taxonomy' => $tax, 'parent' => 0, 'hide_empty' => false, 'orderby' => 'name'));
    if (is_wp_error($continents)) {
        return '';
    }

    $out = '<h3>Location</h3>';
    $all_count = tj360_sidebar_facet_count($qv, $tax, '', $active);
    $out .= tj360_sidebar_render_link(tj360_sidebar_facet_url($qv, ''), $active[$qv] === '', 'All Locations', $all_count);

    foreach ($continents as $continent) {
        $continent_count = tj360_sidebar_facet_count($qv, $tax, $continent->slug, $active);
        if ($continent_count < 1) {
            continue;
        }
        $out .= tj360_sidebar_render_link(
            tj360_sidebar_facet_url($qv, $continent->slug),
            $active[$qv] === $continent->slug,
            $continent->name,
            $continent_count
        );

        $countries = get_terms(array('taxonomy' => $tax, 'parent' => $continent->term_id, 'hide_empty' => false, 'orderby' => 'name'));
        if (is_wp_error($countries)) {
            continue;
        }
        foreach ($countries as $country) {
            $country_count = tj360_sidebar_facet_count($qv, $tax, $country->slug, $active);
            if ($country_count < 1) {
                continue;
            }
            $link = tj360_sidebar_render_link(
                tj360_sidebar_facet_url($qv, $country->slug),
                $active[$qv] === $country->slug,
                $country->name,
                $country_count
            );
            $out .= str_replace('<a href="', '<a class="tj-loc-sub" href="', $link);
        }
    }
    return $out;
}

function tj360_sidebar_render_body() {
    $active = tj360_sidebar_active_filters();
    $html  = tj360_sidebar_render_flat_section('Category', 'All Categories', 'job_category', 'job_listing_category', $active);
    $html .= tj360_sidebar_render_flat_section('Job Type', 'All Types', 'job_type', 'job_listing_type', $active);
    $html .= tj360_sidebar_render_location_section($active);
    return $html;
}

/** Indent nested country links so the continent > country hierarchy reads clearly, without touching the theme's stylesheet. */
function tj360_sidebar_css() {
    ?>
    <style id="tj360-loc-sidebar-css">
        .tj-sidebar a.tj-loc-sub { padding-left: 28px; font-size: 0.92em; }
    </style>
    <?php
}
add_action('wp_head', 'tj360_sidebar_css', 9999);
