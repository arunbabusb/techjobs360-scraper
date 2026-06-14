<?php
/**
 * Plugin Name: FSPoster – WP Job Manager Bridge
 * Description: Exposes hidden WP Job Manager meta fields as public aliases so FSPoster can read them via {custom_field_*} template tags. Generates a clean plain-text summary (fsp_summary) and backfills empty post excerpts so FSPoster never falls back to raw CSS/JSON content. Auto-syncs on activation and daily via cron.
 * Version: 1.6.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// FIELD MAP
// WP Job Manager stores these with a leading underscore, making
// them "hidden" and invisible to FSPoster's {custom_field_*} tags.
// We copy values to plain-name public aliases on every save.
// ============================================================
define('FSWJM_FIELD_MAP', [
    // alias               => [ meta key,          fallback if empty          ]
    'fsp_employer'         => [ '_company_name',   'A Leading Tech Company'   ],
    'fsp_location'         => [ '_job_location',   'Remote'                   ],
    'fsp_apply_url'        => [ '_application',    ''                         ],
    'fsp_deadline'         => [ '_job_expires',    ''                         ],
    // Backward-compat aliases: some FS Poster templates were set up with these
    // names before the fsp_* convention. Keeping them populated means both
    // {custom_field_cf_company_name} and {custom_field_fsp_employer} resolve.
    'cf_company_name'      => [ '_company_name',   'A Leading Tech Company'   ],
    'cf_job_location'      => [ '_job_location',   'Remote'                   ],
]);

// ============================================================
// REGISTER meta fields as REST-accessible so scraper can set them
// ============================================================
add_action('init', 'fswjm_register_meta');
function fswjm_register_meta(): void {
    $fields = [
        '_company_name', '_job_location', '_application', '_job_expires', '_filled',
        // Primary public aliases (used in recommended templates)
        'fsp_employer', 'fsp_location', 'fsp_apply_url', 'fsp_deadline', 'fsp_summary',
        // Backward-compat aliases kept in sync for older FS Poster templates
        'cf_company_name', 'cf_job_location',
    ];
    foreach ($fields as $key) {
        register_post_meta('job_listing', $key, [
            'show_in_rest'  => true,
            'single'        => true,
            'type'          => 'string',
            'auth_callback' => function () { return current_user_can('edit_posts'); },
        ]);
    }
}

// ============================================================
// SYNC: copy hidden fields → public aliases on every job save
// Also extracts from post content when meta is empty (scraper
// embeds "Company: X" / "Location: X" in the post body)
// ============================================================

add_action('save_post_job_listing', 'fswjm_sync_fields', 20, 1);

function fswjm_sync_fields(int $post_id): void {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) {
        return;
    }

    // Fill _company_name / _job_location from post content if meta is empty
    fswjm_backfill_meta_from_content($post_id);

    foreach (FSWJM_FIELD_MAP as $alias => $cfg) {
        [$source, $fallback] = $cfg;
        $value = get_post_meta($post_id, $source, true) ?: $fallback;
        // Employer fields sometimes capture a "Name Location: X Region: Y" run
        // from the WP Automation Pro body — keep only the company name.
        if ($alias === 'fsp_employer' || $alias === 'cf_company_name') {
            $value = trim(preg_split('/\b(?:Location|Region|Source|Apply)\b\s*:?/i', $value)[0]);
            $value = preg_replace('/[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]/u', '', $value);
            $value = trim($value, " :-•|") ?: $fallback;
        }
        update_post_meta($post_id, $alias, $value);
    }

    fswjm_sync_summary($post_id);
    update_option('fswjm_last_sync', time());
}

/**
 * Build a clean plain-text summary for social posts and store it as
 * fsp_summary. Also backfills the post_excerpt DB column when empty —
 * FSPoster reads post_excerpt directly from the database, and when it is
 * empty it falls back to raw post content, which for scraped jobs starts
 * with <style> CSS and JSON-LD — the source of the gibberish social posts.
 */
