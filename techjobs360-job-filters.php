<?php
/**
 * Plugin Name: TechJobs360 Job Filters (sidebar add-ons)
 * Description: Adds the filters the /jobs/ left sidebar is missing — Date posted, Work mode, Experience — in the theme's own sidebar link-list style, and filters the job_listing archive server-side via pre_get_posts. Does NOT duplicate the Category / Job type / Location sections the theme sidebar already has. GET-based, page-reload, no JS required.
 * Version: 3.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS (v3 — read before editing)
// ------------------------------------------------------------
// The /jobs/ archive layout is:
//   tj-archive-wrap
//     ├─ tj-archive-search   (top keyword/location/region form)
//     └─ tj-archive-layout
//         ├─ tj-sidebar      (LEFT filter sidebar — Category / Job type / Location)
//         └─ tj-jobs-main    (the listings)
//
// The theme's LEFT sidebar ALREADY filters by Category, Job type and Location
// (link lists with counts, navigating to taxonomy archives). Earlier versions
// of this plugin wrongly added a second, full filter panel up in the top search
// form — redundant and out of place. v3 instead adds ONLY the three facets the
// sidebar is missing — Date posted, Work mode, Experience — right inside
// tj-sidebar, styled exactly like the theme's existing sections (<h3> + <a>
// links with a <span class="count">), so it reads as one native sidebar.
//
// Each option is a link that toggles its filter on the CURRENT URL; the
// job_listing archive query is then narrowed in pre_get_posts. No checkboxes,
// no Apply button, no JS, no CSS fighting the theme — it behaves just like the
// Category/Location links already there.
//
// Work mode / Experience read _tj_work_mode / _tj_seniority meta (written by
// the scraper; back-fillable). An option with zero matching jobs is hidden, and
// a whole facet with no data doesn't render — so nothing shows up empty.
//
// DEPLOY: wp-content/mu-plugins/ (auto-active), then LiteSpeed → Purge All.
// Remove any older techjobs360-smart-filters.php / job-filters plugin first.
// ============================================================

if (!defined('TJF_POST_TYPE')) define('TJF_POST_TYPE', 'job_listing');
// Stable anchor: the sidebar's closing tag immediately followed by the results
// container. Matching only this (not the theme's last link) means it still works
// after techjobs360-location-sidebar.php has spliced its own section in first.
if (!defined('TJF_SIDEBAR_ANCHOR')) define('TJF_SIDEBAR_ANCHOR', '</aside><div class="tj-jobs-main">');

/**
 * Facets this plugin ADDS to the sidebar (the ones the theme lacks).
 * Category / Job type / Location are intentionally absent — the theme sidebar
 * already provides them, and duplicating them is exactly what v3 fixes.
 */
function tjf_facets() {
    return array(
        'tjf_fresh' => array(
            'label' => 'Date posted', 'kind' => 'date',
            'options' => array('1'=>'Last 24 hours','3'=>'Last 3 days','7'=>'Last week','14'=>'Last 2 weeks','30'=>'Last month'),
        ),
        'tjf_mode' => array(
            'label' => 'Work mode', 'kind' => 'meta', 'meta_key' => '_tj_work_mode',
            'options' => array('remote'=>'Remote','hybrid'=>'Hybrid','onsite'=>'On-site'),
        ),
        'tjf_exp' => array(
            'label' => 'Experience', 'kind' => 'meta', 'meta_key' => '_tj_seniority',
            'options' => array('fresher'=>'Fresher / Entry','junior'=>'Junior','mid'=>'Mid','senior'=>'Senior'),
        ),
    );
}

/** Current single-select value for a facet param, sanitised. */
function tjf_value($param) {
    if (empty($_GET[$param])) return '';
    $v = wp_unslash($_GET[$param]);
    if (is_array($v)) $v = reset($v);
    $v = trim((string) $v);
    return ($param === 'tjf_fresh') ? preg_replace('/[^0-9]/', '', $v) : sanitize_key($v);
}

