<?php
/**
 * Plugin Name: TechJobs360 Smart Filters
 * Description: A Naukri/LinkedIn/Indeed-grade faceted search experience for the WP Job Manager [jobs] page. Adds a sidebar (desktop) / drawer (mobile) of smart filters — Date posted, Work mode, Experience, Job type, Category, Location, Company, and Salary-disclosed — each with live result counts, removable active-filter chips, "Clear all", a sort control, and shareable URL state. Piggybacks on WP Job Manager's own AJAX so results refresh instantly without a page reload.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS  (read this before editing)
// ------------------------------------------------------------
// The /jobs/ page renders WP Job Manager's [jobs] shortcode. Out of the box
// that gives ONE keyword box + ONE location text box + (optionally) category /
// job-type selects. The best job boards in the world — Naukri, LinkedIn,
// Indeed — instead give a *faceted* sidebar: every dimension a candidate cares
// about (freshness, work mode, experience, role, location, salary) is its own
// collapsible group of checkboxes, each showing how many live jobs match, with
// the whole thing reflected in the URL so a search is shareable and the back
// button works.
//
// We already have the DATA for all of those facets:
//   - job_listing_category (role + "fresher"/"off-campus")   [taxonomy]
//   - job_listing_region    (continent > country)            [taxonomy]
//   - job_listing_type      (full-time / internship / ...)   [taxonomy]
//   - _tj_work_mode   ("remote" | "hybrid" | "onsite")        [post meta]
//   - _tj_seniority   ("fresher" | "junior" | "mid" | "senior") [post meta]
//   - _tj_salary_min  (numeric, present when salary disclosed) [post meta]
//   - _company_name                                           [post meta]
//   - post_date                                               [core, freshness]
// (_tj_* meta is written by job_scraper.py going forward and back-filled onto
//  existing jobs by backfill_smart_filter_meta.py. Any facet whose data is not
//  yet present simply renders no options and hides itself — nothing breaks.)
//
// HOW IT HOOKS IN — the deliberately small, well-supported surface:
//   1. job_manager_job_filters_search_jobs_end  → render every facet control
//      INSIDE WP Job Manager's own <form class="job_filters">. WPJM serialises
//      that entire form into a single form_data string for its AJAX refresh
//      (the exact mechanism the official "salary filter" tutorial documents and
//      that techjobs360-location-filter.php already relies on), so our controls
//      ride along for free — no custom submit plumbing for the actual search.
//   2. job_manager_get_listings  → read the submitted facet values and translate
//      them into tax_query / meta_query / date_query / orderby clauses on the
//      WP_Query that WPJM runs. Pure additive narrowing; WPJM's own keyword and
//      built-in filters still apply.
//   3. A tiny wp_ajax_(nopriv_)tj360_sf_counts endpoint → returns *live* facet
//      counts for the current selection so the numbers next to each checkbox
//      update as you filter, exactly like Naukri. Cached in a short transient.
//   4. Front-end JS (no build step, no framework) → relocates the form into a
//      sidebar layout, manages collapse/"show more", builds the active-filter
//      chip bar, wires the mobile drawer, keeps the URL query string in sync,
//      and refreshes counts. It is pure progressive enhancement: with JS off,
//      the controls still submit and filter via WPJM's normal form behaviour.
//
// Everything is namespaced tj360_sf_ / TJ360_SF_ and guarded so that on any
// page WITHOUT the [jobs] form it costs effectively nothing.
//
// HOW TO DEPLOY (pick one), then PURGE the page cache:
//   - Code Snippets / WPCode: new PHP snippet, paste this whole file, Run
//     everywhere, Activate.
//   - mu-plugins: drop this file in wp-content/mu-plugins/ (auto-active).
//   - Child theme functions.php: paste the code below.
// ============================================================

// ----- Tunables (override by define()-ing before this file loads) -----------
if (!defined('TJ360_SF_LIVE_COUNTS')) define('TJ360_SF_LIVE_COUNTS', true);   // live AJAX facet counts
if (!defined('TJ360_SF_ENABLE_SALARY')) define('TJ360_SF_ENABLE_SALARY', true); // "Salary disclosed" facet
if (!defined('TJ360_SF_COUNT_TTL')) define('TJ360_SF_COUNT_TTL', 120);        // seconds to cache a count snapshot
if (!defined('TJ360_SF_TOP_TERMS')) define('TJ360_SF_TOP_TERMS', 200);        // cap terms loaded per taxonomy facet

// Canonical names kept in one place so PHP + JS + the scraper never drift.
define('TJ360_SF_TAX_CATEGORY', 'job_listing_category');
define('TJ360_SF_TAX_REGION',   'job_listing_region');
define('TJ360_SF_TAX_TYPE',     'job_listing_type');
define('TJ360_SF_META_MODE',    '_tj_work_mode');
define('TJ360_SF_META_SENIOR',  '_tj_seniority');
define('TJ360_SF_META_SALARY',  '_tj_salary_min');
define('TJ360_SF_META_COMPANY', '_company_name');

/**
 * The single source of truth for every facet. Each entry declares how the facet
 * is sourced (taxonomy | meta | date | salary | company) and what query field
 * name it submits under. The renderer, the query filter and the counts endpoint
 * all read this, so adding/altering a facet is a one-place change.
 */