function fswjm_sync_summary(int $post_id): void {
    $post = get_post($post_id);
    if (!$post) return;

    // The scraper writes a cleaner summary (built from the raw description)
    // via REST — never clobber it with the content-derived fallback.
    $existing = (string) get_post_meta($post_id, 'fsp_summary', true);
    $summary  = $existing !== '' ? $existing : fswjm_build_summary($post);
    if ($summary === '') return;

    if ($existing === '') {
        update_post_meta($post_id, 'fsp_summary', $summary);
    }

    if (trim((string) $post->post_excerpt) === '') {
        global $wpdb;
        // Direct column update: wp_update_post would re-fire save_post_job_listing
        $wpdb->update($wpdb->posts, ['post_excerpt' => $summary], ['ID' => $post_id]);
        clean_post_cache($post_id);
    }
}

function fswjm_build_summary(WP_Post $post): string {
    // Prefer the job-description block the poster wraps the real text in;
    // this skips the header card (company/badges) and skills tags.
    // Handles both the scraper (tjobs-description) and WP Automation Pro
    // (tj360-description) post formats.
    $source = $post->post_content;
    if (preg_match('#<div class="(?:tjobs|tj360)-description">(.+?)</div>#s', $source, $m)) {
        $source = $m[1];
    }

    // wp_strip_all_tags(true) removes <style>/<script> blocks INCLUDING contents
    $text = wp_strip_all_tags($source, true);
    $text = preg_replace('/https?:\/\/\S+|\S+@\S+\.\S+/', '', $text);          // URLs, emails
    $text = preg_replace('/[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]/u', '', $text); // emoji

    // WP Automation Pro embeds a "Company: X Location: Y Region: Z Source: W
    // Apply Now Job Description ..." header in the body. Drop everything up to
    // and including the "Job Description" marker so the real text starts clean.
    if (preg_match('/Job Description\*?\s*[:\-]?\s*/i', $text, $m, PREG_OFFSET_CAPTURE)) {
        $text = substr($text, $m[0][1] + strlen($m[0][0]));
    }
    // Strip any leading Company/Location/Region/Source/Apply label runs
    $text = preg_replace('/^(?:\s*(?:Company|Location|Region|Source|Apply(?:\s*Now)?)\s*:?[^\n]*?(?=\s(?:Company|Location|Region|Source|Apply|[A-Z][a-z])))+/i', '', $text);
    $text = preg_replace('/^(Company|Location|Apply(\s+now)?)[:\s]+[^\n.]+[.\n]/im', '', $text);
    $text = preg_replace('/\*Remote Position\*/i', '', $text);
    $text = trim(preg_replace('/\s+/', ' ', $text));

    if ($text === '') return '';
    if (mb_strlen($text) <= 240) return $text;
    $cut = mb_substr($text, 0, 237);
    $sp  = mb_strrpos($cut, ' ');
    if ($sp !== false) $cut = mb_substr($cut, 0, $sp);
    return $cut . '…';
}

function fswjm_backfill_meta_from_content(int $post_id): void {
    $post = get_post($post_id);
    if (!$post) return;
    $content = wp_strip_all_tags($post->post_content);

    // Extract "Company: X" pattern the poster embeds in content. Stop the
    // capture at the next label (Location/Region/Source/Apply) or any emoji,
    // otherwise the WP Automation Pro run-on body bleeds "Location: ..." into
    // the company name.
    if (empty(get_post_meta($post_id, '_company_name', true))) {
        if (preg_match('/Company[:\s]+(.+?)(?=\s*(?:Location|Region|Source|Apply|[\x{1F300}-\x{1FFFF}])|$)/u', $content, $m)) {
            $company = trim(preg_replace('/[\x{1F300}-\x{1FFFF}]/u', '', $m[1]));
            if ($company) update_post_meta($post_id, '_company_name', $company);
        }
    }

    // Extract "Location: Argentina" pattern
    if (empty(get_post_meta($post_id, '_job_location', true))) {
        if (preg_match('/Location[:\s]+([^\n\r🌍🚀📋]+)/u', $content, $m)) {
            $location = trim(preg_replace('/[\x{1F300}-\x{1FFFF}]/u', '', $m[1]));
            if ($location) update_post_meta($post_id, '_job_location', $location);
        }
    }
}

