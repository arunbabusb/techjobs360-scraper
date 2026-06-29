<?php
/**
 * Plugin Name: TechJobs360 Job Filters (archive-native)
 * Description: A working, best-practice faceted filter for the TechJobs360 /jobs/ archive. Injects a Category / Location / Job type / Date posted / Work mode / Experience filter panel into the theme's own search form and filters the job_listing archive server-side via pre_get_posts. GET-based and page-reload — no dependency on WP Job Manager's shortcode AJAX hooks (which this theme's custom archive does not fire), so it actually renders and actually filters. Progressive JS adds auto-apply, active-filter chips and a mobile drawer.
 * Version: 2.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// WHY THIS EXISTS (read before editing)
// ------------------------------------------------------------
// The /jobs/ page is NOT the WP Job Manager [jobs] shortcode. It is the
// job_listing POST TYPE ARCHIVE, rendered by the TJ360 theme with a custom
// GET form:  <form class="tj-archive-search" method="get" action="/jobs/">
// containing search_keywords / search_location / filter_by_region.
//
// Because it is a custom form, WP Job Manager's filter hooks
// (job_manager_job_filters_*) NEVER FIRE here, and WPJM add-ons (Tags,
// Locations, …) cannot surface their controls on it. Verified live:
//   - activating Tags added 0 controls, the taxonomy had 0 terms, and
//     ?job_listing_tag=x returned the identical page (no filtering at all).
// So the only thing that actually works on this archive is:
//   1. RENDER: inject our controls into the theme's existing GET form so they
//      submit with it (output-buffer splice — the same proven technique
//      techjobs360-location-sidebar.php already uses on this exact theme).
//   2. FILTER: read the submitted values in pre_get_posts and narrow the main
//      job_listing query. GET + page reload = bulletproof, no AJAX fragility.
//
// Facets are built ONLY on data that already exists, so it works on day one:
//   - Category   → job_listing_category   (taxonomy, populated by the scraper)
//   - Location   → job_listing_region     (taxonomy, populated by the scraper)
//   - Job type   → job_listing_type       (taxonomy, populated by the scraper)
//   - Date posted→ post_date               (always present)
//   - Work mode  → _tj_work_mode meta      (auto-shows once present)
//   - Experience → _tj_seniority meta      (auto-shows once present)
// A facet with no live options hides itself — nothing renders empty.
//
// DEPLOY: drop this file in wp-content/mu-plugins/ (auto-active), then
// LiteSpeed Cache → Purge All. No other step.
// ============================================================

if (!defined('TJF_ARCHIVE_FORM')) define('TJF_ARCHIVE_FORM', 'tj-archive-search');
if (!defined('TJF_POST_TYPE'))    define('TJF_POST_TYPE', 'job_listing');

/** Single source of truth for every facet (render + query both read this). */
function tjf_facets() {
    static $f = null;
    if ($f !== null) return $f;
    $f = array(
        'fresh' => array(
            'param' => 'tjf_fresh', 'label' => 'Date posted', 'kind' => 'date', 'single' => true,
            'options' => array('1'=>'Last 24 hours','3'=>'Last 3 days','7'=>'Last week','14'=>'Last 2 weeks','30'=>'Last month'),
        ),
        'cat' => array(
            'param' => 'tjf_cat', 'label' => 'Category', 'kind' => 'tax',
            'taxonomy' => 'job_listing_category', 'more' => 6,
        ),
        'type' => array(
            'param' => 'tjf_type', 'label' => 'Job type', 'kind' => 'tax',
            'taxonomy' => 'job_listing_type', 'more' => 6,
        ),
        'region' => array(
            'param' => 'tjf_region', 'label' => 'Location', 'kind' => 'tax',
            'taxonomy' => 'job_listing_region', 'hierarchical' => true, 'more' => 6,
        ),
        'mode' => array(
            'param' => 'tjf_mode', 'label' => 'Work mode', 'kind' => 'meta',
            'meta_key' => '_tj_work_mode',
            'options' => array('remote'=>'Remote','hybrid'=>'Hybrid','onsite'=>'On-site'),
        ),
        'exp' => array(
            'param' => 'tjf_exp', 'label' => 'Experience', 'kind' => 'meta',
            'meta_key' => '_tj_seniority',
            'options' => array('fresher'=>'Fresher / Entry','junior'=>'Junior','mid'=>'Mid','senior'=>'Senior'),
        ),
    );
    return $f;
}

