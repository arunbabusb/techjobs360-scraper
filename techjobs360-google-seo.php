<?php
/**
 * Plugin Name: TechJobs360 Google SEO
 * Description: Google Search Console verification, automatic Google Indexing API submission,
 *              and sitemap ping for job listings. No external libraries required.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

define('TJ360_GSEO_OPTIONS_KEY', 'tj360_google_seo_settings');
define('TJ360_GSEO_LOG_KEY',     'tj360_google_seo_log');
define('TJ360_GSEO_LOG_LIMIT',   100);

// ============================================================
// SETTINGS HELPERS
// ============================================================

function tj360_gseo_get_settings(): array {
    $defaults = [
        'verification_code'       => '',   // Google Search Console HTML meta tag content value
        'indexing_api_enabled'    => false,
        'service_account_json'    => '',   // Full JSON content of Google service account key
        'sitemap_ping_enabled'    => true,
        'sitemap_url'             => '',   // Auto-detected if blank
        'notify_on_update'        => true, // Re-submit when job is updated
        'batch_limit_per_run'     => 50,   // Max URLs to batch-submit at once
    ];
    $saved = get_option(TJ360_GSEO_OPTIONS_KEY, []);
    return array_merge($defaults, is_array($saved) ? $saved : []);
}

function tj360_gseo_save_log(string $message, string $level = 'info') {
    $log   = get_option(TJ360_GSEO_LOG_KEY, []);
    $log[] = ['time' => current_time('mysql'), 'level' => $level, 'msg' => $message];

    // Keep only last N entries
    if (count($log) > TJ360_GSEO_LOG_LIMIT) {
        $log = array_slice($log, -TJ360_GSEO_LOG_LIMIT);
    }
    update_option(TJ360_GSEO_LOG_KEY, $log);
}

// ============================================================
// ADMIN MENU
// ============================================================

add_action('admin_menu', 'tj360_gseo_add_menu');
function tj360_gseo_add_menu() {
    add_options_page(
        'TechJobs360 Google SEO',
        'TJ360 Google SEO',
        'manage_options',
        'tj360-google-seo',
        'tj360_gseo_render_page'
    );
}

add_action('admin_init', 'tj360_gseo_register_settings');
function tj360_gseo_register_settings() {
    register_setting(
        'tj360_gseo_group',
        TJ360_GSEO_OPTIONS_KEY,
        ['sanitize_callback' => 'tj360_gseo_sanitize']
    );
}

function tj360_gseo_sanitize(array $input): array {
    $clean = [];
    $clean['verification_code']    = sanitize_text_field($input['verification_code'] ?? '');
    $clean['indexing_api_enabled'] = !empty($input['indexing_api_enabled']);
    $clean['service_account_json'] = trim($input['service_account_json'] ?? '');
    $clean['sitemap_ping_enabled'] = !empty($input['sitemap_ping_enabled']);
    $clean['sitemap_url']          = esc_url_raw($input['sitemap_url'] ?? '');
    $clean['notify_on_update']     = !empty($input['notify_on_update']);
    $clean['batch_limit_per_run']  = max(1, min(200, intval($input['batch_limit_per_run'] ?? 50)));

    // Validate service account JSON format
    if (!empty($clean['service_account_json'])) {
        $decoded = json_decode($clean['service_account_json'], true);
        if (!is_array($decoded) || empty($decoded['private_key']) || empty($decoded['client_email'])) {
            add_settings_error(
                TJ360_GSEO_OPTIONS_KEY,
                'invalid_json',
                'Service Account JSON is invalid or missing required fields (private_key, client_email). Please paste the full JSON from Google Cloud Console.',
                'error'
            );
            $clean['service_account_json'] = '';
        }
    }

    return $clean;
}

// ============================================================
// ADMIN PAGE UI
// ============================================================

function tj360_gseo_render_page() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');

    $opts      = tj360_gseo_get_settings();
    $log       = get_option(TJ360_GSEO_LOG_KEY, []);
    $sitemap   = tj360_gseo_resolve_sitemap_url($opts);
    $has_key   = !empty($opts['service_account_json']);

    settings_errors(TJ360_GSEO_OPTIONS_KEY);
    if (isset($_GET['settings-updated'])) {
        echo '<div class="notice notice-success is-dismissible"><p><strong>Settings saved.</strong></p></div>';
    }
    if (isset($_GET['batch_done'])) {
        echo '<div class="notice notice-success is-dismissible"><p>Batch submitted <strong>' . intval($_GET['batch_done']) . '</strong> URL(s) to Google Indexing API.</p></div>';
    }
    ?>
    <div class="wrap">
    <h1>TechJobs360 Google SEO</h1>

    <form method="post" action="options.php">
        <?php settings_fields('tj360_gseo_group'); ?>

        <!-- ── Google Search Console Verification ── -->
        <h2 style="background:#4285f4;color:#fff;padding:8px 14px;border-radius:4px;margin-top:20px">
            1. Google Search Console — Site Verification
        </h2>
        <p>Enter the <strong>content value</strong> of the HTML verification meta tag Google provides.</p>
        <table class="form-table">
            <tr>
                <th><label for="gsc_code">Verification Code</label></th>
                <td>
                    <input type="text" id="gsc_code" class="large-text"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[verification_code]"
                        value="<?php echo esc_attr($opts['verification_code']); ?>"
                        placeholder="e.g. abc123xyz">
                    <p class="description">
                        In Search Console → Add Property → HTML tag method.<br>
                        Copy only the <code>content="…"</code> value, not the full tag.<br>
                        Current output: <code>&lt;meta name="google-site-verification" content="<strong><?php echo esc_html($opts['verification_code'] ?: 'not set'); ?></strong>"&gt;</code>
                    </p>
                </td>
            </tr>
        </table>

        <!-- ── Google Indexing API ── -->
        <h2 style="background:#34a853;color:#fff;padding:8px 14px;border-radius:4px;margin-top:28px">
            2. Google Indexing API — Auto-Submit New Jobs
        </h2>
        <p>Automatically notifies Google every time a new job listing is published, so it gets indexed within minutes.</p>
        <table class="form-table">
            <tr>
                <th><label for="indexing_enabled">Enable Auto-Submit</label></th>
                <td>
                    <input type="checkbox" id="indexing_enabled"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[indexing_api_enabled]" value="1"
                        <?php checked($opts['indexing_api_enabled']); ?>>
                    <?php if ($has_key): ?>
                        <span style="color:green;font-weight:bold"> ✓ Service account configured</span>
                    <?php else: ?>
                        <span style="color:orange"> ⚠ Service account JSON required below</span>
                    <?php endif; ?>
                </td>
            </tr>
            <tr>
                <th><label for="notify_update">Re-submit on Update</label></th>
                <td>
                    <input type="checkbox" id="notify_update"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[notify_on_update]" value="1"
                        <?php checked($opts['notify_on_update']); ?>>
                    <p class="description">Also submit to Google when an existing job listing is updated.</p>
                </td>
            </tr>
            <tr>
                <th><label for="service_json">Service Account JSON</label></th>
                <td>
                    <textarea id="service_json" class="large-text" rows="8"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[service_account_json]"
                        placeholder='Paste the full JSON content of your Google service account key file here...'
                        autocomplete="off"><?php echo esc_textarea($opts['service_account_json']); ?></textarea>
                    <p class="description">
                        <strong>How to get this:</strong><br>
                        1. Go to <a href="https://console.cloud.google.com/" target="_blank">Google Cloud Console</a><br>
                        2. Enable <strong>Indexing API</strong><br>
                        3. Create a Service Account → create JSON key → download the .json file<br>
                        4. In <a href="https://search.google.com/search-console/" target="_blank">Google Search Console</a> → Settings → Users and permissions → Add user with the service account email (Owner)<br>
                        5. Paste the full contents of the downloaded JSON file here
                    </p>
                </td>
            </tr>
            <tr>
                <th><label for="batch_limit">Batch Limit per Run</label></th>
                <td>
                    <input type="number" id="batch_limit" class="small-text"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[batch_limit_per_run]"
                        value="<?php echo intval($opts['batch_limit_per_run']); ?>" min="1" max="200">
                    <p class="description">Max URLs to submit per batch operation (Google free quota: 200/day).</p>
                </td>
            </tr>
        </table>

        <!-- ── Sitemap ── -->
        <h2 style="background:#fbbc04;color:#333;padding:8px 14px;border-radius:4px;margin-top:28px">
            3. Sitemap — Auto-Ping Google
        </h2>
        <p>Pings Google's sitemap endpoint each time a job is published so the crawler re-fetches your sitemap.</p>
        <table class="form-table">
            <tr>
                <th><label for="sitemap_ping">Enable Sitemap Ping</label></th>
                <td>
                    <input type="checkbox" id="sitemap_ping"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[sitemap_ping_enabled]" value="1"
                        <?php checked($opts['sitemap_ping_enabled']); ?>>
                </td>
            </tr>
            <tr>
                <th><label for="sitemap_url">Sitemap URL</label></th>
                <td>
                    <input type="url" id="sitemap_url" class="large-text"
                        name="<?php echo TJ360_GSEO_OPTIONS_KEY; ?>[sitemap_url]"
                        value="<?php echo esc_url($opts['sitemap_url']); ?>"
                        placeholder="Leave blank to auto-detect">
                    <p class="description">
                        Auto-detected: <code><?php echo esc_html($sitemap); ?></code>
                    </p>
                </td>
            </tr>
        </table>

        <?php submit_button('Save Google SEO Settings'); ?>
    </form>

    <!-- ── Manual Tools ── -->
    <hr>
    <h2>Manual Tools</h2>
    <table class="form-table">
        <tr>
            <th>Batch Submit All Published Jobs</th>
            <td>
                <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
                    <?php wp_nonce_field('tj360_gseo_batch', 'tj360_gseo_nonce'); ?>
                    <input type="hidden" name="action" value="tj360_gseo_batch_submit">
                    <?php submit_button('Submit All Jobs to Google', 'secondary', 'submit', false); ?>
                </form>
                <p class="description">Submits up to <?php echo intval($opts['batch_limit_per_run']); ?> published job URLs to Google Indexing API.</p>
            </td>
        </tr>
        <tr>
            <th>Ping Sitemap Now</th>
            <td>
                <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
                    <?php wp_nonce_field('tj360_gseo_ping', 'tj360_gseo_ping_nonce'); ?>
                    <input type="hidden" name="action" value="tj360_gseo_ping_sitemap">
                    <?php submit_button('Ping Google Sitemap', 'secondary', 'submit', false); ?>
                </form>
                <p class="description">Manually send sitemap ping to Google: <code><?php echo esc_html($sitemap); ?></code></p>
            </td>
        </tr>
        <tr>
            <th>Open Search Console</th>
            <td>
                <a href="https://search.google.com/search-console/" target="_blank" class="button">
                    Open Google Search Console ↗
                </a>
            </td>
        </tr>
    </table>

    <!-- ── Activity Log ── -->
    <hr>
    <h2>Activity Log <small style="font-weight:normal;font-size:13px">(last <?php echo TJ360_GSEO_LOG_LIMIT; ?> events)</small></h2>
    <?php if (empty($log)): ?>
        <p><em>No events logged yet. Events will appear here after jobs are published.</em></p>
    <?php else: ?>
        <table class="widefat striped">
            <thead><tr><th width="160">Time</th><th width="60">Level</th><th>Message</th></tr></thead>
            <tbody>
            <?php foreach (array_reverse($log) as $entry): ?>
                <tr>
                    <td><?php echo esc_html($entry['time']); ?></td>
                    <td>
                        <?php
                        $color = $entry['level'] === 'error' ? '#c00' : ($entry['level'] === 'warn' ? '#d60' : '#090');
                        echo '<span style="color:' . $color . ';font-weight:bold">' . esc_html(strtoupper($entry['level'])) . '</span>';
                        ?>
                    </td>
                    <td><?php echo esc_html($entry['msg']); ?></td>
                </tr>
            <?php endforeach; ?>
            </tbody>
        </table>
        <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>" style="margin-top:8px">
            <?php wp_nonce_field('tj360_gseo_clear_log', 'tj360_gseo_clear_nonce'); ?>
            <input type="hidden" name="action" value="tj360_gseo_clear_log">
            <?php submit_button('Clear Log', 'delete small', 'submit', false); ?>
        </form>
    <?php endif; ?>

    </div>
    <?php
}

// ============================================================
// SITE VERIFICATION META TAG
// ============================================================

add_action('wp_head', 'tj360_gseo_verification_meta', 1);
function tj360_gseo_verification_meta() {
    $opts = tj360_gseo_get_settings();
    if (!empty($opts['verification_code'])) {
        echo '<meta name="google-site-verification" content="' . esc_attr($opts['verification_code']) . '">' . "\n";
    }
}

// ============================================================
// TRIGGER: publish / update job_listing
// ============================================================

add_action('publish_job_listing', 'tj360_gseo_on_job_published', 20, 2);
function tj360_gseo_on_job_published(int $post_id, WP_Post $post) {
    tj360_gseo_handle_job_event($post_id, $post, 'URL_UPDATED');
}

add_action('post_updated', 'tj360_gseo_on_job_updated', 20, 3);
function tj360_gseo_on_job_updated(int $post_id, WP_Post $post_after, WP_Post $post_before) {
    if ($post_after->post_type !== 'job_listing') return;
    if ($post_after->post_status !== 'publish') return;

    $opts = tj360_gseo_get_settings();
    if (!$opts['notify_on_update']) return;

    // Only notify if content actually changed
    if ($post_after->post_content === $post_before->post_content
        && $post_after->post_title === $post_before->post_title) {
        return;
    }

    tj360_gseo_handle_job_event($post_id, $post_after, 'URL_UPDATED');
}

add_action('trash_job_listing', 'tj360_gseo_on_job_deleted', 20, 2);
function tj360_gseo_on_job_deleted(int $post_id, WP_Post $post) {
    tj360_gseo_handle_job_event($post_id, $post, 'URL_DELETED');
}

function tj360_gseo_handle_job_event(int $post_id, WP_Post $post, string $type) {
    $opts = tj360_gseo_get_settings();
    $url  = get_permalink($post_id);

    // Indexing API
    if ($opts['indexing_api_enabled'] && !empty($opts['service_account_json'])) {
        tj360_gseo_submit_url($url, $type, $opts);
    }

    // Sitemap ping (only on new/updated jobs, not deletions)
    if ($opts['sitemap_ping_enabled'] && $type !== 'URL_DELETED') {
        tj360_gseo_ping_sitemap($opts);
    }
}

// ============================================================
// GOOGLE INDEXING API — JWT + HTTP (no external libraries)
// ============================================================

function tj360_gseo_get_access_token(array $opts): ?string {
    $sa = json_decode($opts['service_account_json'], true);
    if (!is_array($sa) || empty($sa['private_key']) || empty($sa['client_email'])) {
        tj360_gseo_save_log('Service account JSON is invalid or incomplete.', 'error');
        return null;
    }

    $now = time();
    $exp = $now + 3600;

    // Build JWT header + claim
    $header = tj360_gseo_base64url_encode(wp_json_encode([
        'alg' => 'RS256',
        'typ' => 'JWT',
    ]));
    $claim = tj360_gseo_base64url_encode(wp_json_encode([
        'iss'   => $sa['client_email'],
        'scope' => 'https://www.googleapis.com/auth/indexing',
        'aud'   => 'https://oauth2.googleapis.com/token',
        'exp'   => $exp,
        'iat'   => $now,
    ]));

    $signing_input = $header . '.' . $claim;

    // Sign with RS256 using OpenSSL
    $private_key = openssl_pkey_get_private($sa['private_key']);
    if (!$private_key) {
        tj360_gseo_save_log('Could not load private key from service account JSON.', 'error');
        return null;
    }

    $signature = '';
    if (!openssl_sign($signing_input, $signature, $private_key, 'SHA256')) {
        tj360_gseo_save_log('Failed to sign JWT with service account private key.', 'error');
        return null;
    }

    $jwt = $signing_input . '.' . tj360_gseo_base64url_encode($signature);

    // Exchange JWT for access token
    $response = wp_remote_post('https://oauth2.googleapis.com/token', [
        'timeout' => 15,
        'body'    => [
            'grant_type' => 'urn:ietf:params:oauth:grant-type:jwt-bearer',
            'assertion'  => $jwt,
        ],
    ]);

    if (is_wp_error($response)) {
        tj360_gseo_save_log('Token request failed: ' . $response->get_error_message(), 'error');
        return null;
    }

    $body = json_decode(wp_remote_retrieve_body($response), true);
    if (empty($body['access_token'])) {
        $err = $body['error_description'] ?? $body['error'] ?? wp_remote_retrieve_body($response);
        tj360_gseo_save_log('Token exchange failed: ' . $err, 'error');
        return null;
    }

    return $body['access_token'];
}

function tj360_gseo_base64url_encode(string $data): string {
    return rtrim(strtr(base64_encode($data), '+/', '-_'), '=');
}

function tj360_gseo_submit_url(string $url, string $type, array $opts) {
    $token = tj360_gseo_get_access_token($opts);
    if (!$token) return;

    $response = wp_remote_post('https://indexing.googleapis.com/v3/urlNotifications:publish', [
        'timeout' => 15,
        'headers' => [
            'Authorization' => 'Bearer ' . $token,
            'Content-Type'  => 'application/json',
        ],
        'body' => wp_json_encode(['url' => $url, 'type' => $type]),
    ]);

    if (is_wp_error($response)) {
        tj360_gseo_save_log("Indexing API error for {$url}: " . $response->get_error_message(), 'error');
        return;
    }

    $code = wp_remote_retrieve_response_code($response);
    if ($code === 200) {
        tj360_gseo_save_log("Google indexed ({$type}): {$url}");
    } else {
        $body = wp_remote_retrieve_body($response);
        $err  = json_decode($body, true)['error']['message'] ?? $body;
        tj360_gseo_save_log("Indexing API HTTP {$code} for {$url}: {$err}", 'error');
    }
}

// ============================================================
// SITEMAP PING
// ============================================================

function tj360_gseo_resolve_sitemap_url(array $opts): string {
    if (!empty($opts['sitemap_url'])) return $opts['sitemap_url'];

    // Try Rank Math sitemap first, then WordPress default
    $candidates = [
        get_site_url() . '/sitemap_index.xml',  // Rank Math
        get_site_url() . '/sitemap.xml',         // Yoast / default
        get_site_url() . '/wp-sitemap.xml',      // WordPress core sitemap
    ];

    foreach ($candidates as $candidate) {
        $response = wp_remote_head($candidate, ['timeout' => 5]);
        if (!is_wp_error($response) && wp_remote_retrieve_response_code($response) === 200) {
            return $candidate;
        }
    }

    return $candidates[0]; // fallback
}

function tj360_gseo_ping_sitemap(array $opts) {
    $sitemap = tj360_gseo_resolve_sitemap_url($opts);

    $ping_url  = 'https://www.google.com/ping?sitemap=' . urlencode($sitemap);
    $response  = wp_remote_get($ping_url, ['timeout' => 10]);

    if (is_wp_error($response)) {
        tj360_gseo_save_log('Sitemap ping failed: ' . $response->get_error_message(), 'warn');
    } else {
        $code = wp_remote_retrieve_response_code($response);
        if ($code === 200) {
            tj360_gseo_save_log("Sitemap pinged to Google: {$sitemap}");
        } else {
            tj360_gseo_save_log("Sitemap ping HTTP {$code}: {$sitemap}", 'warn');
        }
    }
}

// ============================================================
// BATCH SUBMIT (admin-post handler)
// ============================================================

add_action('admin_post_tj360_gseo_batch_submit', 'tj360_gseo_handle_batch');
function tj360_gseo_handle_batch() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');
    check_admin_referer('tj360_gseo_batch', 'tj360_gseo_nonce');

    $opts  = tj360_gseo_get_settings();
    $limit = intval($opts['batch_limit_per_run']);

    if (!$opts['indexing_api_enabled'] || empty($opts['service_account_json'])) {
        wp_safe_redirect(add_query_arg(['page' => 'tj360-google-seo', 'settings-updated' => 'no_key'], admin_url('options-general.php')));
        exit;
    }

    $jobs = get_posts([
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => $limit,
        'orderby'        => 'date',
        'order'          => 'DESC',
        'fields'         => 'ids',
    ]);

    $count = 0;
    foreach ($jobs as $id) {
        $url = get_permalink($id);
        tj360_gseo_submit_url($url, 'URL_UPDATED', $opts);
        $count++;
        usleep(200000); // 200ms between requests to respect rate limits
    }

    wp_safe_redirect(add_query_arg(['page' => 'tj360-google-seo', 'batch_done' => $count], admin_url('options-general.php')));
    exit;
}

// ============================================================
// MANUAL SITEMAP PING (admin-post handler)
// ============================================================

add_action('admin_post_tj360_gseo_ping_sitemap', 'tj360_gseo_handle_ping');
function tj360_gseo_handle_ping() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');
    check_admin_referer('tj360_gseo_ping', 'tj360_gseo_ping_nonce');

    $opts = tj360_gseo_get_settings();
    tj360_gseo_ping_sitemap($opts);

    wp_safe_redirect(add_query_arg(['page' => 'tj360-google-seo', 'settings-updated' => 'pinged'], admin_url('options-general.php')));
    exit;
}

// ============================================================
// CLEAR LOG (admin-post handler)
// ============================================================

add_action('admin_post_tj360_gseo_clear_log', 'tj360_gseo_handle_clear_log');
function tj360_gseo_handle_clear_log() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');
    check_admin_referer('tj360_gseo_clear_log', 'tj360_gseo_clear_nonce');
    delete_option(TJ360_GSEO_LOG_KEY);
    wp_safe_redirect(add_query_arg(['page' => 'tj360-google-seo', 'settings-updated' => '1'], admin_url('options-general.php')));
    exit;
}

// ============================================================
// ADMIN DASHBOARD WIDGET — Quick Status
// ============================================================

add_action('wp_dashboard_setup', 'tj360_gseo_add_dashboard_widget');
function tj360_gseo_add_dashboard_widget() {
    wp_add_dashboard_widget(
        'tj360_gseo_status',
        'TechJobs360 Google SEO — Status',
        'tj360_gseo_render_dashboard_widget'
    );
}

function tj360_gseo_render_dashboard_widget() {
    $opts    = tj360_gseo_get_settings();
    $log     = get_option(TJ360_GSEO_LOG_KEY, []);
    $last5   = array_slice(array_reverse($log), 0, 5);
    $has_key = !empty($opts['service_account_json']);

    echo '<table style="width:100%;border-collapse:collapse">';
    $checks = [
        'Site Verification'   => !empty($opts['verification_code']),
        'Indexing API'        => $opts['indexing_api_enabled'] && $has_key,
        'Service Account Key' => $has_key,
        'Sitemap Ping'        => $opts['sitemap_ping_enabled'],
    ];
    foreach ($checks as $label => $ok) {
        $icon  = $ok ? '✅' : '⚠️';
        $color = $ok ? '#090' : '#d60';
        echo "<tr><td style='padding:3px 0'>{$icon} {$label}</td>";
        echo "<td style='text-align:right;color:{$color}'>" . ($ok ? 'Active' : 'Not configured') . "</td></tr>";
    }
    echo '</table>';

    if ($last5) {
        echo '<hr style="margin:10px 0"><strong>Recent Activity</strong><ul style="margin:4px 0">';
        foreach ($last5 as $e) {
            $color = $e['level'] === 'error' ? '#c00' : ($e['level'] === 'warn' ? '#d60' : '#555');
            echo '<li style="font-size:12px;color:' . $color . '">'
                . esc_html($e['time']) . ' — ' . esc_html($e['msg']) . '</li>';
        }
        echo '</ul>';
    }

    echo '<p style="margin-top:10px"><a href="' . admin_url('options-general.php?page=tj360-google-seo') . '">Configure →</a></p>';
}
