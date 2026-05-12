<?php
/**
 * Plugin Name: TechJobs360 Auto Scraper
 * Description: Automatically scrapes global tech jobs from free APIs and posts them as job listings every 6 hours. No GitHub, no Python — runs entirely on your WordPress server.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

define('TJ360_SCRAPER_OPTIONS',   'tj360_scraper_settings');
define('TJ360_SCRAPER_DEDUP_KEY', 'tj360_scraper_dedup');
define('TJ360_SCRAPER_LOG_KEY',   'tj360_scraper_log');
define('TJ360_SCRAPER_LOG_LIMIT', 200);
define('TJ360_DEDUP_MAX_DAYS',    60);

// ============================================================
// SCHEDULING
// ============================================================

register_activation_hook(__FILE__, 'tj360_scraper_activate');
function tj360_scraper_activate() {
    if (!wp_next_scheduled('tj360_scraper_cron')) {
        wp_schedule_event(time(), 'tj360_6hours', 'tj360_scraper_cron');
    }
}

register_deactivation_hook(__FILE__, 'tj360_scraper_deactivate');
function tj360_scraper_deactivate() {
    wp_clear_scheduled_hook('tj360_scraper_cron');
}

add_filter('cron_schedules', 'tj360_add_cron_schedule');
function tj360_add_cron_schedule($schedules) {
    $schedules['tj360_6hours'] = [
        'interval' => 6 * HOUR_IN_SECONDS,
        'display'  => 'Every 6 Hours',
    ];
    return $schedules;
}

add_action('tj360_scraper_cron', 'tj360_run_scraper');

// ============================================================
// SETTINGS
// ============================================================

function tj360_scraper_get_settings(): array {
    $defaults = [
        // API Keys (optional — free sources work without keys)
        'adzuna_app_id'    => '',
        'adzuna_app_key'   => '',
        'reed_api_key'     => '',
        'jsearch_api_key'  => '',

        // Sources
        'enable_remotive'     => true,
        'enable_remoteok'     => true,
        'enable_arbeitnow'    => true,
        'enable_jobicy'       => true,
        'enable_himalayas'    => true,
        'enable_adzuna'       => true,
        'enable_reed'         => true,
        'enable_jsearch'      => true,

        // Posting
        'post_status'      => 'publish',
        'max_per_run'      => 50,
        'post_type'        => 'job_listing',
    ];
    $saved = get_option(TJ360_SCRAPER_OPTIONS, []);
    return array_merge($defaults, is_array($saved) ? $saved : []);
}

// ============================================================
// ADMIN MENU
// ============================================================

add_action('admin_menu', 'tj360_scraper_menu');
function tj360_scraper_menu() {
    add_menu_page(
        'TJ360 Auto Scraper',
        'TJ360 Scraper',
        'manage_options',
        'tj360-scraper',
        'tj360_scraper_render_page',
        'dashicons-download',
        30
    );
}

add_action('admin_init', 'tj360_scraper_register_settings');
function tj360_scraper_register_settings() {
    register_setting('tj360_scraper_group', TJ360_SCRAPER_OPTIONS, [
        'sanitize_callback' => 'tj360_scraper_sanitize_settings',
    ]);
}

function tj360_scraper_sanitize_settings($input): array {
    $clean = [];
    $strings = ['adzuna_app_id', 'adzuna_app_key', 'reed_api_key', 'jsearch_api_key', 'post_status', 'post_type'];
    foreach ($strings as $f) {
        $clean[$f] = sanitize_text_field($input[$f] ?? '');
    }
    $bools = ['enable_remotive', 'enable_remoteok', 'enable_arbeitnow', 'enable_jobicy',
              'enable_himalayas', 'enable_adzuna', 'enable_reed', 'enable_jsearch'];
    foreach ($bools as $f) {
        $clean[$f] = !empty($input[$f]);
    }
    $clean['max_per_run'] = max(5, min(200, intval($input['max_per_run'] ?? 50)));
    return $clean;
}

// ============================================================
// ADMIN PAGE
// ============================================================

function tj360_scraper_render_page() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');

    // Handle manual run
    if (isset($_POST['tj360_run_now']) && check_admin_referer('tj360_run_now')) {
        $count = tj360_run_scraper();
        echo '<div class="notice notice-success"><p>Scraper ran — <strong>' . intval($count) . '</strong> new jobs posted!</p></div>';
    }
    // Handle clear dedup
    if (isset($_POST['tj360_clear_dedup']) && check_admin_referer('tj360_clear_dedup')) {
        delete_option(TJ360_SCRAPER_DEDUP_KEY);
        echo '<div class="notice notice-success"><p>Duplicate tracker cleared — all jobs can be re-fetched.</p></div>';
    }
    // Handle clear log
    if (isset($_POST['tj360_clear_log']) && check_admin_referer('tj360_clear_log')) {
        delete_option(TJ360_SCRAPER_LOG_KEY);
        echo '<div class="notice notice-success"><p>Log cleared.</p></div>';
    }

    $opts      = tj360_scraper_get_settings();
    $log       = array_reverse(get_option(TJ360_SCRAPER_LOG_KEY, []));
    $dedup     = get_option(TJ360_SCRAPER_DEDUP_KEY, []);
    $next_run  = wp_next_scheduled('tj360_scraper_cron');
    $job_count = wp_count_posts($opts['post_type'])->publish ?? 0;

    if (isset($_GET['settings-updated'])) {
        echo '<div class="notice notice-success is-dismissible"><p>Settings saved.</p></div>';
    }
    ?>
    <div class="wrap">
    <h1>TechJobs360 Auto Scraper</h1>

    <!-- STATUS BAR -->
    <div style="display:flex;gap:20px;flex-wrap:wrap;margin:16px 0">
        <?php
        $stats = [
            ['Published Jobs',  number_format($job_count),                         '#0073aa'],
            ['Tracked (dedup)', number_format(count($dedup)),                       '#46b450'],
            ['Next Run',        $next_run ? human_time_diff($next_run) . ' away' : 'Not scheduled', '#f56e28'],
        ];
        foreach ($stats as [$label, $val, $color]):
        ?>
        <div style="background:#fff;border-left:4px solid <?php echo $color ?>;padding:12px 20px;border-radius:4px;box-shadow:0 1px 3px rgba(0,0,0,.1);min-width:160px">
            <div style="font-size:22px;font-weight:bold;color:<?php echo $color ?>"><?php echo esc_html($val) ?></div>
            <div style="color:#666;font-size:12px"><?php echo esc_html($label) ?></div>
        </div>
        <?php endforeach; ?>
    </div>

    <!-- MANUAL RUN -->
    <div style="display:flex;gap:12px;margin-bottom:24px">
        <form method="post">
            <?php wp_nonce_field('tj360_run_now'); ?>
            <button type="submit" name="tj360_run_now" class="button button-primary button-large">
                ▶ Run Scraper Now
            </button>
        </form>
        <form method="post" onsubmit="return confirm('Clear all duplicate tracking? Jobs can be re-posted.')">
            <?php wp_nonce_field('tj360_clear_dedup'); ?>
            <button type="submit" name="tj360_clear_dedup" class="button button-large">Reset Duplicate Tracker</button>
        </form>
    </div>

    <!-- SETTINGS FORM -->
    <form method="post" action="options.php">
        <?php settings_fields('tj360_scraper_group'); ?>

        <h2 style="background:#0073aa;color:#fff;padding:8px 14px;border-radius:4px">Job Sources</h2>
        <table class="form-table">
            <tr>
                <th>Free Sources (no keys needed)</th>
                <td>
                    <?php
                    $free = ['enable_remotive' => 'Remotive', 'enable_remoteok' => 'RemoteOK',
                             'enable_arbeitnow' => 'Arbeitnow', 'enable_jobicy' => 'Jobicy',
                             'enable_himalayas' => 'Himalayas'];
                    foreach ($free as $key => $label):
                    ?>
                    <label style="margin-right:20px">
                        <input type="checkbox" name="<?php echo TJ360_SCRAPER_OPTIONS ?>[<?php echo $key ?>]" value="1"
                            <?php checked($opts[$key]) ?>> <?php echo $label ?>
                    </label>
                    <?php endforeach; ?>
                </td>
            </tr>
            <tr>
                <th>Adzuna API <small>(optional)</small></th>
                <td>
                    <label><input type="checkbox" name="<?php echo TJ360_SCRAPER_OPTIONS ?>[enable_adzuna]" value="1" <?php checked($opts['enable_adzuna']) ?>> Enable</label><br><br>
                    <input type="text" class="regular-text" placeholder="App ID"
                        name="<?php echo TJ360_SCRAPER_OPTIONS ?>[adzuna_app_id]"
                        value="<?php echo esc_attr($opts['adzuna_app_id']) ?>">
                    <input type="password" class="regular-text" placeholder="App Key"
                        name="<?php echo TJ360_SCRAPER_OPTIONS ?>[adzuna_app_key]"
                        value="<?php echo esc_attr($opts['adzuna_app_key']) ?>">
                    <p class="description">Get free keys at <a href="https://developer.adzuna.com/" target="_blank">developer.adzuna.com</a></p>
                </td>
            </tr>
            <tr>
                <th>Reed API <small>(UK jobs, optional)</small></th>
                <td>
                    <label><input type="checkbox" name="<?php echo TJ360_SCRAPER_OPTIONS ?>[enable_reed]" value="1" <?php checked($opts['enable_reed']) ?>> Enable</label><br><br>
                    <input type="password" class="regular-text" placeholder="Reed API Key"
                        name="<?php echo TJ360_SCRAPER_OPTIONS ?>[reed_api_key]"
                        value="<?php echo esc_attr($opts['reed_api_key']) ?>">
                    <p class="description">Get free key at <a href="https://www.reed.co.uk/developers" target="_blank">reed.co.uk/developers</a></p>
                </td>
            </tr>
            <tr>
                <th>JSearch API <small>(RapidAPI, optional)</small></th>
                <td>
                    <label><input type="checkbox" name="<?php echo TJ360_SCRAPER_OPTIONS ?>[enable_jsearch]" value="1" <?php checked($opts['enable_jsearch']) ?>> Enable</label><br><br>
                    <input type="password" class="regular-text" placeholder="RapidAPI Key"
                        name="<?php echo TJ360_SCRAPER_OPTIONS ?>[jsearch_api_key]"
                        value="<?php echo esc_attr($opts['jsearch_api_key']) ?>">
                    <p class="description">Get key at <a href="https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch" target="_blank">rapidapi.com</a></p>
                </td>
            </tr>
        </table>

        <h2 style="background:#46b450;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">Posting Settings</h2>
        <table class="form-table">
            <tr>
                <th>Max Jobs Per Run</th>
                <td>
                    <input type="number" class="small-text" min="5" max="200"
                        name="<?php echo TJ360_SCRAPER_OPTIONS ?>[max_per_run]"
                        value="<?php echo intval($opts['max_per_run']) ?>">
                    <p class="description">Maximum new jobs to post in each 6-hour run.</p>
                </td>
            </tr>
            <tr>
                <th>Post Status</th>
                <td>
                    <select name="<?php echo TJ360_SCRAPER_OPTIONS ?>[post_status]">
                        <option value="publish" <?php selected($opts['post_status'], 'publish') ?>>Publish immediately</option>
                        <option value="draft"   <?php selected($opts['post_status'], 'draft')   ?>>Save as draft</option>
                    </select>
                </td>
            </tr>
        </table>

        <?php submit_button('Save Settings'); ?>
    </form>

    <!-- ACTIVITY LOG -->
    <hr>
    <div style="display:flex;justify-content:space-between;align-items:center">
        <h2>Activity Log</h2>
        <form method="post">
            <?php wp_nonce_field('tj360_clear_log'); ?>
            <button type="submit" name="tj360_clear_log" class="button">Clear Log</button>
        </form>
    </div>
    <?php if (empty($log)): ?>
        <p><em>No runs yet. Click "Run Scraper Now" to test.</em></p>
    <?php else: ?>
        <table class="widefat striped" style="max-width:900px">
            <thead><tr><th width="160">Time</th><th>Message</th></tr></thead>
            <tbody>
            <?php foreach (array_slice($log, 0, 100) as $e):
                $color = strpos($e['msg'], 'ERROR') !== false ? '#c00' :
                        (strpos($e['msg'], 'Posted') !== false ? '#090' : '#555');
            ?>
                <tr>
                    <td style="font-size:12px"><?php echo esc_html($e['time']) ?></td>
                    <td style="color:<?php echo $color ?>"><?php echo esc_html($e['msg']) ?></td>
                </tr>
            <?php endforeach; ?>
            </tbody>
        </table>
    <?php endif; ?>
    </div>
    <?php
}

// ============================================================
// LOGGING
// ============================================================

function tj360_log(string $msg) {
    $log   = get_option(TJ360_SCRAPER_LOG_KEY, []);
    $log[] = ['time' => current_time('mysql'), 'msg' => $msg];
    if (count($log) > TJ360_SCRAPER_LOG_LIMIT) {
        $log = array_slice($log, -TJ360_SCRAPER_LOG_LIMIT);
    }
    update_option(TJ360_SCRAPER_LOG_KEY, $log);
}

// ============================================================
// DEDUP
// ============================================================

function tj360_dedup_load(): array {
    $data = get_option(TJ360_SCRAPER_DEDUP_KEY, []);
    // Prune old entries
    $cutoff = time() - (TJ360_DEDUP_MAX_DAYS * DAY_IN_SECONDS);
    return array_filter($data, fn($ts) => $ts > $cutoff);
}

function tj360_dedup_save(array $dedup) {
    update_option(TJ360_SCRAPER_DEDUP_KEY, $dedup);
}

function tj360_dedup_hash(array $job): string {
    $key = ($job['url'] ?? '') ?: (($job['title'] ?? '') . ($job['company'] ?? ''));
    return md5($key);
}

// ============================================================
// MAIN SCRAPER
// ============================================================

function tj360_run_scraper(): int {
    $opts    = tj360_scraper_get_settings();
    $dedup   = tj360_dedup_load();
    $total   = 0;
    $max     = intval($opts['max_per_run']);

    tj360_log("=== Scraper started ===");

    // Define queries — India + global tech jobs
    $queries = [
        'remote software engineer',
        'remote developer',
        'frontend developer',
        'backend developer',
        'full stack developer',
        'python developer',
        'react developer',
        'node.js developer',
        'devops engineer',
        'data engineer',
        'machine learning engineer',
        'software engineer India',
        'developer India remote',
        'tech jobs India',
        'IT jobs Bengaluru',
        'software jobs Mumbai',
        'developer Delhi remote',
    ];

    $all_jobs = [];

    foreach ($queries as $query) {
        if ($total >= $max) break;

        // FREE SOURCES
        if ($opts['enable_remotive'])  $all_jobs = array_merge($all_jobs, tj360_fetch_remotive($query));
        if ($opts['enable_remoteok'])  $all_jobs = array_merge($all_jobs, tj360_fetch_remoteok($query));
        if ($opts['enable_arbeitnow']) $all_jobs = array_merge($all_jobs, tj360_fetch_arbeitnow($query));
        if ($opts['enable_jobicy'])    $all_jobs = array_merge($all_jobs, tj360_fetch_jobicy($query));
        if ($opts['enable_himalayas']) $all_jobs = array_merge($all_jobs, tj360_fetch_himalayas($query));

        // PAID/API SOURCES
        if ($opts['enable_adzuna'] && $opts['adzuna_app_id']) {
            foreach (['us', 'gb', 'in', 'ca', 'au'] as $country) {
                $all_jobs = array_merge($all_jobs, tj360_fetch_adzuna($query, $country, $opts));
            }
        }
        if ($opts['enable_reed'] && $opts['reed_api_key']) {
            $all_jobs = array_merge($all_jobs, tj360_fetch_reed($query, $opts));
        }
        if ($opts['enable_jsearch'] && $opts['jsearch_api_key']) {
            $all_jobs = array_merge($all_jobs, tj360_fetch_jsearch($query, $opts));
        }
    }

    tj360_log("Fetched " . count($all_jobs) . " total candidates");

    // Post new jobs
    foreach ($all_jobs as $job) {
        if ($total >= $max) break;
        if (empty($job['title'])) continue;

        $hash = tj360_dedup_hash($job);
        if (isset($dedup[$hash])) continue;

        $post_id = tj360_post_job($job, $opts);
        if ($post_id) {
            $dedup[$hash] = time();
            $total++;
            tj360_log("Posted: " . $job['title'] . " @ " . ($job['company'] ?? 'Unknown'));
        }
    }

    tj360_dedup_save($dedup);
    tj360_log("=== Done. New jobs posted: {$total} ===");

    return $total;
}

// ============================================================
// POST JOB TO WORDPRESS
// ============================================================

function tj360_post_job(array $job, array $opts): ?int {
    $title    = wp_strip_all_tags($job['title'] ?? 'Tech Job');
    $company  = wp_strip_all_tags($job['company'] ?? '');
    $location = wp_strip_all_tags($job['location'] ?? 'Remote');
    $url      = esc_url_raw($job['url'] ?? '');
    $desc     = wp_kses_post($job['description'] ?? '');

    // Build content
    $content  = '<p><strong>Company:</strong> ' . esc_html($company) . '</p>';
    $content .= '<p><strong>Location:</strong> ' . esc_html($location) . '</p>';
    if ($url) $content .= '<p><strong>Apply:</strong> <a href="' . esc_url($url) . '" target="_blank" rel="noopener">Apply Now</a></p>';
    $content .= '<hr>' . $desc;

    $post_data = [
        'post_title'   => $title,
        'post_content' => $content,
        'post_status'  => $opts['post_status'] ?? 'publish',
        'post_type'    => $opts['post_type']   ?? 'job_listing',
        'post_author'  => 1,
    ];

    $post_id = wp_insert_post($post_data, true);
    if (is_wp_error($post_id)) {
        tj360_log("ERROR posting '{$title}': " . $post_id->get_error_message());
        return null;
    }

    // Set WP Job Manager meta fields
    update_post_meta($post_id, '_company_name',  $company);
    update_post_meta($post_id, '_job_location',  $location);
    update_post_meta($post_id, '_application',   $url);
    update_post_meta($post_id, '_filled',        '0');
    update_post_meta($post_id, '_featured',      '0');

    // Try to fetch and set company logo
    if ($company) {
        $domain = tj360_guess_domain($company);
        if ($domain) {
            $logo_url = "https://logo.clearbit.com/{$domain}";
            tj360_set_logo_from_url($post_id, $logo_url, $company);
        }
    }

    return $post_id;
}

function tj360_guess_domain(string $company): string {
    $slug = strtolower(preg_replace('/[^a-zA-Z0-9]/', '', $company));
    return $slug ? "{$slug}.com" : '';
}

function tj360_set_logo_from_url(int $post_id, string $url, string $company) {
    $response = wp_remote_get($url, ['timeout' => 5]);
    if (is_wp_error($response)) return;
    $code = wp_remote_retrieve_response_code($response);
    if ($code !== 200) return;

    $content_type = wp_remote_retrieve_header($response, 'content-type');
    if (strpos($content_type, 'image') === false) return;

    $image_data = wp_remote_retrieve_body($response);
    $ext        = strpos($content_type, 'png') !== false ? 'png' : 'jpg';
    $filename   = sanitize_file_name($company) . '-logo.' . $ext;

    $upload = wp_upload_bits($filename, null, $image_data);
    if ($upload['error']) return;

    $attachment = [
        'post_mime_type' => $content_type,
        'post_title'     => $company . ' Logo',
        'post_content'   => '',
        'post_status'    => 'inherit',
    ];

    $attach_id = wp_insert_attachment($attachment, $upload['file'], $post_id);
    if (!is_wp_error($attach_id)) {
        require_once ABSPATH . 'wp-admin/includes/image.php';
        $attach_data = wp_generate_attachment_metadata($attach_id, $upload['file']);
        wp_update_attachment_metadata($attach_id, $attach_data);
        set_post_thumbnail($post_id, $attach_id);
    }
}

// ============================================================
// API FETCHERS
// ============================================================

function tj360_fetch_remotive(string $query): array {
    $resp = wp_remote_get('https://remotive.com/api/remote-jobs?' . http_build_query(['search' => $query]), ['timeout' => 15]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['jobs'] ?? [] as $j) {
        $jobs[] = [
            'title'       => $j['title'] ?? '',
            'company'     => $j['company_name'] ?? '',
            'location'    => $j['candidate_required_location'] ?? 'Remote',
            'url'         => $j['url'] ?? '',
            'description' => wp_strip_all_tags($j['description'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_remoteok(string $query): array {
    static $cache = null;
    if ($cache === null) {
        $resp  = wp_remote_get('https://remoteok.com/api', ['timeout' => 15, 'headers' => ['User-Agent' => 'TechJobs360Scraper/1.0']]);
        $cache = (!is_wp_error($resp) && wp_remote_retrieve_response_code($resp) === 200)
            ? json_decode(wp_remote_retrieve_body($resp), true) : [];
    }
    $qlow = strtolower($query);
    $jobs = [];
    foreach ((array)$cache as $j) {
        if (empty($j['id'])) continue;
        $text = strtolower(($j['position'] ?? '') . ' ' . ($j['company'] ?? '') . ' ' . implode(' ', $j['tags'] ?? []));
        if ($qlow && strpos($text, $qlow) === false) continue;
        $jobs[] = [
            'title'       => $j['position'] ?? '',
            'company'     => $j['company'] ?? '',
            'location'    => $j['location'] ?? 'Remote',
            'url'         => $j['url'] ?? "https://remoteok.com/remote-jobs/{$j['id']}",
            'description' => wp_strip_all_tags($j['description'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_arbeitnow(string $query): array {
    static $cache = null;
    if ($cache === null) {
        $resp  = wp_remote_get('https://arbeitnow.com/api/job-board-api', ['timeout' => 15]);
        $cache = (!is_wp_error($resp) && wp_remote_retrieve_response_code($resp) === 200)
            ? json_decode(wp_remote_retrieve_body($resp), true) : [];
    }
    $qlow = strtolower($query);
    $jobs = [];
    foreach (($cache['data'] ?? []) as $j) {
        if ($qlow && strpos(strtolower($j['title'] ?? ''), $qlow) === false) continue;
        $jobs[] = [
            'title'       => $j['title'] ?? '',
            'company'     => $j['company_name'] ?? '',
            'location'    => $j['location'] ?? 'Remote',
            'url'         => $j['url'] ?? '',
            'description' => wp_strip_all_tags($j['description'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_jobicy(string $query): array {
    $resp = wp_remote_get('https://jobicy.com/api/v2/remote-jobs?' . http_build_query(['count' => 50, 'tag' => $query]), ['timeout' => 15]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['jobs'] ?? [] as $j) {
        $jobs[] = [
            'title'       => $j['jobTitle'] ?? '',
            'company'     => $j['companyName'] ?? '',
            'location'    => $j['jobGeo'] ?? 'Remote',
            'url'         => $j['url'] ?? '',
            'description' => wp_strip_all_tags($j['jobDescription'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_himalayas(string $query): array {
    $resp = wp_remote_get('https://himalayas.app/jobs/api?' . http_build_query(['q' => $query, 'limit' => 30]), ['timeout' => 15]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['jobs'] ?? [] as $j) {
        $jobs[] = [
            'title'       => $j['title'] ?? '',
            'company'     => $j['companyName'] ?? '',
            'location'    => is_array($j['locationRestrictions'] ?? null) ? implode(', ', $j['locationRestrictions']) : 'Remote',
            'url'         => 'https://himalayas.app/jobs/' . ($j['slug'] ?? ''),
            'description' => wp_strip_all_tags($j['description'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_adzuna(string $query, string $country, array $opts): array {
    $resp = wp_remote_get("https://api.adzuna.com/v1/api/jobs/{$country}/search/1?" . http_build_query([
        'app_id'           => $opts['adzuna_app_id'],
        'app_key'          => $opts['adzuna_app_key'],
        'results_per_page' => 20,
        'what'             => $query,
        'content-type'     => 'application/json',
    ]), ['timeout' => 15]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['results'] ?? [] as $j) {
        $co  = $j['company'] ?? [];
        $loc = $j['location'] ?? [];
        $jobs[] = [
            'title'       => $j['title'] ?? '',
            'company'     => is_array($co) ? ($co['display_name'] ?? '') : $co,
            'location'    => is_array($loc) ? ($loc['display_name'] ?? '') : $loc,
            'url'         => $j['redirect_url'] ?? '',
            'description' => wp_strip_all_tags($j['description'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_reed(string $query, array $opts): array {
    $resp = wp_remote_get('https://www.reed.co.uk/api/1.0/search?' . http_build_query([
        'keywords'      => $query,
        'resultsToTake' => 25,
    ]), ['timeout' => 15, 'headers' => ['Authorization' => 'Basic ' . base64_encode($opts['reed_api_key'] . ':')]]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['results'] ?? [] as $j) {
        $jobs[] = [
            'title'       => $j['jobTitle'] ?? '',
            'company'     => $j['employerName'] ?? '',
            'location'    => $j['locationName'] ?? 'UK',
            'url'         => $j['jobUrl'] ?? '',
            'description' => wp_strip_all_tags($j['jobDescription'] ?? ''),
        ];
    }
    return $jobs;
}

function tj360_fetch_jsearch(string $query, array $opts): array {
    $resp = wp_remote_get('https://jsearch.p.rapidapi.com/search?' . http_build_query([
        'query'     => $query,
        'num_pages' => 1,
    ]), ['timeout' => 15, 'headers' => [
        'X-RapidAPI-Key'  => $opts['jsearch_api_key'],
        'X-RapidAPI-Host' => 'jsearch.p.rapidapi.com',
    ]]);
    if (is_wp_error($resp) || wp_remote_retrieve_response_code($resp) !== 200) return [];
    $data = json_decode(wp_remote_retrieve_body($resp), true);
    $jobs = [];
    foreach ($data['data'] ?? [] as $j) {
        $jobs[] = [
            'title'       => $j['job_title'] ?? '',
            'company'     => $j['employer_name'] ?? '',
            'location'    => $j['job_city'] ?? 'Remote',
            'url'         => $j['job_apply_link'] ?? '',
            'description' => wp_strip_all_tags($j['job_description'] ?? ''),
        ];
    }
    return $jobs;
}