// ------------------------------------------------------------
// READ the current selection from the request (GET).
// ------------------------------------------------------------
function tjf_selected($key) {
    $f = tjf_facets();
    if (!isset($f[$key])) return array();
    $facet = $f[$key];
    $raw = isset($_GET[$facet['param']]) ? wp_unslash($_GET[$facet['param']]) : array();
    if (!is_array($raw)) $raw = array($raw);
    $out = array();
    foreach ($raw as $v) {
        if (!is_scalar($v)) continue;
        $v = trim((string) $v);
        if ($v === '') continue;
        if ($facet['kind'] === 'tax')       $out[] = sanitize_title($v);
        elseif ($facet['kind'] === 'date')  $out[] = preg_replace('/[^0-9]/', '', $v);
        else                                $out[] = sanitize_key($v);
    }
    $out = array_values(array_unique(array_filter($out, 'strlen')));
    if (!empty($facet['single']) && count($out) > 1) $out = array(reset($out));
    return $out;
}

function tjf_sort() {
    $s = isset($_GET['tjf_sort']) ? sanitize_key((string) wp_unslash($_GET['tjf_sort'])) : '';
    return in_array($s, array('newest','oldest'), true) ? $s : '';
}

function tjf_has_selection() {
    foreach (array_keys(tjf_facets()) as $k) if (tjf_selected($k)) return true;
    return tjf_sort() !== '';
}

// ============================================================
// FILTER the job_listing archive query (the part that makes it WORK).
// ============================================================
function tjf_pre_get_posts($q) {
    if (is_admin() || !$q->is_main_query()) return;

    $is_jobs = $q->is_post_type_archive(TJF_POST_TYPE)
        || $q->is_tax(array('job_listing_category','job_listing_region','job_listing_type'))
        || ($q->is_search() && $q->get('post_type') === TJF_POST_TYPE);
    if (!$is_jobs) return;

    // ---- tax_query (append, never clobber an existing taxonomy archive) ----
    $tax = (array) $q->get('tax_query');
    foreach (array('cat','type','region') as $k) {
        $sel = tjf_selected($k);
        if (!$sel) continue;
        $facet = tjf_facets()[$k];
        $tax[] = array(
            'taxonomy'         => $facet['taxonomy'],
            'field'            => 'slug',
            'terms'            => $sel,
            'operator'         => 'IN',
            'include_children' => !empty($facet['hierarchical']),
        );
    }
    if (count(array_filter($tax, 'is_array')) > 1 && empty($tax['relation'])) $tax['relation'] = 'AND';
    if ($tax) $q->set('tax_query', $tax);

    // ---- meta_query (work mode / experience) ----
    $meta = (array) $q->get('meta_query');
    foreach (array('mode','exp') as $k) {
        $sel = tjf_selected($k);
        if (!$sel) continue;
        $meta[] = array('key' => tjf_facets()[$k]['meta_key'], 'value' => $sel, 'compare' => 'IN');
    }
    if (count(array_filter($meta, 'is_array')) > 1 && empty($meta['relation'])) $meta['relation'] = 'AND';
    if ($meta) $q->set('meta_query', $meta);

    // ---- date_query (freshness) ----
    $fresh = tjf_selected('fresh');
    if ($fresh) {
        $days = (int) $fresh[0];
        if ($days > 0) $q->set('date_query', array(array('after' => $days . ' days ago', 'inclusive' => true)));
    }

    // ---- sort (keep featured/menu_order first, then chosen date order) ----
    $sort = tjf_sort();
    if ($sort) $q->set('orderby', array('menu_order' => 'ASC', 'date' => $sort === 'newest' ? 'DESC' : 'ASC'));
}
add_action('pre_get_posts', 'tjf_pre_get_posts');