function tj360_sf_facets() {
    static $facets = null;
    if ($facets !== null) return $facets;

    $facets = array(
        'fresh' => array(
            'field'  => 'tjf_fresh',
            'label'  => 'Date posted',
            'type'   => 'date',
            'single' => true,                 // radio, not checkboxes
            'options' => array(
                // value => [label, days]
                '1'  => array('Last 24 hours', 1),
                '3'  => array('Last 3 days',   3),
                '7'  => array('Last week',     7),
                '14' => array('Last 2 weeks',  14),
                '30' => array('Last month',    30),
            ),
        ),
        'mode' => array(
            'field'   => 'tjf_mode',
            'label'   => 'Work mode',
            'type'    => 'meta',
            'meta_key'=> TJ360_SF_META_MODE,
            'options' => array(
                'remote' => 'Remote',
                'hybrid' => 'Hybrid',
                'onsite' => 'On-site',
            ),
        ),
        'exp' => array(
            'field'   => 'tjf_exp',
            'label'   => 'Experience',
            'type'    => 'meta',
            'meta_key'=> TJ360_SF_META_SENIOR,
            'options' => array(
                'fresher' => 'Fresher / Entry-level',
                'junior'  => 'Junior (1-3 yrs)',
                'mid'     => 'Mid (3-6 yrs)',
                'senior'  => 'Senior (6+ yrs)',
            ),
        ),
        'type' => array(
            'field'    => 'tjf_type',
            'label'    => 'Job type',
            'type'     => 'taxonomy',
            'taxonomy' => TJ360_SF_TAX_TYPE,
        ),
        'category' => array(
            'field'    => 'tjf_cat',
            'label'    => 'Category',
            'type'     => 'taxonomy',
            'taxonomy' => TJ360_SF_TAX_CATEGORY,
            'collapsible_after' => 8,         // "show more" past N options
        ),
        'region' => array(
            'field'    => 'tjf_region',
            'label'    => 'Location',
            'type'     => 'taxonomy',
            'taxonomy' => TJ360_SF_TAX_REGION,
            'hierarchical' => true,
            'collapsible_after' => 8,
        ),
    );

    if (TJ360_SF_ENABLE_SALARY) {
        $facets['salary'] = array(
            'field'  => 'tjf_salary',
            'label'  => 'Salary',
            'type'   => 'salary',
            'options' => array(
                '1' => 'Salary disclosed',    // jobs that carry a numeric salary
            ),
        );
    }

    return $facets;
}

// ============================================================
// 0. REGISTER the smart-filter meta for REST
// ------------------------------------------------------------
// _tj_* keys start with an underscore, so WordPress treats them as protected
// and will SILENTLY DROP them on REST writes unless they're registered with
// show_in_rest + an auth callback. job_scraper.py posts every job over REST,
// so without this the scraper's _tj_work_mode / _tj_seniority / _tj_salary_*
// values never persist and the meta-backed facets stay empty. Registering them
// here keeps the data layer self-contained in the same plugin that consumes it.
// ============================================================
function tj360_sf_register_meta() {
    $auth = function () { return current_user_can('edit_posts'); };
    $string_keys = array(TJ360_SF_META_MODE, TJ360_SF_META_SENIOR, '_tj_salary_currency');
    foreach ($string_keys as $k) {
        register_post_meta('job_listing', $k, array(
            'type'          => 'string',
            'single'        => true,
            'show_in_rest'  => true,
            'auth_callback' => $auth,
        ));
    }
    foreach (array(TJ360_SF_META_SALARY, '_tj_salary_max') as $k) {
        register_post_meta('job_listing', $k, array(
            'type'          => 'number',
            'single'        => true,
            'show_in_rest'  => true,
            'auth_callback' => $auth,
        ));
    }
}
add_action('init', 'tj360_sf_register_meta', 20);

// ============================================================
// 1. READ the submitted selection
// ============================================================

/**
 * Pull the raw request bag in whichever shape WP Job Manager delivers it:
 *   - AJAX refresh: the whole .job_filters form is jQuery-serialised into one
 *     $_POST['form_data'] string, so it must be parse_str()'d back out.
 *   - Direct / deep-linked GET (e.g. /jobs/?tjf_mode[]=remote) or a plain POST:
 *     read straight off $_REQUEST.
 * The two are merged (form_data winning) so both paths work in every WPJM skin.
 */
function tj360_sf_request_bag() {
    static $bag = null;
    if ($bag !== null) return $bag;

    $bag = array();
    if (!empty($_REQUEST) && is_array($_REQUEST)) {
        $bag = wp_unslash($_REQUEST);
    }
    if (!empty($_POST['form_data'])) {
        $parsed = array();
        parse_str((string) wp_unslash($_POST['form_data']), $parsed);
        if (is_array($parsed)) {
            $bag = array_merge($bag, $parsed);
        }
    }
    return $bag;
}

/**
 * Normalised selection for one facet, always returned as an array of clean
 * scalar strings (single-select facets just yield a 0/1-length array). Values
 * are sanitised per facet type so they are safe to drop straight into queries.
 */
function tj360_sf_selected($key) {
    $facets = tj360_sf_facets();
    if (!isset($facets[$key])) return array();
    $facet = $facets[$key];
    $bag   = tj360_sf_request_bag();
    $field = $facet['field'];

    $raw = isset($bag[$field]) ? $bag[$field] : array();
    if (!is_array($raw)) $raw = array($raw);

    $clean = array();
    foreach ($raw as $v) {
        $v = is_scalar($v) ? trim((string) $v) : '';
        if ($v === '') continue;
        switch ($facet['type']) {
            case 'taxonomy':
                $clean[] = sanitize_title($v);
                break;
            case 'date':
            case 'salary':
                $clean[] = preg_replace('/[^0-9]/', '', $v);
                break;
            default: // meta
                $clean[] = sanitize_key($v);
        }
    }
    $clean = array_values(array_unique(array_filter($clean, 'strlen')));

    if (!empty($facet['single']) && count($clean) > 1) {
        $clean = array(reset($clean));   // a radio can only carry one value
    }
    return $clean;
}

/** Free-text company search (typeahead box), sanitised. */
function tj360_sf_company_term() {
    $bag = tj360_sf_request_bag();
    if (empty($bag['tjf_company'])) return '';
    return sanitize_text_field((string) $bag['tjf_company']);
}

/** Sort selection: relevance (default) | newest | oldest. */
function tj360_sf_sort() {
    $bag  = tj360_sf_request_bag();
    $sort = isset($bag['tjf_sort']) ? sanitize_key((string) $bag['tjf_sort']) : '';
    return in_array($sort, array('newest', 'oldest'), true) ? $sort : 'relevance';
}

