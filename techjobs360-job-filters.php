<?php
/**
 * Plugin Name: TechJobs360 Job Filters
 * Description: Real location / category / type filtering for the job board.
 *   Provides the [tj_job_search] landing shortcode so a URL like
 *   /find-jobs/?city=bengaluru lists EVERY Bengaluru job (paginated, indexable),
 *   and makes the WP Job Manager archive honour the same ?city / ?country /
 *   ?remote / ?job_listing_category / ?job_listing_type params — so clicking a
 *   location or category piles up matching jobs instead of running a keyword
 *   search over everything. Reads the _tj_job_city / _tj_job_country meta the
 *   scraper stores, with a _job_location LIKE fallback for older listings.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ── Register the scraper's location meta for REST ───────────────────────────
// Guarantees the _tj_* values the scraper and the backfill POST actually
// persist and are readable. _remote_position is WP Job Manager's own meta, so
// it is left untouched here.
add_action('init', 'tj_register_location_meta');
function tj_register_location_meta(): void {
    foreach (['_tj_job_country', '_tj_job_city', '_tj_workplace_type', '_tj_remote_scope'] as $key) {
        register_post_meta('job_listing', $key, [
            'type'          => 'string',
            'single'        => true,
            'show_in_rest'  => true,
            'auth_callback' => static function () { return current_user_can('edit_posts'); },
        ]);
    }
}

// ── Read & sanitize the filter params from the request ──────────────────────
// Accepts both our short names (?city, ?country, ?type) and the WP Job Manager
// / legacy menu names (?job_listing_category, ?search_location, ...).

function tj_filter_params(): array {
    $get = static function (array $keys): string {
        foreach ($keys as $k) {
            if (isset($_GET[$k]) && $_GET[$k] !== '') {
                return trim(wp_unslash($_GET[$k]));
            }
        }
        return '';
    };
    return [
        'city'    => sanitize_text_field($get(['city', 'tj_city', 'search_location', 'location'])),
        'country' => strtoupper(sanitize_text_field($get(['country', 'tj_country']))),
        'remote'  => sanitize_text_field($get(['remote', 'tj_remote'])),
        'category'=> sanitize_title($get(['category', 'job_listing_category'])),
        'type'    => sanitize_title($get(['type', 'job_listing_type'])),
        'q'       => sanitize_text_field($get(['q', 'search_keywords', 's'])),
    ];
}

function tj_has_any_filter(array $p): bool {
    foreach ($p as $v) {
        if ($v !== '') return true;
    }
    return false;
}

// ── Build WP_Query args for the active filter ───────────────────────────────

function tj_filter_query_args(int $paged = 1, int $per_page = 20): array {
    $p = tj_filter_params();

    $args = [
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => $per_page,
        'paged'          => max(1, $paged),
        'orderby'        => 'date',
        'order'          => 'DESC',
        'ignore_sticky_posts' => true,
    ];

    $meta_query = ['relation' => 'AND'];
    // Hide expired listings (mirrors the SEO plugin's noindex rule).
    $meta_query[] = [
        'relation' => 'OR',
        ['key' => '_job_expires', 'compare' => 'NOT EXISTS'],
        ['key' => '_job_expires', 'value' => date('Y-m-d'), 'compare' => '>=', 'type' => 'DATE'],
    ];

    if ($p['city'] !== '') {
        // Slugs like "new-york" -> "new york" so the LIKE matches stored text.
        $city_term = str_replace('-', ' ', $p['city']);
        $meta_query[] = [
            'relation' => 'OR',
            ['key' => '_tj_job_city',  'value' => $city_term, 'compare' => 'LIKE'],
            ['key' => '_job_location', 'value' => $city_term, 'compare' => 'LIKE'],
        ];
    }
    if ($p['country'] !== '') {
        $meta_query[] = ['key' => '_tj_job_country', 'value' => $p['country'], 'compare' => '='];
    }
    if ($p['remote'] === '1' || strtolower($p['remote']) === 'remote' || strtolower($p['remote']) === 'true') {
        $meta_query[] = ['key' => '_remote_position', 'value' => '1', 'compare' => '='];
    }
    $args['meta_query'] = $meta_query;

    $tax_query = ['relation' => 'AND'];
    if ($p['category'] !== '') {
        $tax_query[] = ['taxonomy' => 'job_listing_category', 'field' => 'slug', 'terms' => $p['category']];
    }
    if ($p['type'] !== '') {
        $tax_query[] = ['taxonomy' => 'job_listing_type', 'field' => 'slug', 'terms' => $p['type']];
    }
    if (count($tax_query) > 1) {
        $args['tax_query'] = $tax_query;
    }

    if ($p['q'] !== '') {
        $args['s'] = $p['q'];
    }
    return $args;
}

// ── Human-readable label for the active filter ──────────────────────────────

function tj_filter_label(): string {
    $p = tj_filter_params();
    $bits = [];
    if ($p['remote'] !== '') $bits[] = 'Remote';
    if ($p['category'] !== '') {
        $term = get_term_by('slug', $p['category'], 'job_listing_category');
        $bits[] = $term ? $term->name : ucwords(str_replace('-', ' ', $p['category']));
    }
    if ($p['type'] !== '') {
        $term = get_term_by('slug', $p['type'], 'job_listing_type');
        $bits[] = $term ? $term->name : ucwords(str_replace('-', ' ', $p['type']));
    }
    $label = trim(implode(' ', $bits)) . ' Jobs';
    if ($p['city'] !== '') {
        $label .= ' in ' . ucwords(str_replace('-', ' ', $p['city']));
    } elseif ($p['country'] !== '') {
        $names = ['IN' => 'India', 'US' => 'the USA', 'GB' => 'the UK', 'CA' => 'Canada',
                  'AU' => 'Australia', 'DE' => 'Germany', 'SG' => 'Singapore', 'AE' => 'the UAE'];
        $label .= ' in ' . ($names[$p['country']] ?? $p['country']);
    }
    if ($p['q'] !== '') {
        $label .= ' matching “' . $p['q'] . '”';
    }
    return trim(preg_replace('/\s+/', ' ', $label));
}

// ── Filter chips (quick links) ──────────────────────────────────────────────

function tj_filter_chips(): string {
    $base = remove_query_arg(['city', 'country', 'remote', 'category', 'type', 'q', 'paged']);

    $chip = static function (string $label, array $args) use ($base): string {
        $url = empty($args) ? $base : add_query_arg($args, $base);
        return '<a class="tjf-chip" href="' . esc_url($url) . '">' . esc_html($label) . '</a>';
    };

    $out  = '<div class="tjf-chips"><span class="tjf-chips-label">Popular:</span>';
    $out .= $chip('All', []);
    $out .= $chip('Remote', ['remote' => '1']);
    foreach (['Bengaluru', 'Hyderabad', 'Mumbai', 'Pune', 'Delhi', 'Chennai'] as $c) {
        $out .= $chip($c, ['city' => strtolower($c)]);
    }
    foreach (['India' => 'IN', 'USA' => 'US', 'UK' => 'GB'] as $name => $iso) {
        $out .= $chip($name, ['country' => $iso]);
    }
    // Top job categories that actually have listings.
    $terms = get_terms([
        'taxonomy' => 'job_listing_category', 'orderby' => 'count', 'order' => 'DESC',
        'number' => 6, 'hide_empty' => true,
    ]);
    if (!is_wp_error($terms)) {
        foreach ($terms as $t) {
            $out .= $chip($t->name, ['category' => $t->slug]);
        }
    }
    $out .= '</div>';
    return $out;
}

// ── The [tj_job_search] landing shortcode ───────────────────────────────────

add_shortcode('tj_job_search', 'tj_render_job_search');
function tj_render_job_search($atts = []): string {
    $atts = shortcode_atts(['per_page' => 20], $atts, 'tj_job_search');
    $paged = max(1, (int) (get_query_var('paged') ?: get_query_var('page') ?: ($_GET['paged'] ?? 1)));

    $q = new WP_Query(tj_filter_query_args($paged, (int) $atts['per_page']));

    ob_start();
    echo '<div class="tjf-wrap">';
    echo tj_filter_inline_css();
    echo tj_filter_chips();
    echo '<h2 class="tjf-heading">' . esc_html(tj_filter_label())
        . ' <span class="tjf-count">' . (int) $q->found_posts . '</span></h2>';

    if (!$q->have_posts()) {
        echo '<p class="tjf-empty">No matching jobs right now — try a broader filter or the “All” chip above.</p>';
    } else {
        echo '<div class="tjf-list">';
        while ($q->have_posts()) {
            $q->the_post();
            $pid     = get_the_ID();
            $company = get_post_meta($pid, '_company_name', true);
            $loc     = get_post_meta($pid, '_job_location', true);
            $remote  = get_post_meta($pid, '_remote_position', true) === '1';
            echo '<a class="tjf-card" href="' . esc_url(get_permalink()) . '">';
            echo '<span class="tjf-title">' . esc_html(get_the_title()) . '</span>';
            echo '<span class="tjf-meta">';
            if ($company) echo esc_html($company);
            if ($loc)     echo ' <span class="tjf-dot">·</span> ' . esc_html($loc);
            if ($remote)  echo ' <span class="tjf-badge">Remote</span>';
            echo '</span>';
            echo '<span class="tjf-date">' . esc_html(get_the_date()) . '</span>';
            echo '</a>';
        }
        echo '</div>';

        $links = paginate_links([
            'base'      => add_query_arg('paged', '%#%'),
            'format'    => '',
            'current'   => $paged,
            'total'     => (int) $q->max_num_pages,
            'mid_size'  => 2,
            'prev_text' => '‹ Prev',
            'next_text' => 'Next ›',
        ]);
        if ($links) {
            echo '<nav class="tjf-pagination">' . $links . '</nav>';
        }
    }
    wp_reset_postdata();
    echo '</div>';
    return ob_get_clean();
}

// ── Make the standard job archive honour the same params ────────────────────
// Belt-and-suspenders for sites whose /jobs/ is a real CPT archive (not the
// [jobs] shortcode). Only runs when a filter param is present, so default
// archive behaviour is never changed.

add_action('pre_get_posts', 'tj_filter_archive_query');
function tj_filter_archive_query($query): void {
    if (is_admin() || !$query->is_main_query()) {
        return;
    }
    $is_job_context = $query->is_post_type_archive('job_listing')
        || $query->is_tax(['job_listing_category', 'job_listing_type']);
    if (!$is_job_context) {
        return;
    }
    $p = tj_filter_params();
    if (!tj_has_any_filter($p)) {
        return; // leave the default archive alone
    }

    $args = tj_filter_query_args((int) ($query->get('paged') ?: 1));
    if (!empty($args['meta_query'])) {
        $existing = (array) $query->get('meta_query');
        $query->set('meta_query', $existing ? array_merge(['relation' => 'AND'], [$existing], [$args['meta_query']]) : $args['meta_query']);
    }
    if (!empty($args['tax_query'])) {
        $existing = (array) $query->get('tax_query');
        $query->set('tax_query', $existing ? array_merge(['relation' => 'AND'], [$existing], [$args['tax_query']]) : $args['tax_query']);
    }
    if (!empty($args['s'])) {
        $query->set('s', $args['s']);
    }
}

// ── Register query vars (lets pretty rewrites / templates read them) ────────

add_filter('query_vars', function (array $vars): array {
    foreach (['tj_city', 'tj_country', 'tj_remote'] as $v) {
        $vars[] = $v;
    }
    return $vars;
});

// ── Scoped styles for the landing shortcode ─────────────────────────────────

function tj_filter_inline_css(): string {
    static $printed = false;
    if ($printed) return '';
    $printed = true;
    return '<style id="tjf-styles">'
        . '.tjf-wrap{max-width:880px;margin:0 auto}'
        . '.tjf-chips{display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin:0 0 1.25rem}'
        . '.tjf-chips-label{font-size:.8rem;font-weight:700;color:#64748b;margin-right:.25rem}'
        . '.tjf-chip{display:inline-block;padding:5px 13px;border-radius:20px;background:#eef2ff;color:#1a73e8;'
        . 'font-size:.82rem;font-weight:600;text-decoration:none;line-height:1.5;transition:background .15s}'
        . '.tjf-chip:hover{background:#1a73e8;color:#fff}'
        . '.tjf-heading{font-size:1.3rem;font-weight:800;color:#0f172a;margin:.5rem 0 1rem}'
        . '.tjf-count{display:inline-block;margin-left:.4rem;padding:1px 9px;border-radius:14px;background:#dcfce7;'
        . 'color:#065f46;font-size:.85rem;font-weight:700;vertical-align:middle}'
        . '.tjf-list{display:flex;flex-direction:column;gap:.6rem}'
        . '.tjf-card{display:flex;flex-direction:column;gap:.2rem;padding:.95rem 1.1rem;border:1px solid #e5e7eb;'
        . 'border-radius:10px;background:#fff;text-decoration:none;transition:border-color .15s,box-shadow .15s}'
        . '.tjf-card:hover{border-color:#1a73e8;box-shadow:0 2px 10px rgba(26,115,232,.12)}'
        . '.tjf-title{font-size:1.02rem;font-weight:700;color:#0f172a}'
        . '.tjf-meta{font-size:.88rem;color:#475569}'
        . '.tjf-dot{color:#cbd5e1}'
        . '.tjf-badge{display:inline-block;margin-left:.3rem;padding:1px 8px;border-radius:12px;background:#d1fae5;'
        . 'color:#065f46;font-size:.74rem;font-weight:700}'
        . '.tjf-date{font-size:.78rem;color:#94a3b8}'
        . '.tjf-empty{padding:1.5rem;background:#f8fafc;border-radius:10px;color:#475569}'
        . '.tjf-pagination{display:flex;flex-wrap:wrap;gap:.35rem;margin:1.5rem 0 0}'
        . '.tjf-pagination .page-numbers{padding:6px 12px;border-radius:8px;border:1px solid #e5e7eb;'
        . 'text-decoration:none;color:#1a73e8;font-weight:600;font-size:.85rem}'
        . '.tjf-pagination .current{background:#1a73e8;color:#fff;border-color:#1a73e8}'
        . '@media(max-width:600px){.tjf-heading{font-size:1.12rem}}'
        // Dark mode (site toggles [data-theme="dark"])
        . '[data-theme="dark"] .tjf-heading,[data-theme="dark"] .tjf-title{color:#f1f5f9}'
        . '[data-theme="dark"] .tjf-card{background:#1e293b;border-color:#334155}'
        . '[data-theme="dark"] .tjf-meta{color:#cbd5e1}'
        . '[data-theme="dark"] .tjf-chip{background:#1e3a5f;color:#bfdbfe}'
        . '[data-theme="dark"] .tjf-empty{background:#1e293b;color:#cbd5e1}'
        . '</style>';
}