/** True when any tjf_* facet is active in the request. */
function tjf_active() {
    return tjf_value('tjf_mode') !== '' || tjf_value('tjf_exp') !== '' || (int) tjf_value('tjf_fresh') > 0;
}

/** Apply the meta/date narrowing to a query object. */
function tjf_apply($q) {
    $meta = (array) $q->get('meta_query');
    foreach (array('tjf_mode'=>'_tj_work_mode', 'tjf_exp'=>'_tj_seniority') as $param => $key) {
        $val = tjf_value($param);
        if ($val !== '') $meta[] = array('key' => $key, 'value' => $val, 'compare' => '=');
    }
    if (count(array_filter($meta, 'is_array')) > 1 && empty($meta['relation'])) $meta['relation'] = 'AND';
    if ($meta) $q->set('meta_query', $meta);

    $fresh = (int) tjf_value('tjf_fresh');
    if ($fresh > 0) $q->set('date_query', array(array('after' => $fresh . ' days ago', 'inclusive' => true)));
}

// ============================================================
// FILTER the job listings. The /jobs/ page renders its list through a custom
// SECONDARY WP_Query (not the main query — confirmed live: tjf_* changed the
// counts on real taxonomy archives but not on /jobs/), so we narrow:
//   1. the main query on the job_listing post-type archive / job taxonomy
//      archives / a job search, AND
//   2. ANY job_listing query (incl. the theme's secondary /jobs/ loop) while a
//      tjf_* facet is active — gated on tjf_active() so normal browsing and
//      unrelated job_listing queries are never touched unless the user actually
//      clicked a facet.
// ============================================================
function tjf_pre_get_posts($q) {
    if (is_admin() || is_feed() || !tjf_active()) return;

    $pt = $q->get('post_type');
    $is_job_query = ($pt === TJF_POST_TYPE) || (is_array($pt) && in_array(TJF_POST_TYPE, $pt, true));

    $is_archive_main = $q->is_main_query() && (
        $q->is_post_type_archive(TJF_POST_TYPE)
        || $q->is_tax(array('job_listing_category','job_listing_region','job_listing_type'))
        || ($q->is_search() && $pt === TJF_POST_TYPE)
    );

    // The theme's /jobs/ listing is a secondary query with post_type=job_listing.
    $is_secondary_job_loop = $is_job_query && !$q->is_main_query() && !$q->is_singular();

    if (!$is_archive_main && !$is_secondary_job_loop) return;
    tjf_apply($q);
}
add_action('pre_get_posts', 'tjf_pre_get_posts');

// Belt-and-braces: if any list IS the WP Job Manager [jobs] shortcode, narrow it too.
function tjf_shortcode($args) {
    if (!tjf_active()) return $args;
    $meta = !empty($args['meta_query']) ? (array) $args['meta_query'] : array();
    foreach (array('tjf_mode'=>'_tj_work_mode','tjf_exp'=>'_tj_seniority') as $param=>$key) {
        $val = tjf_value($param);
        if ($val !== '') $meta[] = array('key'=>$key,'value'=>$val,'compare'=>'=');
    }
    if ($meta) { if (count(array_filter($meta,'is_array'))>1 && empty($meta['relation'])) $meta['relation']='AND'; $args['meta_query']=$meta; }
    $fresh = (int) tjf_value('tjf_fresh');
    if ($fresh > 0) $args['date_query'] = array(array('after'=>$fresh.' days ago','inclusive'=>true));
    return $args;
}
add_filter('job_manager_get_listings', 'tjf_shortcode', 20);