/** True when ANY facet / company / sort is active (drives the chip bar + counts cache key). */
function tj360_sf_has_active_selection() {
    foreach (array_keys(tj360_sf_facets()) as $k) {
        if (tj360_sf_selected($k)) return true;
    }
    if (tj360_sf_company_term() !== '') return true;
    if (tj360_sf_sort() !== 'relevance') return true;
    return false;
}

// ============================================================
// 2. TRANSLATE the selection into WP_Query clauses
// ============================================================

/**
 * Build the tax_query / meta_query / date_query fragments for a given set of
 * selections. Returned as discrete pieces so both the live WPJM query filter
 * and the counts endpoint can assemble them (and the counts endpoint can drop
 * exactly one facet group for proper "what-if" faceted counting).
 *
 * @param array $exclude facet keys to leave OUT (used by the counts endpoint).
 */
function tj360_sf_build_clauses($exclude = array()) {
    $facets   = tj360_sf_facets();
    $tax      = array();
    $meta     = array();
    $date     = array();

    foreach ($facets as $key => $facet) {
        if (in_array($key, $exclude, true)) continue;
        $sel = tj360_sf_selected($key);
        if (!$sel) continue;

        switch ($facet['type']) {
            case 'taxonomy':
                $tax[] = array(
                    'taxonomy'         => $facet['taxonomy'],
                    'field'            => 'slug',
                    'terms'            => $sel,
                    'operator'         => 'IN',
                    'include_children' => !empty($facet['hierarchical']),
                );
                break;

            case 'meta':
                $meta[] = array(
                    'key'     => $facet['meta_key'],
                    'value'   => $sel,
                    'compare' => 'IN',
                );
                break;

            case 'salary':
                // "Salary disclosed" = a numeric _tj_salary_min exists and is > 0.
                $meta[] = array(
                    'key'     => TJ360_SF_META_SALARY,
                    'value'   => 0,
                    'type'    => 'NUMERIC',
                    'compare' => '>',
                );
                break;

            case 'date':
                $days = isset($facet['options'][$sel[0]][1]) ? (int) $facet['options'][$sel[0]][1] : 0;
                if ($days > 0) {
                    $date[] = array(
                        'column'    => 'post_date',
                        'after'     => $days . ' days ago',
                        'inclusive' => true,
                    );
                }
                break;
        }
    }

    // Company typeahead → LIKE on _company_name (its own clause, always AND).
    if (!in_array('company', $exclude, true)) {
        $company = tj360_sf_company_term();
        if ($company !== '') {
            $meta[] = array(
                'key'     => TJ360_SF_META_COMPANY,
                'value'   => $company,
                'compare' => 'LIKE',
            );
        }
    }

    return array('tax' => $tax, 'meta' => $meta, 'date' => $date);
}

/**
 * The live integration point: narrow the [jobs] listings query by every active
 * facet, and apply the chosen sort. Additive only — WPJM's keyword search and
 * its own built-in filters are preserved.
 */
function tj360_sf_filter_listings($query_args, $args) {
    $clauses = tj360_sf_build_clauses();

    if (!empty($clauses['tax'])) {
        if (empty($query_args['tax_query'])) $query_args['tax_query'] = array();
        foreach ($clauses['tax'] as $c) $query_args['tax_query'][] = $c;
        if (count($query_args['tax_query']) > 1 && empty($query_args['tax_query']['relation'])) {
            $query_args['tax_query']['relation'] = 'AND';
        }
    }

    if (!empty($clauses['meta'])) {
        if (empty($query_args['meta_query'])) $query_args['meta_query'] = array();
        foreach ($clauses['meta'] as $c) $query_args['meta_query'][] = $c;
        if (count($query_args['meta_query']) > 1 && empty($query_args['meta_query']['relation'])) {
            $query_args['meta_query']['relation'] = 'AND';
        }
    }

    if (!empty($clauses['date'])) {
        $query_args['date_query'] = $clauses['date'];
    }

    // Sort. WPJM normally orders featured-first then by date; we keep featured
    // pinned to the top (menu_order) and only change the secondary key, so a
    // "Newest" sort never buries a promoted listing.
    $sort = tj360_sf_sort();
    if ($sort === 'newest' || $sort === 'oldest') {
        $query_args['orderby'] = array('menu_order' => 'ASC', 'date' => $sort === 'newest' ? 'DESC' : 'ASC');
    }

    // Tell WPJM a custom filter is in play so it shows its "reset" affordance.
    if (tj360_sf_has_active_selection()) {
        add_filter('job_manager_get_listings_custom_filter', '__return_true');
    }

    return $query_args;
}
add_filter('job_manager_get_listings', 'tj360_sf_filter_listings', 20, 2);

// ============================================================
// 3. LIVE facet counts (AJAX) — the "smart" numbers next to each option
// ============================================================

/**
 * Post IDs matching a clause set. fields=>ids + no_found_rows keeps it lean.
 * Only published job_listing posts are considered.
 */
function tj360_sf_matching_ids($exclude = array()) {
    $clauses = tj360_sf_build_clauses($exclude);
    $args = array(
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => -1,
        'fields'         => 'ids',
        'no_found_rows'  => true,
        'ignore_sticky_posts' => true,
    );
    if (!empty($clauses['tax'])) {
        $args['tax_query'] = $clauses['tax'];
        if (count($clauses['tax']) > 1) $args['tax_query']['relation'] = 'AND';
    }
    if (!empty($clauses['meta'])) {
        $args['meta_query'] = $clauses['meta'];
        if (count($clauses['meta']) > 1) $args['meta_query']['relation'] = 'AND';
    }
    if (!empty($clauses['date'])) {
        $args['date_query'] = $clauses['date'];
    }
    $q = new WP_Query($args);
    return array_map('intval', $q->posts);
}

/**
 * Compute counts for every facet option under the CURRENT selection. For each
 * facet group we count against a base that excludes THAT group (classic "what
 * if I also pick this?" faceting — so unselected siblings show their true
 * additive count, not zero). Counts are derived with a handful of grouped
 * $wpdb queries over the base ID set rather than one query per option, so the
 * cost is bounded regardless of how many options a facet has.
 */
