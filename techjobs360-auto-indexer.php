<?php
/**
 * Plugin Name: TechJobs360 Auto Indexer
 * Description: Automatically submits new job URLs to Google Indexing API and Bing Webmaster Tools on publish. Settings: WP Admin → Settings → Auto Indexer.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ── Settings Page ─────────────────────────────────────────────────────────────

add_action('admin_menu', 'tj360ai_admin_menu');
function tj360ai_admin_menu(): void {
    add_options_page(
        'Auto Indexer',
        'Auto Indexer',
        'manage_options',
        'tj360-auto-indexer',
        'tj360ai_settings_page'
    );
}

add_action('admin_init', 'tj360ai_register_settings');
function tj360ai_register_settings(): void {
    register_setting('tj360ai_settings', 'tj360ai_google_credentials', [
        'sanitize_callback' => 'tj360ai_sanitize_credentials',
    ]);
    register_setting('tj360ai_settings', 'tj360ai_bing_api_key', 'sanitize_text_field');
    register_setting('tj360ai_settings', 'tj360ai_enabled', 'absint');
}

function tj360ai_sanitize_credentials(string $raw): string {
    $raw = trim($raw);
    if (empty($raw)) return '';
    $decoded = json_decode($raw, true);
    if (json_last_error() !== JSON_ERROR_NONE || !isset($decoded['private_key'])) {
        add_settings_error('tj360ai_google_credentials', 'invalid_json',
            'Invalid JSON — paste the full service account JSON file contents.');
        return get_option('tj360ai_google_credentials', '');
    }
    return $raw;
}

function tj360ai_settings_page(): void {
    $enabled  = (int) get_option('tj360ai_enabled', 1);
    $creds    = get_option('tj360ai_google_credentials', '');
    $bing_key = get_option('tj360ai_bing_api_key', '');
    $log      = get_option('tj360ai_submission_log', []);
    ?>
    <div class="wrap">
        <h1>TechJobs360 Auto Indexer</h1>
        <p>Each time a job is published (or re-published), its URL is automatically submitted to the
           Google Indexing API and Bing Webmaster Tools so it gets crawled within minutes.</p>

        <?php settings_errors('tj360ai_google_credentials'); ?>

        <form method="post" action="options.php">
            <?php settings_fields('tj360ai_settings'); ?>

            <table class="form-table">
                <tr>
                    <th>Enable Auto Indexing</th>
                    <td>
                        <label>
                            <input type="checkbox" name="tj360ai_enabled" value="1" <?php checked($enabled, 1); ?>>
                            Submit URLs automatically on job publish
                        </label>
                    </td>
                </tr>
                <tr>
                    <th>Google Service Account JSON</th>
                    <td>
                        <textarea name="tj360ai_google_credentials" rows="8" cols="80"
                                  style="font-family:monospace;font-size:12px;"
                                  placeholder='Paste the entire contents of your service account .json file here'><?php
                            echo esc_textarea($creds);
                        ?></textarea>
                        <p class="description">
                            <a href="https://console.cloud.google.com/iam-admin/serviceaccounts" target="_blank">Create service account</a>
                            → enable Indexing API → download JSON → paste here.<br>
                            Also add the service account e-mail as an <strong>Owner</strong> in
                            <a href="https://search.google.com/search-console" target="_blank">Search Console</a>.
                        </p>
                        <?php if ($creds): ?>
                            <p><strong>Status:</strong>
                                <?php $parsed = json_decode($creds, true);
                                      echo isset($parsed['client_email'])
                                           ? '✅ Loaded — ' . esc_html($parsed['client_email'])
                                           : '⚠️ JSON present but missing client_email'; ?>
                            </p>
                            <p>
                                <a href="<?php echo esc_url(add_query_arg(['page' => 'tj360-auto-indexer', 'tj360ai_test' => '1'], admin_url('options-general.php'))); ?>"
                                   class="button">Test Google Credentials</a>
                            </p>
                        <?php endif; ?>
                    </td>
                </tr>
                <tr>
                    <th>Bing API Key <span style="font-weight:normal">(optional)</span></th>
                    <td>
                        <input type="text" name="tj360ai_bing_api_key" value="<?php echo esc_attr($bing_key); ?>"
                               style="width:420px;" placeholder="Your Bing Webmaster Tools API key">
                        <p class="description">
                            Get it from
                            <a href="https://www.bing.com/webmasters/tools" target="_blank">Bing Webmaster Tools</a>
                            → Settings → API Access.
                        </p>
                    </td>
                </tr>
            </table>
            <?php submit_button(); ?>
        </form>

        <?php
        // Handle credential test
        if (!empty($_GET['tj360ai_test']) && current_user_can('manage_options')) {
            echo '<hr><h2>Credential Test</h2>';
            $result = tj360ai_google_get_token();
            if (is_wp_error($result)) {
                echo '<div class="notice notice-error"><p>❌ ' . esc_html($result->get_error_message()) . '</p></div>';
            } else {
                echo '<div class="notice notice-success"><p>✅ Google credentials are valid. Token obtained successfully.</p></div>';
            }
        }
        ?>

        <hr>
        <h2>Submission Log <small style="font-weight:normal">(last 50)</small></h2>
        <?php if (empty($log)): ?>
            <p>No submissions yet. Publish a job to trigger the first one.</p>
        <?php else: ?>
            <table class="widefat striped" style="max-width:900px;">
                <thead><tr>
                    <th>Time (UTC)</th><th>Job</th><th>Google</th><th>Bing</th>
                </tr></thead>
                <tbody>
                <?php foreach (array_reverse($log) as $entry): ?>
                    <tr>
                        <td><?php echo esc_html($entry['time'] ?? ''); ?></td>
                        <td><a href="<?php echo esc_url($entry['url'] ?? ''); ?>" target="_blank">
                            <?php echo esc_html(wp_trim_words($entry['title'] ?? $entry['url'], 8)); ?>
                        </a></td>
                        <td><?php echo $entry['google'] === 200 ? '✅ 200' : '⚠️ ' . esc_html($entry['google']); ?></td>
                        <td><?php echo isset($entry['bing'])
                                   ? ($entry['bing'] === 200 ? '✅ 200' : '⚠️ ' . esc_html($entry['bing']))
                                   : '—'; ?></td>
                    </tr>
                <?php endforeach; ?>
                </tbody>
            </table>
        <?php endif; ?>
    </div>
    <?php
}

// ── Hook: submit on job publish ───────────────────────────────────────────────

add_action('publish_job_listing', 'tj360ai_on_publish', 10, 2);
function tj360ai_on_publish(int $post_id, WP_Post $post): void {
    if (!(int) get_option('tj360ai_enabled', 1)) return;
    if (wp_is_post_revision($post_id)) return;

    $url = get_permalink($post_id);
    if (!$url) return;

    $google_status = 'skipped';
    $bing_status   = null;

    // Google Indexing API
    $creds = get_option('tj360ai_google_credentials', '');
    if ($creds) {
        $token = tj360ai_google_get_token();
        if (!is_wp_error($token)) {
            $google_status = tj360ai_google_submit($url, $token);
        } else {
            $google_status = 'error: ' . $token->get_error_message();
        }
    }

    // Bing Webmaster Tools
    $bing_key = get_option('tj360ai_bing_api_key', '');
    if ($bing_key) {
        $bing_status = tj360ai_bing_submit($url, $bing_key);
    }

    tj360ai_log($post_id, $url, $google_status, $bing_status);
}

// ── Google: JWT → Access Token ────────────────────────────────────────────────

function tj360ai_google_get_token(): string|WP_Error {
    $cached = get_transient('tj360ai_google_token');
    if ($cached) return $cached;

    $creds = json_decode(get_option('tj360ai_google_credentials', ''), true);
    if (!$creds || empty($creds['private_key']) || empty($creds['client_email'])) {
        return new WP_Error('no_creds', 'Google service account credentials not configured.');
    }

    $now = time();
    $header  = tj360ai_b64url(json_encode(['alg' => 'RS256', 'typ' => 'JWT']));
    $payload = tj360ai_b64url(json_encode([
        'iss'   => $creds['client_email'],
        'scope' => 'https://www.googleapis.com/auth/indexing',
        'aud'   => 'https://oauth2.googleapis.com/token',
        'iat'   => $now,
        'exp'   => $now + 3600,
    ]));

    $signing_input = $header . '.' . $payload;
    $private_key   = openssl_pkey_get_private($creds['private_key']);
    if (!$private_key) {
        return new WP_Error('bad_key', 'Could not load private key from service account JSON.');
    }

    if (!openssl_sign($signing_input, $signature, $private_key, OPENSSL_ALGO_SHA256)) {
        return new WP_Error('sign_fail', 'Failed to sign JWT — check your private key.');
    }

    $jwt = $signing_input . '.' . tj360ai_b64url($signature);

    $resp = wp_remote_post('https://oauth2.googleapis.com/token', [
        'body'    => [
            'grant_type' => 'urn:ietf:params:oauth:grant-type:jwt-bearer',
            'assertion'  => $jwt,
        ],
        'timeout' => 20,
    ]);

    if (is_wp_error($resp)) return $resp;

    $body = json_decode(wp_remote_retrieve_body($resp), true);
    if (empty($body['access_token'])) {
        $msg = $body['error_description'] ?? $body['error'] ?? 'Unknown error from Google OAuth';
        return new WP_Error('token_fail', $msg);
    }

    $token = $body['access_token'];
    set_transient('tj360ai_google_token', $token, 3500);
    return $token;
}

function tj360ai_b64url(string $data): string {
    return rtrim(strtr(base64_encode($data), '+/', '-_'), '=');
}

// ── Google: Submit URL ────────────────────────────────────────────────────────

function tj360ai_google_submit(string $url, string $token): int|string {
    $resp = wp_remote_post('https://indexing.googleapis.com/v3/urlNotifications:publish', [
        'headers' => [
            'Authorization' => 'Bearer ' . $token,
            'Content-Type'  => 'application/json',
        ],
        'body'    => json_encode(['url' => $url, 'type' => 'URL_UPDATED']),
        'timeout' => 20,
    ]);

    if (is_wp_error($resp)) return $resp->get_error_message();
    return wp_remote_retrieve_response_code($resp);
}

// ── Bing: Submit URL ──────────────────────────────────────────────────────────

function tj360ai_bing_submit(string $url, string $api_key): int|string {
    $site_url = get_site_url();
    $host     = parse_url($site_url, PHP_URL_HOST);

    $resp = wp_remote_post(
        'https://ssl.bing.com/webmaster/api.svc/json/SubmitUrl?apikey=' . rawurlencode($api_key),
        [
            'headers' => ['Content-Type' => 'application/json; charset=utf-8'],
            'body'    => json_encode(['siteUrl' => $site_url, 'url' => $url]),
            'timeout' => 20,
        ]
    );

    if (is_wp_error($resp)) return $resp->get_error_message();
    return wp_remote_retrieve_response_code($resp);
}

// ── Logging ───────────────────────────────────────────────────────────────────

function tj360ai_log(int $post_id, string $url, $google, $bing): void {
    $log   = (array) get_option('tj360ai_submission_log', []);
    $log[] = [
        'time'   => gmdate('Y-m-d H:i:s'),
        'post_id'=> $post_id,
        'title'  => get_the_title($post_id),
        'url'    => $url,
        'google' => $google,
        'bing'   => $bing,
    ];
    // Keep last 50 entries
    if (count($log) > 50) {
        $log = array_slice($log, -50);
    }
    update_option('tj360ai_submission_log', $log);
}