// Fallback: if any page DOES use the [jobs] shortcode, filter it too (harmless
// elsewhere — reuses the exact same selection).
function tjf_shortcode_listings($args) {
    $tax = !empty($args['tax_query']) ? (array) $args['tax_query'] : array();
    foreach (array('cat','type','region') as $k) {
        $sel = tjf_selected($k);
        if (!$sel) continue;
        $facet = tjf_facets()[$k];
        $tax[] = array('taxonomy'=>$facet['taxonomy'],'field'=>'slug','terms'=>$sel,'operator'=>'IN','include_children'=>!empty($facet['hierarchical']));
    }
    if ($tax) { if (count(array_filter($tax,'is_array'))>1 && empty($tax['relation'])) $tax['relation']='AND'; $args['tax_query']=$tax; }
    $meta = !empty($args['meta_query']) ? (array) $args['meta_query'] : array();
    foreach (array('mode','exp') as $k) {
        $sel = tjf_selected($k);
        if ($sel) $meta[] = array('key'=>tjf_facets()[$k]['meta_key'],'value'=>$sel,'compare'=>'IN');
    }
    if ($meta) { if (count(array_filter($meta,'is_array'))>1 && empty($meta['relation'])) $meta['relation']='AND'; $args['meta_query']=$meta; }
    $fresh = tjf_selected('fresh');
    if ($fresh && (int)$fresh[0] > 0) $args['date_query'] = array(array('after'=>(int)$fresh[0].' days ago','inclusive'=>true));
    if (tjf_has_selection()) add_filter('job_manager_get_listings_custom_filter', '__return_true');
    return $args;
}
add_filter('job_manager_get_listings', 'tjf_shortcode_listings', 20);

// ============================================================
// RENDER the panel + splice it into the theme's GET form.
// ============================================================
function tjf_buffer_start() {
    if (is_admin() || is_feed() || wp_doing_ajax()) return;
    if (defined('REST_REQUEST') && REST_REQUEST) return;
    if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'GET') return;
    ob_start('tjf_inject');
}
add_action('template_redirect', 'tjf_buffer_start', 1);

/** Splice the panel in just before the </form> that closes tj-archive-search. */
function tjf_inject($html) {
    if (!is_string($html) || $html === '' || strpos($html, TJF_ARCHIVE_FORM) === false) return $html;
    $panel = tjf_render_panel();
    if ($panel === '') return $html;
    $start = strpos($html, TJF_ARCHIVE_FORM);
    $close = strpos($html, '</form>', $start);   // forms can't nest → first close is ours
    if ($close === false) return $html;
    return substr($html, 0, $close) . $panel . substr($html, $close);
}

/** Taxonomy terms (with real counts), capped, count-ordered. */
function tjf_terms($taxonomy, $hierarchical = false) {
    if (!taxonomy_exists($taxonomy)) return array();
    $terms = get_terms(array(
        'taxonomy' => $taxonomy, 'hide_empty' => true, 'pad_counts' => $hierarchical,
        'number' => 300, 'orderby' => $hierarchical ? 'name' : 'count', 'order' => $hierarchical ? 'ASC' : 'DESC',
    ));
    return is_wp_error($terms) ? array() : $terms;
}

/** Distinct meta values that actually exist (so empty facets stay hidden), with counts. */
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