// Ensure job_listing posts have a usable excerpt for FSPoster {post_excerpt} tag.
// If the post has no excerpt, generate one from the first 200 chars of cleaned content.
add_filter('get_the_excerpt', 'fswjm_ensure_job_excerpt', 10, 2);
function fswjm_ensure_job_excerpt(string $excerpt, $post = null): string {
    if (!$post || $post->post_type !== 'job_listing') return $excerpt;
    if (!empty(trim($excerpt))) return $excerpt;

    $content = wp_strip_all_tags($post->post_content);
    $content = preg_replace('/\s+/', ' ', $content);
    // Drop the "Company:" / "Location:" prefix lines if present
    $content = preg_replace('/^(Company|Location|Apply)[:\s]+[^\.]+\./i', '', $content);
    $content = trim($content);
    if (strlen($content) <= 200) return $content;
    $truncated = substr($content, 0, 197);
    $last_space = strrpos($truncated, ' ');
    if ($last_space !== false) $truncated = substr($truncated, 0, $last_space);
    return $truncated . '…';
}

// Fire when scraper publishes via REST API
add_action('transition_post_status', 'fswjm_on_status_transition', 20, 3);

function fswjm_on_status_transition(string $new, string $old, WP_Post $post): void {
    if ($post->post_type !== 'job_listing') return;
    if ($new !== 'publish') return;
    fswjm_sync_fields($post->ID);
}

// ============================================================
// REST ENDPOINT: token-authenticated bulk sync
// Bypasses QUIC.cloud (which strips Authorization headers) by
// using a shared-secret query parameter instead of Basic Auth.
// Endpoint: GET /wp-json/fswjm/v1/sync?token=<token>
// Token is set via WP Admin → Settings → FSPoster WJM Bridge (stored in wp_options).
// Optionally also readable from wp-config.php: define('FSWJM_SYNC_TOKEN', '...');
// ============================================================
add_action('rest_api_init', 'fswjm_register_rest_routes');
function fswjm_register_rest_routes(): void {
    register_rest_route('fswjm/v1', '/sync', [
        'methods'             => 'GET',
        'callback'            => 'fswjm_rest_sync',
        'permission_callback' => '__return_true', // token checked inside callback
    ]);
    register_rest_route('fswjm/v1', '/status', [
        'methods'             => 'GET',
        'callback'            => 'fswjm_rest_status',
        'permission_callback' => '__return_true',
    ]);
}

function fswjm_get_sync_token(): string {
    // wp-config.php constant takes precedence; fallback to wp_options setting
    if (defined('FSWJM_SYNC_TOKEN') && FSWJM_SYNC_TOKEN !== '') {
        return FSWJM_SYNC_TOKEN;
    }
    return (string) get_option('fswjm_sync_token', '');
}

function fswjm_check_sync_token(WP_REST_Request $request): bool {
    $expected = fswjm_get_sync_token();
    if ($expected === '') return false;
    $provided = (string) $request->get_param('token');
    return hash_equals($expected, $provided);
}

function fswjm_rest_sync(WP_REST_Request $request): WP_REST_Response {
    if (!fswjm_check_sync_token($request)) {
        return new WP_REST_Response(['error' => 'Forbidden'], 403);
    }
    $count = fswjm_bulk_sync_all();
    return new WP_REST_Response([
        'ok'     => true,
        'synced' => $count,
        'time'   => date('Y-m-d H:i:s'),
    ], 200);
}

function fswjm_rest_status(WP_REST_Request $request): WP_REST_Response {
    if (!fswjm_check_sync_token($request)) {
        return new WP_REST_Response(['error' => 'Forbidden'], 403);
    }
    $sample       = get_posts(['post_type' => 'job_listing', 'posts_per_page' => 3, 'post_status' => 'publish', 'fields' => 'ids']);
    $sample_data  = [];
    foreach ($sample as $id) {
        $sample_data[] = [
            'id'           => $id,
            'title'        => get_the_title($id),
            'fsp_employer' => get_post_meta($id, 'fsp_employer', true),
            'fsp_location' => get_post_meta($id, 'fsp_location', true),
            'fsp_summary'  => substr((string) get_post_meta($id, 'fsp_summary', true), 0, 80) . '…',
            'cf_company'   => get_post_meta($id, 'cf_company_name', true),
            'cf_location'  => get_post_meta($id, 'cf_job_location', true),
        ];
    }
    return new WP_REST_Response([
        'total_jobs'     => wp_count_posts('job_listing')->publish ?? 0,
        'last_sync'      => get_option('fswjm_last_sync', 0),
        'last_bulk_sync' => get_option('fswjm_last_bulk_sync', 0),
        'sample'         => $sample_data,
    ], 200);
}