function tj360_sf_compute_counts() {
    global $wpdb;
    $facets = tj360_sf_facets();
    $out    = array();

    // Memoise base ID sets: the "no exclusion" base, plus one per facet group
    // that currently has a selection.
    $base_cache = array();
    $base_for = function ($exclude_key) use (&$base_cache) {
        $sig = $exclude_key === null ? '__none__' : $exclude_key;
        if (!array_key_exists($sig, $base_cache)) {
            $base_cache[$sig] = tj360_sf_matching_ids($exclude_key === null ? array() : array($exclude_key));
        }
        return $base_cache[$sig];
    };

    foreach ($facets as $key => $facet) {
        $has_sel = (bool) tj360_sf_selected($key);
        $ids = $base_for($has_sel ? $key : null);
        $counts = array();

        if (empty($ids)) {
            $out[$key] = $counts;
            continue;
        }
        $in = implode(',', array_map('intval', $ids));

        if ($facet['type'] === 'taxonomy') {
            // One grouped query: term slug => how many of $ids carry it.
            $rows = $wpdb->get_results($wpdb->prepare(
                "SELECT t.slug AS slug, COUNT(DISTINCT tr.object_id) AS c
                   FROM {$wpdb->term_relationships} tr
                   JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id
                   JOIN {$wpdb->terms} t ON t.term_id = tt.term_id
                  WHERE tt.taxonomy = %s AND tr.object_id IN ($in)
                  GROUP BY t.slug",
                $facet['taxonomy']
            ));
            foreach ((array) $rows as $r) $counts[$r->slug] = (int) $r->c;

        } elseif ($facet['type'] === 'meta') {
            $rows = $wpdb->get_results($wpdb->prepare(
                "SELECT meta_value AS v, COUNT(DISTINCT post_id) AS c
                   FROM {$wpdb->postmeta}
                  WHERE meta_key = %s AND post_id IN ($in)
                  GROUP BY meta_value",
                $facet['meta_key']
            ));
            foreach ((array) $rows as $r) $counts[(string) $r->v] = (int) $r->c;

        } elseif ($facet['type'] === 'salary') {
            $c = (int) $wpdb->get_var($wpdb->prepare(
                "SELECT COUNT(DISTINCT post_id) FROM {$wpdb->postmeta}
                  WHERE meta_key = %s AND post_id IN ($in) AND meta_value+0 > 0",
                TJ360_SF_META_SALARY
            ));
            $counts['1'] = $c;

        } elseif ($facet['type'] === 'date') {
            // Bucket post_date over the base in one pass.
            $rows = $wpdb->get_col("SELECT post_date_gmt FROM {$wpdb->posts} WHERE ID IN ($in)");
            $now = time();
            foreach ($facet['options'] as $val => $opt) {
                $cutoff = $now - ((int) $opt[1]) * DAY_IN_SECONDS;
                $n = 0;
                foreach ($rows as $d) {
                    if (strtotime($d . ' UTC') >= $cutoff) $n++;
                }
                $counts[(string) $val] = $n;
            }
        }
        $out[$key] = $counts;
    }
    return $out;
}

/** Cache wrapper: counts are stable for a short window per distinct selection. */
function tj360_sf_counts() {
    if (!TJ360_SF_LIVE_COUNTS) return array();
    $sig = md5(serialize(array(
        'bag'  => array_map('tj360_sf_selected', array_keys(tj360_sf_facets())),
        'co'   => tj360_sf_company_term(),
    )));
    $tk = 'tj360_sf_counts_' . $sig;
    $cached = get_transient($tk);
    if (is_array($cached)) return $cached;
    $counts = tj360_sf_compute_counts();
    set_transient($tk, $counts, max(30, (int) TJ360_SF_COUNT_TTL));
    return $counts;
}

function tj360_sf_ajax_counts() {
    // Read-only, public, no state change → nonce kept lenient on purpose so it
    // works behind page caches; values are all sanitised before use anyway.
    wp_send_json_success(array(
        'counts' => tj360_sf_counts(),
        'total'  => count(tj360_sf_matching_ids()),
    ));
}
add_action('wp_ajax_tj360_sf_counts', 'tj360_sf_ajax_counts');
add_action('wp_ajax_nopriv_tj360_sf_counts', 'tj360_sf_ajax_counts');

// ============================================================
// 4. RENDER the facet panel inside WP Job Manager's search form
// ============================================================

/** Should the smart-filter panel render on this request? Only where the
 *  [jobs] form is, which is the action this is hooked to — so this is really
 *  just a taxonomy-exists sanity check plus a once-guard. */
function tj360_sf_should_render() {
    static $done = false;
    if ($done) return false;           // never render twice on one page
    $done = true;
    return taxonomy_exists(TJ360_SF_TAX_CATEGORY) || taxonomy_exists(TJ360_SF_TAX_TYPE);
}

/** Terms for a taxonomy facet, capped and count-ordered, with current counts. */
function tj360_sf_taxonomy_terms($taxonomy, $hierarchical = false) {
    if (!taxonomy_exists($taxonomy)) return array();
    $terms = get_terms(array(
        'taxonomy'   => $taxonomy,
        'hide_empty' => true,
        'pad_counts' => $hierarchical,
        'number'     => (int) TJ360_SF_TOP_TERMS,
        'orderby'    => $hierarchical ? 'name' : 'count',
        'order'      => $hierarchical ? 'ASC' : 'DESC',
    ));
    return is_wp_error($terms) ? array() : $terms;
}