function tjf_render_panel() {
    static $done = false;
    if ($done) return '';                 // only once per page
    $done = true;

    $facets = tjf_facets();
    $groups = '';

    foreach ($facets as $key => $facet) {
        $sel  = tjf_selected($key);
        $name = !empty($facet['single']) ? $facet['param'] : $facet['param'] . '[]';
        $itype = !empty($facet['single']) ? 'radio' : 'checkbox';
        $rows = array();

        if ($facet['kind'] === 'tax') {
            foreach (tjf_terms($facet['taxonomy'], !empty($facet['hierarchical'])) as $t) {
                $rows[] = array('v'=>$t->slug,'l'=>$t->name,'c'=>(int)$t->count,'child'=>(!empty($facet['hierarchical']) && $t->parent));
            }
        } elseif ($facet['kind'] === 'meta') {
            $counts = tjf_meta_counts($facet['meta_key']);
            foreach ($facet['options'] as $v => $l) if (!empty($counts[$v])) $rows[] = array('v'=>$v,'l'=>$l,'c'=>$counts[$v],'child'=>false);
        } else { // date — no counts (cheap + always relevant)
            foreach ($facet['options'] as $v => $l) $rows[] = array('v'=>$v,'l'=>$l,'c'=>null,'child'=>false);
        }
        if (!$rows) continue;             // hide empty facet entirely

        $more = isset($facet['more']) ? (int) $facet['more'] : 0;
        $opts = '';
        foreach ($rows as $i => $r) {
            $checked = in_array($r['v'], $sel, true);
            $hide = ($more && $i >= $more && !$checked) ? ' tjf-more' : '';
            $cnt  = $r['c'] !== null ? '<span class="tjf-c">'.esc_html(number_format_i18n($r['c'])).'</span>' : '';
            $opts .= '<label class="tjf-opt'.($r['child']?' tjf-child':'').$hide.'"'.($hide?' hidden':'').'>'
                  .  '<input type="'.$itype.'" name="'.esc_attr($name).'" value="'.esc_attr($r['v']).'"'.($checked?' checked':'').'> '
                  .  '<span class="tjf-l">'.esc_html($r['l']).'</span>'.$cnt.'</label>';
        }
        if ($more && count($rows) > $more) $opts .= '<button type="button" class="tjf-showmore">Show all</button>';

        $groups .= '<div class="tjf-group" data-tjf-group="'.esc_attr($key).'">'
                .  '<button type="button" class="tjf-gh" aria-expanded="true">'.esc_html($facet['label']).'<i></i></button>'
                .  '<div class="tjf-opts">'.$opts.'</div></div>';
    }

    if ($groups === '') return '';
    $clear = esc_url(get_post_type_archive_link(TJF_POST_TYPE) ?: home_url('/jobs/'));
    $active = tjf_has_selection();

    return '<div class="tjf" data-tjf>'
        . '<div class="tjf-bar"><button type="button" class="tjf-toggle" data-tjf-toggle>'
        . '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18M6 12h12M10 19h4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg> Filters</button>'
        . ($active ? '<a class="tjf-clear" href="'.$clear.'">Clear all</a>' : '')
        . '</div>'
        . '<div class="tjf-panel">'.$groups
        . '<div class="tjf-actions"><button type="submit" class="tjf-apply">Apply filters</button>'
        . '<a class="tjf-clear2" href="'.$clear.'">Reset</a></div>'
        . '</div></div>';
}

// ============================================================
// ASSETS (inline; single-file drop-in). JS is pure enhancement — the panel
// already works as a plain GET form with the "Apply filters" button if JS is off.
// ============================================================
function tjf_assets() {
    if (is_admin()) return;
    wp_register_style('tjf', false, array(), '2.0.0'); wp_enqueue_style('tjf');
    wp_add_inline_style('tjf', tjf_css());
    wp_register_script('tjf', false, array('jquery'), '2.0.0', true); wp_enqueue_script('tjf');
    wp_add_inline_script('tjf', tjf_js());
}
add_action('wp_enqueue_scripts', 'tjf_assets', 20);