// ============================================================
// AUTO-SYNC: on activation and daily via cron
// Catches any jobs that bypassed the save_post hook.
// ============================================================

register_activation_hook(__FILE__, 'fswjm_on_activate');
function fswjm_on_activate(): void {
    // Trigger an immediate bulk sync of all existing jobs
    fswjm_bulk_sync_all();
    // Schedule daily re-sync
    if (!wp_next_scheduled('fswjm_daily_sync')) {
        wp_schedule_event(time() + 60, 'daily', 'fswjm_daily_sync');
    }
}

register_deactivation_hook(__FILE__, 'fswjm_on_deactivate');
function fswjm_on_deactivate(): void {
    wp_clear_scheduled_hook('fswjm_daily_sync');
}

add_action('fswjm_daily_sync', 'fswjm_bulk_sync_all');

function fswjm_bulk_sync_all(): int {
    $jobs = get_posts([
        'post_type'      => 'job_listing',
        'post_status'    => 'any',
        'posts_per_page' => -1,
        'fields'         => 'ids',
    ]);
    foreach ($jobs as $id) {
        fswjm_sync_fields($id);
    }
    $count = count($jobs);
    update_option('fswjm_total_synced', $count);
    update_option('fswjm_last_bulk_sync', time());
    return $count;
}

// On first admin page load after install/upgrade, prompt the user
add_action('admin_notices', 'fswjm_setup_notice');
function fswjm_setup_notice(): void {
    if (!current_user_can('manage_options')) return;
    // Don't show on our own admin page
    if (isset($_GET['page']) && $_GET['page'] === 'fswjm-bridge') return;
    // Only show if no FSPoster account template has been confirmed
    if (get_option('fswjm_setup_dismissed')) return;

    $sample = get_posts(['post_type' => 'job_listing', 'posts_per_page' => 1, 'fields' => 'ids']);
    $alias_populated = !empty($sample) && get_post_meta($sample[0], 'fsp_employer', true) !== '';
    if (!$alias_populated) {
        $url = admin_url('options-general.php?page=fswjm-bridge');
        echo '<div class="notice notice-warning"><p>';
        echo '<strong>FSPoster Bridge:</strong> Your job listings need to be synced for FSPoster to format LinkedIn/Telegram posts correctly. ';
        echo '<a href="' . esc_url($url) . '" class="button button-primary" style="margin-left:8px">Open Bridge Settings</a>';
        echo '</p></div>';
    }
}

// Dismiss notice handler
add_action('admin_init', function() {
    if (isset($_GET['fswjm_dismiss_notice']) && current_user_can('manage_options')) {
        update_option('fswjm_setup_dismissed', 1);
        wp_safe_redirect(remove_query_arg('fswjm_dismiss_notice'));
        exit;
    }
});

// ============================================================
// ADMIN PAGE
// ============================================================

add_action('admin_menu', 'fswjm_add_admin_page');

function fswjm_add_admin_page(): void {
    add_options_page(
        'FSPoster – WP Job Manager Bridge',
        'FSPoster WJM Bridge',
        'manage_options',
        'fswjm-bridge',
        'fswjm_render_admin_page'
    );
}

add_action('admin_head', 'fswjm_admin_styles');