function tj360_sf_render_panel() {
    if (!tj360_sf_should_render()) return;

    $facets   = tj360_sf_facets();
    $counts   = tj360_sf_counts();   // initial counts for the current URL state
    $sort     = tj360_sf_sort();
    $company  = tj360_sf_company_term();
    ?>
    <div class="tj-sf" id="tj-smart-filters" data-tj-sf>
        <div class="tj-sf__head">
            <span class="tj-sf__title">Filters</span>
            <button type="button" class="tj-sf__clear" data-tj-sf-clear hidden>Clear all</button>
        </div>

        <?php foreach ($facets as $key => $facet):
            $field    = $facet['field'];
            $selected = tj360_sf_selected($key);
            $fcounts  = isset($counts[$key]) ? $counts[$key] : array();
            $is_single = !empty($facet['single']);
            $input_type = $is_single ? 'radio' : 'checkbox';
            $field_name = $is_single ? $field : $field . '[]';

            // Resolve this facet's options into a uniform [value,label,count] list.
            $rows = array();
            if ($facet['type'] === 'taxonomy') {
                foreach (tj360_sf_taxonomy_terms($facet['taxonomy'], !empty($facet['hierarchical'])) as $t) {
                    $rows[] = array(
                        'value'  => $t->slug,
                        'label'  => $t->name,
                        'count'  => isset($fcounts[$t->slug]) ? $fcounts[$t->slug] : (int) $t->count,
                        'child'  => !empty($facet['hierarchical']) && $t->parent ? true : false,
                    );
                }
            } else {
                foreach ($facet['options'] as $val => $opt) {
                    $label = is_array($opt) ? $opt[0] : $opt;
                    $rows[] = array(
                        'value' => (string) $val,
                        'label' => $label,
                        'count' => isset($fcounts[(string) $val]) ? $fcounts[(string) $val] : null,
                        'child' => false,
                    );
                }
            }
            if (!$rows) continue;   // no data for this facet yet → hide it entirely

            $cut = isset($facet['collapsible_after']) ? (int) $facet['collapsible_after'] : 0;
            ?>
            <section class="tj-sf__group" data-tj-sf-group="<?php echo esc_attr($key); ?>">
                <button type="button" class="tj-sf__grouphead" aria-expanded="true" data-tj-sf-toggle>
                    <span><?php echo esc_html($facet['label']); ?></span>
                    <svg class="tj-sf__chev" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                </button>
                <div class="tj-sf__opts">
                    <?php foreach ($rows as $i => $row):
                        $checked = in_array($row['value'], $selected, true);
                        $hidden  = ($cut && $i >= $cut) ? ' tj-sf__opt--more' : '';
                        $id = 'tjsf-' . $key . '-' . $i;
                        ?>
                        <label class="tj-sf__opt<?php echo $row['child'] ? ' tj-sf__opt--child' : ''; echo $hidden; ?>" for="<?php echo esc_attr($id); ?>"<?php echo $hidden ? ' hidden' : ''; ?>>
                            <input type="<?php echo esc_attr($input_type); ?>" id="<?php echo esc_attr($id); ?>"
                                   name="<?php echo esc_attr($field_name); ?>"
                                   value="<?php echo esc_attr($row['value']); ?>"
                                   class="tj-sf__input" data-tj-sf-input
                                   data-facet="<?php echo esc_attr($key); ?>"
                                   data-label="<?php echo esc_attr($row['label']); ?>"
                                   <?php checked($checked); ?> />
                            <span class="tj-sf__optlabel"><?php echo esc_html($row['label']); ?></span>
                            <?php if ($row['count'] !== null): ?>
                                <span class="tj-sf__count" data-tj-sf-count><?php echo esc_html(number_format_i18n((int) $row['count'])); ?></span>
                            <?php endif; ?>
                        </label>
                    <?php endforeach; ?>
                    <?php if ($cut && count($rows) > $cut): ?>
                        <button type="button" class="tj-sf__showmore" data-tj-sf-showmore>Show all (<?php echo esc_html(number_format_i18n(count($rows))); ?>)</button>
                    <?php endif; ?>
                </div>
            </section>
        <?php endforeach; ?>

        <section class="tj-sf__group" data-tj-sf-group="company">
            <button type="button" class="tj-sf__grouphead" aria-expanded="true" data-tj-sf-toggle>
                <span>Company</span>
                <svg class="tj-sf__chev" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </button>
            <div class="tj-sf__opts">
                <input type="search" name="tjf_company" class="tj-sf__company" data-tj-sf-company
                       value="<?php echo esc_attr($company); ?>" placeholder="e.g. Google, Infosys&hellip;" autocomplete="off" />
            </div>
        </section>

        <!-- Sort rides in the form too, so it survives the AJAX refresh. -->
        <input type="hidden" name="tjf_sort" value="<?php echo esc_attr($sort); ?>" data-tj-sf-sortfield />
    </div>
    <?php
}
add_action('job_manager_job_filters_search_jobs_end', 'tj360_sf_render_panel', 20);

// ============================================================
// 5. ASSETS — CSS + JS. Inlined so this stays a single drop-in file with no
//    upload step (matches how the other techjobs360-*.php snippets ship).
//    Enqueued only when WP Job Manager's frontend is present.
// ============================================================

function tj360_sf_enqueue() {
    // jQuery is what WPJM's own AJAX uses; depend on it so our hook runs after.
    wp_register_script('tj360-sf', false, array('jquery'), '1.0.0', true);
    wp_enqueue_script('tj360-sf');
    wp_add_inline_script('tj360-sf', tj360_sf_inline_js());

    wp_register_style('tj360-sf', false, array(), '1.0.0');
    wp_enqueue_style('tj360-sf');
    wp_add_inline_style('tj360-sf', tj360_sf_inline_css());
}
add_action('wp_enqueue_scripts', 'tj360_sf_enqueue', 20);