// ============================================================
// RENDER the missing facets into the theme's left sidebar.
// ============================================================
function tjf_meta_counts($meta_key) {
    global $wpdb;
    $rows = $wpdb->get_results($wpdb->prepare(
        "SELECT pm.meta_value AS v, COUNT(*) AS c
           FROM {$wpdb->postmeta} pm JOIN {$wpdb->posts} p ON p.ID = pm.post_id
          WHERE pm.meta_key = %s AND p.post_type = %s AND p.post_status = 'publish'
            AND pm.meta_value <> '' GROUP BY pm.meta_value", $meta_key, TJF_POST_TYPE));
    $out = array();
    foreach ((array) $rows as $r) $out[(string) $r->v] = (int) $r->c;
    return $out;
}

/** Toggle a single-select facet param on the current URL (selecting it again clears it). */
function tjf_link($param, $value, $active) {
    $base = home_url(add_query_arg(array()));            // current URL incl. query
    $url  = $active ? remove_query_arg($param, $base) : add_query_arg($param, $value, $base);
    return esc_url($url);
}

function tjf_render_sections() {
    $out = '';
    foreach (tjf_facets() as $param => $facet) {
        $current = tjf_value($param);
        $rows = array();

        if ($facet['kind'] === 'meta') {
            $counts = tjf_meta_counts($facet['meta_key']);
            foreach ($facet['options'] as $v => $label) {
                if (empty($counts[$v])) continue;          // hide options with no jobs
                $rows[] = array($v, $label, $counts[$v]);
            }
        } else {                                            // date — no counts
            foreach ($facet['options'] as $v => $label) $rows[] = array($v, $label, null);
        }
        if (!$rows) continue;                               // hide an empty facet entirely

        $links = '';
        foreach ($rows as $r) {
            list($v, $label, $count) = $r;
            $active = ($current === (string) $v);
            $cnt = $count !== null ? ' <span class="count">' . esc_html(number_format_i18n($count)) . '</span>' : '';
            $links .= '<a href="' . tjf_link($param, $v, $active) . '" class="tjf-link' . ($active ? ' active' : '') . '">'
                   .  esc_html($label) . $cnt . '</a>';
        }
        $out .= '<h3 class="tjf-h3">' . esc_html($facet['label']) . '</h3>' . $links;
    }
    return $out;
}

// ============================================================
// INJECT the sections into the sidebar via JavaScript.
// ------------------------------------------------------------
// Why JS, not an output-buffer splice: techjobs360-location-sidebar.php already
// output-buffers and rewrites the same sidebar anchor, and LiteSpeed/Perfmatters
// add their own buffers + HTML minification. That made a second str_replace
// splice unreliable (it silently no-op'd — the sections never appeared). A tiny
// DOM insert into .tj-sidebar is deterministic regardless of buffer order,
// minification, or which other plugin touched the markup. The options are still
// real links that filter via the URL (pre_get_posts), so a crawler/no-JS visitor
// still gets fully working filtered pages by URL — only the sidebar UI is JS-built.
// ============================================================
function tjf_assets() {
    if (is_admin()) return;

    // Inherit the theme's .tj-sidebar a / .count styling; only add heading
    // spacing + an active-state highlight.
    wp_register_style('tjf', false, array(), '4.0.0');
    wp_enqueue_style('tjf');
    wp_add_inline_style('tjf', <<<CSS
.tj-sidebar h3.tjf-h3{margin-top:18px}
.tj-sidebar a.tjf-link{display:flex;align-items:center;justify-content:space-between;gap:8px}
.tj-sidebar a.tjf-link.active{font-weight:700}
.tj-sidebar a.tjf-link.active::before{content:"\\2713\\00a0";color:#3b82f6}
CSS);

    $sections = tjf_render_sections();
    if ($sections === '') return;   // nothing to add (no data) → don't load JS

    wp_register_script('tjf', false, array(), '4.0.0', true);
    wp_enqueue_script('tjf');
    $json = wp_json_encode(array('html' => $sections));
    wp_add_inline_script('tjf', <<<JS
(function(){
  var D = $json;
  if(!D || !D.html) return;
  function go(){
    var sb = document.querySelector('.tj-sidebar');
    if(sb && !sb.querySelector('.tjf-h3')) sb.insertAdjacentHTML('beforeend', D.html);
  }
  if(document.readyState !== 'loading') go();
  else document.addEventListener('DOMContentLoaded', go);
})();
JS);
}
add_action('wp_enqueue_scripts', 'tjf_assets', 20);