function tjf_css() {
    // High-specificity + targeted !important so the panel can't be hijacked by
    // the theme's flex/grid form layout or its purple <button> styling. Renders
    // as a clean, full-width, single-column filter list (no inner scrollbars),
    // styled for the site's dark archive without depending on prefers-color-scheme.
    return <<<CSS
.tjf{display:block!important;width:100%!important;flex:1 1 100%!important;grid-column:1/-1!important;
  clear:both;float:none;margin:18px 0 8px;font-size:14px;line-height:1.4;color:#e5e7eb}
.tjf,.tjf *{box-sizing:border-box}
.tjf button{font:inherit}
.tjf-gh,.tjf-showmore,.tjf-toggle,.tjf-chip>button{background:transparent!important;border:0!important;
  box-shadow:none!important;color:inherit!important;margin:0;padding:0;cursor:pointer;text-transform:none!important;
  letter-spacing:normal!important;border-radius:0!important;min-height:0!important;width:auto!important;font-weight:inherit}
.tjf-bar{display:flex!important;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:10px}
.tjf-toggle{display:inline-flex!important;align-items:center;gap:7px;background:rgba(255,255,255,.06)!important;
  border:1px solid rgba(255,255,255,.16)!important;border-radius:9px!important;padding:9px 13px!important;
  width:auto!important;font-weight:600!important;color:#fff!important}
.tjf-clear,.tjf-clear2{color:#93c5fd!important;font-weight:600;text-decoration:none;font-size:13px}
.tjf-clear:hover,.tjf-clear2:hover{text-decoration:underline}
.tjf-panel{display:block!important;padding:2px 0}
.tjf-group{display:block;border-top:1px solid rgba(255,255,255,.10);padding:11px 0}
.tjf-group:first-child{border-top:0}
.tjf-gh{display:flex!important;align-items:center;justify-content:space-between;width:100%!important;
  text-align:left;font-weight:700!important;font-size:13px!important;letter-spacing:.02em!important;
  text-transform:uppercase!important;color:#fff!important;padding:2px 0!important}
.tjf-gh i{flex:0 0 auto;border:solid #9aa6b8;border-width:0 2px 2px 0;padding:3px;margin-left:10px;
  transform:rotate(45deg);transition:transform .15s}
.tjf-gh[aria-expanded="false"] i{transform:rotate(-45deg)}
.tjf-opts{display:block!important;margin-top:8px;max-height:none!important;overflow:visible!important}
.tjf-opts[hidden]{display:none!important}
.tjf-opt{display:flex!important;align-items:center;gap:10px;padding:5px 2px;cursor:pointer;color:#cbd5e1}
.tjf-opt:hover{color:#fff}
.tjf-opt input{width:16px;height:16px;accent-color:#3b82f6;flex:0 0 auto;margin:0;cursor:pointer}
.tjf-child{padding-left:24px;opacity:.92}
.tjf-l{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tjf-c{flex:0 0 auto;color:#8b97a8;font-size:12px;font-variant-numeric:tabular-nums}
.tjf-showmore{color:#93c5fd!important;font-weight:600!important;font-size:13px;margin-top:5px;display:inline-block}
.tjf-showmore:hover{text-decoration:underline}
.tjf-actions{display:flex!important;gap:16px;align-items:center;margin-top:14px;padding-top:13px;
  border-top:1px solid rgba(255,255,255,.10)}
.tjf-apply{background:#2563eb!important;color:#fff!important;border:0!important;border-radius:9px!important;
  padding:11px 22px!important;font-weight:700!important;font-size:14px!important;width:auto!important;cursor:pointer}
.tjf-apply:hover{filter:brightness(1.08)}
.tjf-chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}
.tjf-chip{display:inline-flex;align-items:center;gap:6px;background:rgba(59,130,246,.18);
  border:1px solid rgba(59,130,246,.45);color:#dbeafe;border-radius:999px;padding:3px 6px 3px 11px;font-size:12px}
.tjf-chip>button{font-size:16px!important;line-height:1;opacity:.85}
.tjf-chip>button:hover{opacity:1}
@media(max-width:880px){.tjf-panel{display:none!important}.tjf.is-open .tjf-panel{display:block!important}}
@media(min-width:881px){.tjf-toggle{display:none!important}}
CSS;
}

function tjf_js() {
    return <<<'JS'
(function($){
  function init(){
    var $tjf=$('.tjf[data-tjf]'); if(!$tjf.length) return;
    var $form=$tjf.closest('form');
    // Auto-apply on change (best-practice instant filtering); button still works if JS slow.
    $tjf.on('change','input[type=checkbox],input[type=radio]',function(){ if($form.length) $form.submit(); });
    // Collapsible groups.
    $tjf.on('click','.tjf-gh',function(){var x=$(this).attr('aria-expanded')==='true';$(this).attr('aria-expanded',x?'false':'true');$(this).next('.tjf-opts').prop('hidden',x);});
    // Show all.
    $tjf.on('click','.tjf-showmore',function(){$(this).siblings('.tjf-more').prop('hidden',false).removeClass('tjf-more');$(this).remove();});
    // Mobile drawer toggle.
    $tjf.on('click','[data-tjf-toggle]',function(){$tjf.toggleClass('is-open');});
    // Active-filter chips (built from checked inputs), each removes + re-submits.
    var checked=$tjf.find('input:checked');
    if(checked.length){
      var $chips=$('<div class="tjf-chips"></div>');
      checked.each(function(){
        var lbl=$(this).closest('.tjf-opt').find('.tjf-l').text();
        var $c=$('<span class="tjf-chip"></span>').text(lbl+' ');
        var inp=this;
        $('<button type="button" aria-label="Remove">&times;</button>').on('click',function(){$(inp).prop('checked',false);if($form.length)$form.submit();}).appendTo($c);
        $chips.append($c);
      });
      $tjf.find('.tjf-bar').after($chips);
    }
  }
  $(init);
})(jQuery);
JS;
}