function tj360_sf_inline_css() {
    return <<<CSS
/* ---- TechJobs360 Smart Filters ---- */
.tj-sf{--tj-accent:#2563eb;--tj-border:#e5e7eb;--tj-muted:#6b7280;--tj-bg:#fff;--tj-chip:#eef2ff;
  font-size:14px;color:#111827;background:var(--tj-bg);border:1px solid var(--tj-border);
  border-radius:14px;padding:6px 14px 14px;box-shadow:0 1px 3px rgba(0,0,0,.05)}
.tj-sf *{box-sizing:border-box}
.tj-sf__head{display:flex;align-items:center;justify-content:space-between;
  padding:12px 0 8px;border-bottom:1px solid var(--tj-border);position:sticky;top:0;background:var(--tj-bg);z-index:2}
.tj-sf__title{font-weight:700;font-size:16px}
.tj-sf__clear{background:none;border:0;color:var(--tj-accent);font-weight:600;cursor:pointer;font-size:13px;padding:4px 6px}
.tj-sf__clear:hover{text-decoration:underline}
.tj-sf__group{border-bottom:1px solid var(--tj-border);padding:4px 0}
.tj-sf__group:last-of-type{border-bottom:0}
.tj-sf__grouphead{width:100%;display:flex;align-items:center;justify-content:space-between;
  background:none;border:0;cursor:pointer;font-weight:600;font-size:14px;color:#111827;padding:12px 2px}
.tj-sf__chev{transition:transform .18s ease;color:var(--tj-muted)}
.tj-sf__grouphead[aria-expanded="false"] .tj-sf__chev{transform:rotate(-90deg)}
.tj-sf__opts{display:flex;flex-direction:column;gap:2px;padding:0 2px 10px;max-height:320px;overflow:auto}
.tj-sf__group[hidden],.tj-sf__opts[hidden]{display:none}
.tj-sf__opt{display:flex;align-items:center;gap:9px;padding:6px 6px;border-radius:8px;cursor:pointer;line-height:1.3}
.tj-sf__opt:hover{background:#f8fafc}
.tj-sf__opt--child{padding-left:24px;font-size:13px;color:#374151}
.tj-sf__input{width:16px;height:16px;accent-color:var(--tj-accent);margin:0;flex:0 0 auto;cursor:pointer}
.tj-sf__optlabel{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tj-sf__count{flex:0 0 auto;color:var(--tj-muted);font-size:12px;font-variant-numeric:tabular-nums}
.tj-sf__count--zero{opacity:.4}
.tj-sf__showmore{align-self:flex-start;background:none;border:0;color:var(--tj-accent);
  font-weight:600;font-size:13px;cursor:pointer;padding:6px 4px}
.tj-sf__showmore:hover{text-decoration:underline}
.tj-sf__company{width:100%;padding:9px 11px;border:1px solid var(--tj-border);border-radius:9px;font-size:14px}
.tj-sf__company:focus{outline:none;border-color:var(--tj-accent);box-shadow:0 0 0 3px rgba(37,99,235,.12)}

/* Active-filter chips bar (injected by JS just above the results) */
.tj-sf-chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px}
.tj-sf-chips:empty{display:none}
.tj-sf-chip{display:inline-flex;align-items:center;gap:6px;background:var(--tj-chip,#eef2ff);
  color:#3730a3;border:1px solid #c7d2fe;border-radius:999px;padding:5px 10px;font-size:13px;font-weight:500}
.tj-sf-chip button{background:none;border:0;color:inherit;cursor:pointer;font-size:15px;line-height:1;padding:0;opacity:.7}
.tj-sf-chip button:hover{opacity:1}
.tj-sf-chips__clear{background:none;border:0;color:#2563eb;font-weight:600;font-size:13px;cursor:pointer}
.tj-sf-chips__clear:hover{text-decoration:underline}

/* Sort + result-count toolbar (injected by JS) */
.tj-sf-toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 12px;flex-wrap:wrap}
.tj-sf-toolbar__count{color:var(--tj-muted);font-size:14px}
.tj-sf-toolbar__count b{color:#111827}
.tj-sf-sort{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--tj-muted)}
.tj-sf-sort select{padding:7px 9px;border:1px solid var(--tj-border);border-radius:8px;font-size:13px;background:#fff;cursor:pointer}

/* Desktop two-column layout built by JS (sidebar + results) */
.tj-sf-layout{display:flex;gap:26px;align-items:flex-start}
.tj-sf-sidebar{flex:0 0 288px;max-width:288px;position:sticky;top:16px}
.tj-sf-results{flex:1 1 auto;min-width:0}

/* Mobile drawer */
.tj-sf-mobilebar{display:none}
.tj-sf-fab{display:none}
@media (max-width:880px){
  .tj-sf-layout{display:block}
  .tj-sf-sidebar{position:fixed;inset:0 0 0 auto;width:min(90vw,360px);max-width:none;z-index:9999;
    background:#fff;overflow:auto;transform:translateX(100%);transition:transform .25s ease;
    box-shadow:-8px 0 30px rgba(0,0,0,.18);padding:10px}
  .tj-sf-sidebar.is-open{transform:translateX(0)}
  .tj-sf{border:0;box-shadow:none;border-radius:0}
  .tj-sf-mobilebar{display:flex;gap:10px;margin:0 0 14px}
  .tj-sf-mobilebar button{flex:1 1 auto;display:inline-flex;align-items:center;justify-content:center;gap:8px;
    padding:11px 14px;border:1px solid var(--tj-border,#e5e7eb);border-radius:10px;background:#fff;
    font-weight:600;font-size:14px;cursor:pointer}
  .tj-sf-mobilebar .tj-sf-count-badge{background:#2563eb;color:#fff;border-radius:999px;font-size:12px;padding:1px 7px}
  .tj-sf-backdrop{position:fixed;inset:0;background:rgba(15,23,42,.45);z-index:9998;opacity:0;
    pointer-events:none;transition:opacity .25s ease}
  .tj-sf-backdrop.is-open{opacity:1;pointer-events:auto}
  .tj-sf-drawerclose{position:sticky;top:0;display:flex;justify-content:flex-end;background:#fff;padding:4px 0}
  .tj-sf-drawerclose button{background:none;border:0;font-size:22px;cursor:pointer;color:#374151;padding:4px 8px}
  .tj-sf-drawerdone{position:sticky;bottom:0;background:#fff;padding:10px;border-top:1px solid var(--tj-border,#e5e7eb)}
  .tj-sf-drawerdone button{width:100%;padding:13px;border:0;border-radius:10px;background:#2563eb;color:#fff;
    font-weight:700;font-size:15px;cursor:pointer}
}
@media (prefers-color-scheme:dark){
  .tj-sf{--tj-bg:#0f172a;--tj-border:#1e293b;--tj-muted:#94a3b8;--tj-chip:#1e293b;color:#e2e8f0}
  .tj-sf__grouphead,.tj-sf__title{color:#e2e8f0}
  .tj-sf__opt:hover{background:#1e293b}
  .tj-sf__company{background:#0b1220;color:#e2e8f0}
  .tj-sf-chip{background:#1e293b;color:#c7d2fe;border-color:#334155}
}
CSS;
}

function tj360_sf_inline_js() {
    $ajax = esc_url_raw(admin_url('admin-ajax.php'));
    // Field-name list passed to JS so chip-building / URL-sync know the inputs.
    $facets = array();
    foreach (tj360_sf_facets() as $k => $f) {
        $facets[$k] = array('field' => $f['field'], 'single' => !empty($f['single']), 'label' => $f['label']);
    }
    $cfg = wp_json_encode(array('ajax' => $ajax, 'facets' => $facets));

    return <<<JS
(function($){
  var CFG = {$cfg};
  var \$form, \$panel, \$sidebar, \$results, \$chips, \$toolbarCount;

  function init(){
    \$panel = $('#tj-smart-filters');
    if(!\$panel.length) return;
    \$form = \$panel.closest('form.job_filters');
    if(!\$form.length) \$form = \$panel.closest('form');
    buildLayout();
    applyUrlToInputs();
    bindEvents();
    renderChips();
    syncMobileCount();
  }

  // Wrap WPJM's form + results list into a sidebar/results two-column layout.
  function buildLayout(){
    var \$container = \$form.parent();
    \$results = \$container.find('ul.job_listings').first();
    if(!\$results.length) \$results = \$form.nextAll('ul.job_listings').first();

    var \$layout = $('<div class="tj-sf-layout"></div>');
    \$sidebar = $('<aside class="tj-sf-sidebar"></aside>');
    var \$rcol = $('<div class="tj-sf-results"></div>');

    \$form.before(\$layout);
    \$layout.append(\$sidebar).append(\$rcol);
    \$sidebar.append(\$form);                 // form (with all our inputs) moves wholesale
    // Everything else WPJM rendered in the container (results list, "showing",
    // load-more, pagination) moves — in original order — into the results
    // column. The form is already gone into the sidebar; skip the layout node.
    \$container.children().not(\$layout).each(function(){ \$rcol.append(this); });

    // Drawer scaffolding for mobile.
    \$sidebar.prepend('<div class="tj-sf-drawerclose"><button type="button" aria-label="Close filters" data-tj-sf-drawer-close>&times;</button></div>');
    \$sidebar.append('<div class="tj-sf-drawerdone"><button type="button" data-tj-sf-drawer-done>Show results</button></div>');
    var \$bar = $('<div class="tj-sf-mobilebar"><button type="button" data-tj-sf-open-drawer>⚙️ Filters <span class="tj-sf-count-badge" data-tj-sf-mcount hidden>0</span></button></div>');
    \$rcol.prepend(\$bar);
    \$rcol.prepend('<div class="tj-sf-backdrop" data-tj-sf-backdrop></div>');

    // Toolbar (result count + sort) above the results.
    var \$toolbar = $('<div class="tj-sf-toolbar"></div>');
    \$toolbarCount = $('<div class="tj-sf-toolbar__count"></div>');
    var \$sort = $('<div class="tj-sf-sort"><label>Sort'+
      ' <select data-tj-sf-sort><option value="relevance">Relevance</option>'+
      '<option value="newest">Newest first</option>'+
      '<option value="oldest">Oldest first</option></select></label></div>');
    \$toolbar.append(\$toolbarCount).append(\$sort);
    \$bar.after(\$toolbar);
    \$sort.find('select').val(\$panel.find('[data-tj-sf-sortfield]').val() || 'relevance');

    // Chip bar above results.
    \$chips = $('<div class="tj-sf-chips"></div>');
    \$toolbar.after(\$chips);
  }

  // Trigger WP Job Manager's own AJAX refresh of the listings. WPJM binds
  // 'update_results' on the search form/container AND auto-refreshes on any
  // change/keyup of an input inside .job_filters — versions differ on which, so
  // nudge several ways. Any extra in-flight request WPJM simply aborts, so a
  // duplicate is harmless; missing the refresh entirely would not be.
  function refreshResults(){
    if(\$form.length){
      \$form.trigger('update_results', [1, false]);
      \$form.parent().trigger('update_results', [1, false]);
      // A keyup on the keyword box is the most universally-honoured nudge.
      \$form.find('input[name="search_keywords"]').trigger('keyup');
    }
    afterRefresh();
  }

  function afterRefresh(){
    renderChips();
    syncUrl();
    syncMobileCount();
    refreshCounts();
  }

  // Pull live counts + total from our endpoint and paint them in.
  function refreshCounts(){
    var data = { action:'tj360_sf_counts' };
    \$form.find('[data-tj-sf-input]:checked').each(function(){
      var n=this.name; if(!n) return;
      (data[n]=data[n]||[]); if($.isArray(data[n])) data[n].push(this.value); else data[n]=this.value;
    });
    // Company is a scalar server-side (tj360_sf_company_term casts to string),
    // so send it as one value — not folded into the array-building loop above.
    var company=\$panel.find('[data-tj-sf-company]').val();
    if(company && company.trim()!=='') data.tjf_company=company;
    $.post(CFG.ajax, data).done(function(res){
      if(!res || !res.success) return;
      var counts = res.data.counts || {};
      \$panel.find('[data-tj-sf-input]').each(function(){
        var f=this.getAttribute('data-facet'), v=this.value;
        var c = counts[f] && counts[f][v];
        var \$lab = $(this).closest('.tj-sf__opt').find('[data-tj-sf-count]');
        if(\$lab.length && typeof c!=='undefined'){
          \$lab.text(Number(c).toLocaleString());
          \$lab.toggleClass('tj-sf__count--zero', Number(c)===0);
        }
      });
      if(typeof res.data.total!=='undefined' && \$toolbarCount){
        \$toolbarCount.html('<b>'+Number(res.data.total).toLocaleString()+'</b> jobs');
      }
    });
  }

  function bindEvents(){
    // Any facet change → refresh (debounced for the company textbox).
    \$panel.on('change', '[data-tj-sf-input]', function(){ refreshResults(); });
    var t=null;
    \$panel.on('input', '[data-tj-sf-company]', function(){
      clearTimeout(t); t=setTimeout(refreshResults, 450);
    });

    // Collapse / expand a group.
    \$panel.on('click', '[data-tj-sf-toggle]', function(){
      var ex = this.getAttribute('aria-expanded')==='true';
      this.setAttribute('aria-expanded', ex?'false':'true');
      $(this).next('.tj-sf__opts').prop('hidden', ex);
    });
    // Show all options in a long facet.
    \$panel.on('click', '[data-tj-sf-showmore]', function(){
      $(this).siblings('.tj-sf__opt--more').prop('hidden', false).removeClass('tj-sf__opt--more');
      $(this).remove();
    });
    // Clear all.
    \$panel.on('click', '[data-tj-sf-clear]', clearAll);

    // Sort.
    $(document).on('change', '[data-tj-sf-sort]', function(){
      \$panel.find('[data-tj-sf-sortfield]').val(this.value);
      refreshResults();
    });

    // Chip removal / clear-all from the chip bar.
    \$chips.on('click', '[data-tj-sf-chip-remove]', function(){
      var f=this.getAttribute('data-field'), v=this.getAttribute('data-value');
      if(f==='tjf_company'){ \$panel.find('[data-tj-sf-company]').val(''); }
      else { \$panel.find('[data-tj-sf-input]').filter(function(){return this.name.replace('[]','')===f && this.value===v;}).prop('checked', false); }
      refreshResults();
    });
    \$chips.on('click', '[data-tj-sf-chips-clear]', clearAll);

    // Mobile drawer.
    $(document).on('click', '[data-tj-sf-open-drawer]', openDrawer);
    $(document).on('click', '[data-tj-sf-drawer-close],[data-tj-sf-drawer-done],[data-tj-sf-backdrop]', closeDrawer);

    // WPJM finished its own load → repaint chips/counts.
    $(document.body).on('updated_results update_results_complete', afterRefresh);
  }

  function clearAll(){
    \$panel.find('[data-tj-sf-input]').prop('checked', false);
    \$panel.find('[data-tj-sf-company]').val('');
    \$panel.find('[data-tj-sf-sortfield]').val('relevance');
    $('[data-tj-sf-sort]').val('relevance');
    refreshResults();
  }

  function openDrawer(){ \$sidebar.addClass('is-open'); $('[data-tj-sf-backdrop]').addClass('is-open'); }
  function closeDrawer(){ \$sidebar.removeClass('is-open'); $('[data-tj-sf-backdrop]').removeClass('is-open'); }

  // ---- Active-filter chips ----
  function activeSelections(){
    var list=[];
    \$panel.find('[data-tj-sf-input]:checked').each(function(){
      list.push({field:this.name.replace('[]',''), value:this.value, label:this.getAttribute('data-label')||this.value});
    });
    var co=\$panel.find('[data-tj-sf-company]').val();
    if(co && co.trim()!=='') list.push({field:'tjf_company', value:co, label:'Company: '+co});
    return list;
  }
  function renderChips(){
    var list=activeSelections();
    \$chips.empty();
    \$panel.find('[data-tj-sf-clear]').prop('hidden', list.length===0);
    if(!list.length) return;
    list.forEach(function(s){
      var \$c=$('<span class="tj-sf-chip"></span>').append(document.createTextNode(s.label+' '));
      $('<button type="button" aria-label="Remove">&times;</button>')
        .attr('data-tj-sf-chip-remove','').attr('data-field',s.field).attr('data-value',s.value).appendTo(\$c);
      \$chips.append(\$c);
    });
    \$chips.append('<button type="button" class="tj-sf-chips__clear" data-tj-sf-chips-clear>Clear all</button>');
  }
  function syncMobileCount(){
    var n=activeSelections().length;
    var \$b=$('[data-tj-sf-mcount]');
    \$b.text(n).prop('hidden', n===0);
  }

  // ---- URL <-> inputs ----
  function syncUrl(){
    var params=new URLSearchParams();
    \$panel.find('[data-tj-sf-input]:checked').each(function(){ params.append(this.name, this.value); });
    var co=\$panel.find('[data-tj-sf-company]').val(); if(co) params.set('tjf_company', co);
    var so=\$panel.find('[data-tj-sf-sortfield]').val(); if(so && so!=='relevance') params.set('tjf_sort', so);
    var kw=\$form.find('input[name="search_keywords"]').val(); if(kw) params.set('search_keywords', kw);
    var qs=params.toString();
    var url=location.pathname+(qs?('?'+qs):'');
    try{ history.replaceState(null,'',url); }catch(e){}
  }
  function applyUrlToInputs(){
    var params=new URLSearchParams(location.search);
    if(![...params.keys()].length) return;
    \$panel.find('[data-tj-sf-input]').each(function(){
      // syncUrl() writes multi-select inputs under their bracketed name
      // (tjf_mode[]), so read both that and the stripped key to restore a
      // shared URL's checkboxes, not just single-select radios.
      var key=this.name.replace('[]','');
      var vals=params.getAll(this.name).concat(params.getAll(key));
      if(vals.indexOf(this.value)>-1) this.checked=true;
    });
    if(params.get('tjf_company')) \$panel.find('[data-tj-sf-company]').val(params.get('tjf_company'));
    if(params.get('tjf_sort')) \$panel.find('[data-tj-sf-sortfield]').val(params.get('tjf_sort'));
  }

  $(init);
})(jQuery);
JS;
}