function fswjm_admin_styles(): void {
    if (!isset($_GET['page']) || $_GET['page'] !== 'fswjm-bridge') return;
    ?>
    <style>
    .fswjm-wrap { max-width: 900px; }
    .fswjm-wrap h1 { font-size: 1.5rem; margin-bottom: 8px; }
    .fswjm-status-bar { display: flex; flex-wrap: wrap; gap: 12px; margin: 16px 0 24px; }
    .fswjm-stat-card { flex: 1 1 180px; background: #fff; border: 1px solid #ddd; border-left: 4px solid #0a66c2; border-radius: 4px; padding: 14px 16px; min-width: 140px; }
    .fswjm-stat-card.green { border-left-color: #1d8348; }
    .fswjm-stat-card.orange { border-left-color: #e67e22; }
    .fswjm-stat-card .stat-label { font-size: 11px; text-transform: uppercase; color: #777; letter-spacing: .5px; }
    .fswjm-stat-card .stat-value { font-size: 1.6rem; font-weight: 700; color: #1d2327; line-height: 1.2; }
    .fswjm-stat-card .stat-sub { font-size: 11px; color: #999; margin-top: 2px; }
    .fswjm-table { border-collapse: collapse; width: 100%; max-width: 560px; }
    .fswjm-table th { background: #f0f0f1; text-align: left; padding: 9px 12px; font-size: 12px; }
    .fswjm-table td { padding: 8px 12px; border-top: 1px solid #e2e4e7; font-size: 13px; }
    .fswjm-table code { background: #f6f7f7; padding: 2px 5px; border-radius: 3px; font-size: 12px; }
    .fswjm-sync-card { background: #fff; border: 1px solid #ddd; border-radius: 6px; padding: 20px 24px; margin: 24px 0; max-width: 560px; }
    .fswjm-sync-card h2 { margin-top: 0; }
    .fswjm-sync-btn { font-size: 14px !important; height: 38px !important; }
    .fswjm-templates { display: flex; flex-wrap: wrap; gap: 24px; margin-top: 16px; }
    .fswjm-tpl-card { flex: 1 1 360px; background: #fff; border: 1px solid #ddd; border-radius: 6px; overflow: hidden; min-width: 300px; }
    .fswjm-tpl-header { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; font-weight: 600; font-size: 14px; color: #fff; }
    .fswjm-tpl-header.linkedin { background: #0a66c2; }
    .fswjm-tpl-header.telegram { background: #0088cc; }
    .fswjm-copy-btn { background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.4); color: #fff; padding: 4px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; transition: background .2s; }
    .fswjm-copy-btn:hover { background: rgba(255,255,255,.32); }
    .fswjm-copy-btn.copied { background: rgba(255,255,255,.5); }
    .fswjm-tpl-body { padding: 14px 16px; }
    .fswjm-tpl-body textarea { width: 100%; box-sizing: border-box; font-family: 'Courier New', monospace; font-size: 12.5px; line-height: 1.6; border: 1px solid #e2e4e7; border-radius: 4px; background: #f9f9f9; padding: 10px 12px; resize: vertical; color: #1d2327; }
    .fswjm-tpl-body .tpl-note { margin-top: 8px; font-size: 12px; color: #666; }
    .fswjm-tpl-body .tpl-note code { background: #f0f0f1; padding: 1px 4px; border-radius: 3px; }
    @media (max-width: 600px) {
        .fswjm-status-bar { flex-direction: column; }
        .fswjm-templates { flex-direction: column; }
        .fswjm-tpl-card { min-width: unset; }
        .fswjm-stat-card { flex: 1 1 auto; }
    }
    </style>
    <script>
    function fswjmCopy(btnEl, textareaId) {
        var ta = document.getElementById(textareaId);
        ta.select();
        document.execCommand('copy');
        var orig = btnEl.textContent;
        btnEl.textContent = '✓ Copied!';
        btnEl.classList.add('copied');
        setTimeout(function() { btnEl.textContent = orig; btnEl.classList.remove('copied'); }, 2000);
    }
    </script>
    <?php
}

function fswjm_render_admin_page(): void {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');

    $notice = '';
    if (isset($_POST['fswjm_bulk_sync']) && check_admin_referer('fswjm_bulk_sync_action')) {
        $jobs = get_posts(['post_type' => 'job_listing', 'post_status' => 'any', 'posts_per_page' => -1, 'fields' => 'ids']);
        foreach ($jobs as $id) fswjm_sync_fields($id);
        $count = count($jobs);
        update_option('fswjm_total_synced', $count);
        $notice = "<div class='notice notice-success is-dismissible'><p>Synced <strong>{$count}</strong> job(s) successfully. FSPoster templates are now ready.</p></div>";
    }
    if (isset($_POST['fswjm_save_token']) && check_admin_referer('fswjm_save_token_action')) {
        $token = sanitize_text_field(trim($_POST['fswjm_sync_token'] ?? ''));
        if ($token !== '') {
            update_option('fswjm_sync_token', $token);
            $notice .= "<div class='notice notice-success is-dismissible'><p>Sync token saved. Remote sync endpoint is now active.</p></div>";
        } else {
            delete_option('fswjm_sync_token');
            $notice .= "<div class='notice notice-warning is-dismissible'><p>Sync token cleared.</p></div>";
        }
    }

    $total_jobs    = wp_count_posts('job_listing')->publish ?? 0;
    $last_sync     = get_option('fswjm_last_sync', 0);
    $last_sync_str = $last_sync ? human_time_diff($last_sync, time()) . ' ago' : 'Never';
    $sample        = get_posts(['post_type' => 'job_listing', 'posts_per_page' => 1, 'post_status' => 'publish', 'fields' => 'ids']);
    $sync_working  = !empty($sample) && get_post_meta($sample[0], 'fsp_employer', true) !== '';
    $status_label  = $sync_working ? '✓ Active' : '⚠ Run Sync Below';
    $status_class  = $sync_working ? 'green' : 'orange';

    echo $notice;
    ?>
    <div class="wrap fswjm-wrap">
        <h1>🔗 FSPoster – WP Job Manager Bridge</h1>
        <p style="color:#666;margin-top:0">Fixes FSPoster showing raw <code>{custom_field_*}</code> text on LinkedIn and Telegram posts.</p>

        <div class="fswjm-status-bar">
            <div class="fswjm-stat-card <?php echo esc_attr($status_class); ?>">
                <div class="stat-label">Bridge Status</div>
                <div class="stat-value" style="font-size:1.1rem;margin-top:4px"><?php echo esc_html($status_label); ?></div>
            </div>
            <div class="fswjm-stat-card green">
                <div class="stat-label">Published Jobs</div>
                <div class="stat-value"><?php echo esc_html($total_jobs); ?></div>
                <div class="stat-sub">job_listing posts</div>
            </div>
            <div class="fswjm-stat-card">
                <div class="stat-label">Last Sync</div>
                <div class="stat-value" style="font-size:1rem;margin-top:4px"><?php echo esc_html($last_sync_str); ?></div>
            </div>
        </div>

        <h2>How It Works</h2>
        <p>WP Job Manager saves fields like <code>_company_name</code> with a leading underscore — WordPress hides these from FSPoster. This plugin copies them to public aliases automatically when a job is saved or published.</p>
        <table class="fswjm-table">
            <thead><tr><th>Use this FSPoster tag</th><th>Reads from WP Job Manager</th><th>Fallback</th></tr></thead>
            <tbody>
                <tr><td><code>{custom_field_fsp_employer}</code></td><td><code>_company_name</code></td><td>A Leading Tech Company</td></tr>
                <tr><td><code>{custom_field_fsp_location}</code></td><td><code>_job_location</code></td><td>Remote</td></tr>
                <tr><td><code>{custom_field_fsp_apply_url}</code></td><td><code>_application</code></td><td><em>empty</em></td></tr>
                <tr><td><code>{custom_field_fsp_deadline}</code></td><td><code>_job_expires</code></td><td><em>empty</em></td></tr>
                <tr><td><code>{custom_field_fsp_summary}</code></td><td>clean plain-text job summary (no CSS/HTML)</td><td><em>generated from content</em></td></tr>
                <tr style="background:#fff8e1"><td><code>{custom_field_cf_company_name}</code></td><td><code>_company_name</code> (compat alias)</td><td>A Leading Tech Company</td></tr>
                <tr style="background:#fff8e1"><td><code>{custom_field_cf_job_location}</code></td><td><code>_job_location</code> (compat alias)</td><td>Remote</td></tr>
                <tr style="background:#e8f5e9"><td><code>{post_url}</code> <em>or</em> <code>{short_link}</code></td><td>Built-in FSPoster tag — the post permalink</td><td><em>n/a</em></td></tr>
            </tbody>
        </table>
        <p style="margin-top:8px;padding:10px 14px;background:#fff3cd;border-left:4px solid #e6a800;border-radius:3px;font-size:13px">
            <strong>⚠ Common mistake:</strong> <code>{post_link}</code> is <strong>not</strong> a valid FSPoster tag and will appear literally in posts.
            Use <code>{post_url}</code> (full permalink) or <code>{short_link}</code> (bit.ly short link) instead.
        </p>

        <div class="fswjm-sync-card">
            <h2 style="margin-top:0">Bulk Sync Existing Jobs</h2>
            <p>Run this once after installing to populate aliases for all existing jobs. New jobs sync automatically when a job is published.</p>
            <form method="post">
                <?php wp_nonce_field('fswjm_bulk_sync_action'); ?>
                <button type="submit" name="fswjm_bulk_sync" class="button button-primary fswjm-sync-btn">
                    &#9889; Sync All <?php echo esc_html($total_jobs); ?> Jobs Now
                </button>
            </form>

            <hr style="margin:20px 0">
            <h3 style="margin-top:0">Remote Sync Token</h3>
            <p style="font-size:13px">Set a secret token so this plugin can be triggered remotely (bypasses QUIC.cloud CDN which blocks normal login). Pick any password you like.</p>
            <?php
            $saved_token = (string) get_option('fswjm_sync_token', '');
            $token_active = $saved_token !== '' || (defined('FSWJM_SYNC_TOKEN') && FSWJM_SYNC_TOKEN !== '');
            $rest_base    = rest_url('fswjm/v1');
            ?>
            <form method="post" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                <?php wp_nonce_field('fswjm_save_token_action'); ?>
                <input type="text" name="fswjm_sync_token"
                    value="<?php echo esc_attr($saved_token); ?>"
                    placeholder="e.g. tj360sync2026"
                    style="width:260px;font-size:14px"
                    class="regular-text">
                <button type="submit" name="fswjm_save_token" class="button button-secondary">Save Token</button>
            </form>
            <?php if ($token_active): ?>
            <div style="margin-top:12px;padding:10px 14px;background:#f0f7ff;border-left:3px solid #0a66c2;font-size:12.5px">
                <strong>Remote sync is active.</strong> Share these URLs with your developer:<br>
                Sync all jobs: <code><?php echo esc_url($rest_base); ?>/sync?token=<?php echo esc_html($saved_token ?: '(from wp-config.php)'); ?></code><br>
                Check status: <code><?php echo esc_url($rest_base); ?>/status?token=<?php echo esc_html($saved_token ?: '(from wp-config.php)'); ?></code>
            </div>
            <?php endif; ?>
        </div>

        <hr>
        <h2>FSPoster Post Templates</h2>
        <p>Go to <strong>FSPoster → Accounts → [LinkedIn or Telegram] → Post Template</strong> and paste below.</p>

        <div class="fswjm-templates">
            <div class="fswjm-tpl-card">
                <div class="fswjm-tpl-header linkedin">
                    <span>in &nbsp;LinkedIn Template</span>
                    <button class="fswjm-copy-btn" onclick="fswjmCopy(this,'tpl-linkedin')">Copy</button>
                </div>
                <div class="fswjm-tpl-body">
                    <textarea id="tpl-linkedin" rows="13" readonly onclick="this.select()"><?php echo esc_textarea(fswjm_linkedin_template()); ?></textarea>
                    <div class="tpl-note">Uses <code>{custom_field_fsp_summary}</code> — a clean plain-text summary the bridge guarantees for every job, so posts never show raw CSS/HTML.</div>
                </div>
            </div>
            <div class="fswjm-tpl-card">
                <div class="fswjm-tpl-header telegram">
                    <span>&#9992; &nbsp;Telegram Template</span>
                    <button class="fswjm-copy-btn" onclick="fswjmCopy(this,'tpl-telegram')">Copy</button>
                </div>
                <div class="fswjm-tpl-body">
                    <textarea id="tpl-telegram" rows="13" readonly onclick="this.select()"><?php echo esc_textarea(fswjm_telegram_template()); ?></textarea>
                    <div class="tpl-note">Enable <strong>Markdown</strong> parse mode in FSPoster's Telegram account settings before using.</div>
                </div>
            </div>
        </div>
    </div>
    <?php
}

function fswjm_linkedin_template(): string {
    return <<<'TPL'
🚀 Job Opening: {post_title}

🏢 Company: {custom_field_fsp_employer}
📍 Location: {custom_field_fsp_location}

{custom_field_fsp_summary}

👉 Full details and how to apply:
{post_url}

#TechJobs #Hiring #SoftwareJobs #RemoteWork
TPL;
}

function fswjm_telegram_template(): string {
    return <<<'TPL'
🚀 *{post_title}*

🏢 *Company:* {custom_field_fsp_employer}
📍 *Location:* {custom_field_fsp_location}

{custom_field_fsp_summary}

👉 [View Job]({post_url})

#TechJobs #Hiring
TPL;
}
