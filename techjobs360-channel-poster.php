<?php
/**
 * Plugin Name: TechJobs360 Scraper Companion
 * Description: Source toggle controls, draft-backlog clearer, capability fixer, and channel notifications (Telegram/WhatsApp/Slack/Discord). Complements (does NOT replace) the TechJobs360 Automation Pro auto-poster.
 * Version: 2.2.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// CONSTANTS
// ============================================================
define('TJ360_CHANNEL_POSTER_VERSION', '2.1.0');
define('TJ360_OPTIONS_KEY', 'tj360_channel_poster_settings');
define('TJ360_SOURCES_KEY', 'tj360_sources_settings');

// ============================================================
// CAPABILITIES — ensure admin can publish WP Job Manager listings
// ============================================================
// Fixes silent draft-only posting via REST API where the user has
// publish_posts but not publish_job_listings (WPJM uses custom caps).

register_activation_hook(__FILE__, 'tj360_grant_job_listing_caps');
add_action('admin_init', 'tj360_grant_job_listing_caps');

function tj360_grant_job_listing_caps() {
    $role = get_role('administrator');
    if (!$role) return;
    $job_caps = [
        'edit_job_listing', 'read_job_listing', 'delete_job_listing',
        'edit_job_listings', 'edit_others_job_listings', 'publish_job_listings',
        'read_private_job_listings', 'delete_job_listings',
        'delete_private_job_listings', 'delete_published_job_listings',
        'delete_others_job_listings', 'edit_private_job_listings',
        'edit_published_job_listings', 'manage_job_listings',
    ];
    $changed = false;
    foreach ($job_caps as $cap) {
        if (!$role->has_cap($cap)) {
            $role->add_cap($cap);
            $changed = true;
        }
    }
    if ($changed) {
        update_option('tj360_caps_granted_at', current_time('c'));
    }
}

// ============================================================
// JOB SOURCES — definitions, options, REST endpoint
// ============================================================

function tj360_source_definitions(): array {
    return [
        // ── Premium (require API keys) ──────────────────────────
        'jsearch'        => ['label' => 'JSearch (RapidAPI)',     'badge' => 'premium', 'desc' => 'Requires JSEARCH_API_KEY secret',         'default' => true],
        'adzuna'         => ['label' => 'Adzuna',                 'badge' => 'premium', 'desc' => 'Global jobs — requires Adzuna API keys',  'default' => true],
        'reed'           => ['label' => 'Reed UK',                'badge' => 'premium', 'desc' => 'UK jobs — requires REED_API_KEY secret',  'default' => true],
        // ── Free APIs ───────────────────────────────────────────
        'remotive'       => ['label' => 'Remotive',               'badge' => 'free',    'desc' => 'Free remote tech jobs API',               'default' => true],
        'remoteok'       => ['label' => 'RemoteOK',               'badge' => 'free',    'desc' => 'One of the largest free remote boards',   'default' => true],
        'arbeitnow'      => ['label' => 'Arbeitnow',              'badge' => 'free',    'desc' => 'Free European remote jobs',               'default' => true],
        'jobicy'         => ['label' => 'Jobicy',                 'badge' => 'free',    'desc' => 'Free remote jobs, good tech coverage',    'default' => true],
        'himalayas'      => ['label' => 'Himalayas',              'badge' => 'free',    'desc' => 'Modern free remote job board',            'default' => true],
        'weworkremotely' => ['label' => 'WeWorkRemotely',         'badge' => 'free',    'desc' => 'Established remote-only job board',       'default' => true],
        // ── India-specific ──────────────────────────────────────
        'india_naukri'   => ['label' => 'Naukri (India)',         'badge' => 'india',   'desc' => 'India\'s largest job board',             'default' => false],
        'india_shine'    => ['label' => 'Shine (India)',          'badge' => 'india',   'desc' => 'Indian jobs from Shine.com',              'default' => false],
        'india_foundit'  => ['label' => 'Foundit / Monster India','badge' => 'india',   'desc' => 'Jobs from Foundit (ex-Monster India)',    'default' => false],
        'india_iimjobs'  => ['label' => 'IIMJobs (India)',        'badge' => 'india',   'desc' => 'Premium Indian management & tech jobs',   'default' => false],
        // ── HTML scrapers (fragile) ─────────────────────────────
        'indeed'         => ['label' => 'Indeed (HTML scraper)',  'badge' => 'scraper', 'desc' => 'Fragile HTML scrape — may break anytime','default' => false],
        'linkedin'       => ['label' => 'LinkedIn (HTML scraper)','badge' => 'scraper', 'desc' => 'Very fragile — high bot-detection risk',  'default' => false],
    ];
}

function tj360_get_source_settings(): array {
    $defs   = tj360_source_definitions();
    $saved  = get_option(TJ360_SOURCES_KEY, []);
    $result = [];
    foreach ($defs as $key => $def) {
        $result[$key] = isset($saved[$key]) ? (bool) $saved[$key] : $def['default'];
    }
    return $result;
}

function tj360_sanitize_sources(array $input): array {
    $clean = [];
    foreach (array_keys(tj360_source_definitions()) as $key) {
        $clean[$key] = !empty($input[$key]);
    }
    return $clean;
}

add_action('admin_init', 'tj360_register_sources_settings');
function tj360_register_sources_settings() {
    register_setting('tj360_sources_group', TJ360_SOURCES_KEY, ['sanitize_callback' => 'tj360_sanitize_sources']);
}

// REST endpoint: GET /wp-json/tj360/v1/sources  (public — scraper polls this)
//               POST /wp-json/tj360/v1/sources  (admin-only — toggle from API)
add_action('rest_api_init', 'tj360_register_sources_rest_route');
function tj360_register_sources_rest_route() {
    register_rest_route('tj360/v1', '/sources', [
        [
            'methods'             => 'GET',
            'callback'            => 'tj360_rest_get_sources',
            'permission_callback' => '__return_true',
        ],
        [
            'methods'             => 'POST',
            'callback'            => 'tj360_rest_update_sources',
            'permission_callback' => fn() => current_user_can('manage_options'),
            'args'                => ['sources' => ['type' => 'object', 'required' => true]],
        ],
    ]);
}

function tj360_rest_get_sources(WP_REST_Request $request): WP_REST_Response {
    $enabled = array_keys(array_filter(tj360_get_source_settings()));
    return new WP_REST_Response([
        'enabled'  => $enabled,
        'all'      => tj360_get_source_settings(),
        'updated'  => get_option(TJ360_SOURCES_KEY . '_updated', 'never'),
    ], 200);
}

function tj360_rest_update_sources(WP_REST_Request $request): WP_REST_Response {
    $sources = $request->get_param('sources');
    $clean   = tj360_sanitize_sources((array) $sources);
    update_option(TJ360_SOURCES_KEY, $clean);
    update_option(TJ360_SOURCES_KEY . '_updated', current_time('c'));
    return new WP_REST_Response(['success' => true, 'enabled' => array_keys(array_filter($clean))], 200);
}

// ============================================================
// ADMIN SETTINGS PAGE
// ============================================================

add_action('admin_menu', 'tj360_add_settings_page');
function tj360_add_settings_page() {
    add_options_page(
        'TechJobs360 Channel Poster',
        'TJ360 Channels',
        'manage_options',
        'tj360-channel-poster',
        'tj360_render_settings_page'
    );
}

add_action('admin_init', 'tj360_register_settings');
function tj360_register_settings() {
    register_setting(
        'tj360_channel_poster_group',
        TJ360_OPTIONS_KEY,
        ['sanitize_callback' => 'tj360_sanitize_settings']
    );
}

function tj360_get_settings(): array {
    $defaults = [
        // Telegram
        'telegram_enabled'     => false,
        'telegram_bot_token'   => '',
        'telegram_channel_id'  => '',
        'telegram_message_tpl' => "🚀 New Tech Job!\n\n*{title}*\n🏢 {company}\n📍 {location}\n\n🔗 {url}",

        // WhatsApp (via Twilio)
        'whatsapp_enabled'      => false,
        'whatsapp_account_sid'  => '',
        'whatsapp_auth_token'   => '',
        'whatsapp_from'         => '',   // e.g. whatsapp:+14155238886
        'whatsapp_to'           => '',   // e.g. whatsapp:+1234567890 (group or individual)
        'whatsapp_message_tpl'  => "🚀 New Tech Job!\n\n{title}\n🏢 {company}\n📍 {location}\n\n🔗 {url}",

        // Slack
        'slack_enabled'         => false,
        'slack_webhook_url'     => '',
        'slack_channel'         => '#jobs',
        'slack_username'        => 'TechJobs360',
        'slack_icon_emoji'      => ':briefcase:',

        // Discord
        'discord_enabled'       => false,
        'discord_webhook_url'   => '',
        'discord_username'      => 'TechJobs360',

        // General
        'post_types'            => ['job_listing'],
        'notify_on_status'      => ['publish'],
        'batch_delay_seconds'   => 2,
        'max_message_length'    => 200,
    ];

    $saved = get_option(TJ360_OPTIONS_KEY, []);
    return array_merge($defaults, is_array($saved) ? $saved : []);
}

function tj360_sanitize_settings(array $input): array {
    $clean = [];

    // Booleans
    foreach (['telegram_enabled', 'whatsapp_enabled', 'slack_enabled', 'discord_enabled'] as $field) {
        $clean[$field] = !empty($input[$field]);
    }

    // Strings
    $string_fields = [
        'telegram_bot_token', 'telegram_channel_id', 'telegram_message_tpl',
        'whatsapp_account_sid', 'whatsapp_auth_token', 'whatsapp_from', 'whatsapp_to', 'whatsapp_message_tpl',
        'slack_webhook_url', 'slack_channel', 'slack_username', 'slack_icon_emoji',
        'discord_webhook_url', 'discord_username',
    ];
    foreach ($string_fields as $field) {
        $clean[$field] = isset($input[$field]) ? sanitize_text_field($input[$field]) : '';
    }

    // Textarea fields (allow newlines)
    foreach (['telegram_message_tpl', 'whatsapp_message_tpl'] as $field) {
        $clean[$field] = isset($input[$field]) ? sanitize_textarea_field($input[$field]) : '';
    }

    // Integer
    $clean['batch_delay_seconds'] = max(0, intval($input['batch_delay_seconds'] ?? 2));
    $clean['max_message_length']  = max(50, min(4096, intval($input['max_message_length'] ?? 200)));

    return $clean;
}

function tj360_render_settings_page() {
    if (!current_user_can('manage_options')) {
        wp_die(__('You do not have permission to access this page.'));
    }

    $tab  = sanitize_key($_GET['tab'] ?? 'channels');
    $opts = tj360_get_settings();

    if (isset($_GET['settings-updated'])) {
        $u = sanitize_key($_GET['settings-updated']);
        if ($u === 'bulk_published') {
            $count = intval($_GET['count'] ?? 0);
            $total = intval($_GET['total'] ?? 0);
            $msg = sprintf('🎉 Published %d of %d draft jobs! Visit your site to see them live.', $count, $total);
        } elseif ($u === 'test_sent') {
            $msg = 'Test notification sent!';
        } elseif ($u === 'no_posts') {
            $msg = 'No published jobs found to test with.';
        } else {
            $msg = 'Settings saved.';
        }
        echo '<div class="notice notice-success is-dismissible"><p><strong>' . esc_html($msg) . '</strong></p></div>';
    }
    ?>
    <div class="wrap">
        <h1>TechJobs360 Automation Pro</h1>

        <style>
            .tj360-tabs { display:flex; gap:4px; margin:16px 0; border-bottom:2px solid #ddd; }
            .tj360-tabs a {
                padding:8px 18px; text-decoration:none; font-weight:600;
                border:2px solid transparent; border-bottom:none; border-radius:4px 4px 0 0;
                color:#555; background:#f5f5f5;
            }
            .tj360-tabs a.active { background:#fff; border-color:#ddd; color:#0073aa; margin-bottom:-2px; }
            /* Toggle switch */
            .tj360-source-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:12px; margin:16px 0; }
            .tj360-source-card {
                display:flex; align-items:center; justify-content:space-between;
                padding:12px 16px; border:1px solid #e0e0e0; border-radius:8px;
                background:#fafafa; gap:12px;
            }
            .tj360-source-card:hover { border-color:#0073aa; background:#f0f7ff; }
            .tj360-source-info { flex:1; }
            .tj360-source-info strong { display:block; font-size:13px; color:#1d2327; }
            .tj360-source-info small { color:#777; font-size:11px; }
            .tj360-badge {
                display:inline-block; font-size:10px; font-weight:700; padding:1px 6px;
                border-radius:3px; text-transform:uppercase; margin-left:5px; vertical-align:middle;
            }
            .badge-free    { background:#d4edda; color:#155724; }
            .badge-premium { background:#fff3cd; color:#856404; }
            .badge-india   { background:#cce5ff; color:#004085; }
            .badge-scraper { background:#f8d7da; color:#721c24; }
            /* iOS-style toggle */
            .tj360-toggle { position:relative; display:inline-block; width:46px; height:26px; flex-shrink:0; }
            .tj360-toggle input { opacity:0; width:0; height:0; }
            .tj360-slider {
                position:absolute; cursor:pointer; inset:0;
                background:#ccc; border-radius:26px; transition:.3s;
            }
            .tj360-slider:before {
                content:''; position:absolute;
                height:20px; width:20px; left:3px; bottom:3px;
                background:#fff; border-radius:50%; transition:.3s;
                box-shadow:0 1px 3px rgba(0,0,0,.3);
            }
            .tj360-toggle input:checked + .tj360-slider { background:#0073aa; }
            .tj360-toggle input:checked + .tj360-slider:before { transform:translateX(20px); }
            .tj360-source-group-title {
                font-size:12px; font-weight:700; text-transform:uppercase;
                color:#888; letter-spacing:.5px; margin:20px 0 8px; grid-column:1/-1;
            }
        </style>

        <nav class="tj360-tabs">
            <a href="?page=tj360-channel-poster&tab=sources"   class="<?php echo $tab==='sources'  ?'active':''; ?>">🔌 Job Sources</a>
            <a href="?page=tj360-channel-poster&tab=channels"  class="<?php echo $tab==='channels' ?'active':''; ?>">📢 Channels</a>
            <a href="?page=tj360-channel-poster&tab=general"   class="<?php echo $tab==='general'  ?'active':''; ?>">⚙️ General</a>
        </nav>

        <?php if ($tab === 'sources'): ?>

            <?php
            // Show a banner with draft count + Publish-All button
            $draft_count = wp_count_posts('job_listing')->draft ?? 0;
            if ($draft_count > 0):
            ?>
            <div style="background:#fff8e1;border-left:4px solid #ff9800;padding:14px 18px;margin:16px 0;border-radius:0 6px 6px 0;display:flex;align-items:center;justify-content:space-between;gap:16px;">
                <div>
                    <strong style="font-size:15px;">📋 <?php echo number_format($draft_count); ?> draft job<?php echo $draft_count == 1 ? '' : 's'; ?> waiting to publish</strong>
                    <p style="margin:4px 0 0;color:#666;">These jobs were scraped but never made it live. Click below to publish them all at once.</p>
                </div>
                <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>" style="margin:0;">
                    <?php wp_nonce_field('tj360_publish_drafts', 'tj360_publish_nonce'); ?>
                    <input type="hidden" name="action" value="tj360_publish_drafts">
                    <button type="submit" class="button button-primary button-large"
                            onclick="return confirm('Publish all <?php echo intval($draft_count); ?> draft jobs now?');">
                        🚀 Publish All <?php echo intval($draft_count); ?> Drafts
                    </button>
                </form>
            </div>
            <?php endif; ?>

            <form method="post" action="options.php">
                <?php settings_fields('tj360_sources_group'); ?>
                <?php tj360_render_sources_section(); ?>
                <?php submit_button('Save Source Settings'); ?>
            </form>

        <?php elseif ($tab === 'channels'): ?>

            <p>Configure which messaging channels receive a notification when a new job is published.</p>
            <form method="post" action="options.php">
                <?php settings_fields('tj360_channel_poster_group'); ?>
                <?php tj360_render_telegram_section($opts); ?>
                <?php tj360_render_whatsapp_section($opts); ?>
                <?php tj360_render_slack_section($opts); ?>
                <?php tj360_render_discord_section($opts); ?>
                <?php submit_button('Save Channel Settings'); ?>
            </form>

            <hr>
            <h2>Test Notifications</h2>
            <p>Send a test message to all <em>enabled</em> channels using the most recently published job.</p>
            <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
                <?php wp_nonce_field('tj360_test_notification', 'tj360_test_nonce'); ?>
                <input type="hidden" name="action" value="tj360_test_notification">
                <?php submit_button('Send Test Notification', 'secondary'); ?>
            </form>

            <hr>
            <h2>Message Template Variables</h2>
            <table class="widefat" style="max-width:500px">
                <thead><tr><th>Variable</th><th>Replaced with</th></tr></thead>
                <tbody>
                    <tr><td><code>{title}</code></td><td>Job title</td></tr>
                    <tr><td><code>{company}</code></td><td>Company name</td></tr>
                    <tr><td><code>{location}</code></td><td>Job location</td></tr>
                    <tr><td><code>{url}</code></td><td>Job URL on your site</td></tr>
                    <tr><td><code>{description}</code></td><td>Truncated job description</td></tr>
                    <tr><td><code>{date}</code></td><td>Publication date</td></tr>
                </tbody>
            </table>

        <?php elseif ($tab === 'general'): ?>

            <form method="post" action="options.php">
                <?php settings_fields('tj360_channel_poster_group'); ?>
                <?php tj360_render_general_section($opts); ?>
                <?php submit_button('Save General Settings'); ?>
            </form>

        <?php endif; ?>
    </div>
    <?php
}

function tj360_render_sources_section() {
    $defs    = tj360_source_definitions();
    $current = tj360_get_source_settings();
    $key     = TJ360_SOURCES_KEY;

    $groups = [
        'premium' => '⭐ Premium Sources (API keys required)',
        'free'    => '🆓 Free Sources (no keys needed)',
        'india'   => '🇮🇳 India-Specific Sources',
        'scraper' => '⚠️ HTML Scrapers (fragile)',
    ];
    ?>
    <h2 style="background:#0073aa;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        Job Source Toggle Control
    </h2>
    <p>
        Turn individual job sources on or off. The scraper queries
        <code><?php echo esc_url(rest_url('tj360/v1/sources')); ?></code>
        before each run and respects these settings automatically.
    </p>

    <div class="tj360-source-grid">
        <?php foreach ($groups as $badge => $group_label): ?>
            <div class="tj360-source-group-title"><?php echo esc_html($group_label); ?></div>
            <?php foreach ($defs as $src_key => $def):
                if ($def['badge'] !== $badge) continue;
                $checked = !empty($current[$src_key]);
            ?>
            <div class="tj360-source-card">
                <div class="tj360-source-info">
                    <strong>
                        <?php echo esc_html($def['label']); ?>
                        <span class="tj360-badge badge-<?php echo esc_attr($def['badge']); ?>">
                            <?php echo esc_html($def['badge']); ?>
                        </span>
                    </strong>
                    <small><?php echo esc_html($def['desc']); ?></small>
                </div>
                <label class="tj360-toggle" title="Toggle <?php echo esc_attr($def['label']); ?>">
                    <input type="checkbox"
                           name="<?php echo esc_attr($key); ?>[<?php echo esc_attr($src_key); ?>]"
                           value="1"
                           <?php checked($checked); ?>>
                    <span class="tj360-slider"></span>
                </label>
            </div>
            <?php endforeach; ?>
        <?php endforeach; ?>
    </div>

    <p style="margin-top:16px;padding:10px 14px;background:#f0f7ff;border-left:4px solid #0073aa;border-radius:0 4px 4px 0">
        <strong>Scraper REST API:</strong>
        The Python scraper fetches enabled sources from
        <a href="<?php echo esc_url(rest_url('tj360/v1/sources')); ?>" target="_blank">
            <?php echo esc_url(rest_url('tj360/v1/sources')); ?>
        </a>
        before each run. No redeploy needed — changes take effect on the next scraper run.
    </p>
    <?php
}

function tj360_render_telegram_section(array $opts) {
    $key = TJ360_OPTIONS_KEY;
    ?>
    <h2 style="background:#0088cc;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        Telegram
    </h2>
    <table class="form-table" role="presentation">
        <tr>
            <th><label for="telegram_enabled">Enable Telegram</label></th>
            <td><input type="checkbox" id="telegram_enabled" name="<?php echo $key; ?>[telegram_enabled]" value="1"
                <?php checked($opts['telegram_enabled']); ?>>
                <p class="description">Post to a Telegram channel or group via Bot API.</p>
            </td>
        </tr>
        <tr>
            <th><label for="telegram_bot_token">Bot Token</label></th>
            <td>
                <input type="password" class="regular-text" id="telegram_bot_token"
                    name="<?php echo $key; ?>[telegram_bot_token]"
                    value="<?php echo esc_attr($opts['telegram_bot_token']); ?>" autocomplete="off">
                <p class="description">
                    Get a token from <a href="https://t.me/BotFather" target="_blank">@BotFather</a> on Telegram.
                    Format: <code>123456789:ABCdefGHI…</code>
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="telegram_channel_id">Channel / Chat ID</label></th>
            <td>
                <input type="text" class="regular-text" id="telegram_channel_id"
                    name="<?php echo $key; ?>[telegram_channel_id]"
                    value="<?php echo esc_attr($opts['telegram_channel_id']); ?>">
                <p class="description">
                    Use <code>@yourchannel</code> (public) or a numeric chat ID like <code>-1001234567890</code> (private/group).
                    The bot must be an <strong>admin</strong> of the channel.
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="telegram_message_tpl">Message Template</label></th>
            <td>
                <textarea class="large-text" rows="5" id="telegram_message_tpl"
                    name="<?php echo $key; ?>[telegram_message_tpl]"><?php echo esc_textarea($opts['telegram_message_tpl']); ?></textarea>
                <p class="description">Supports Markdown (bold <code>*text*</code>, italic <code>_text_</code>). Use template variables above.</p>
            </td>
        </tr>
    </table>
    <?php
}

function tj360_render_whatsapp_section(array $opts) {
    $key = TJ360_OPTIONS_KEY;
    ?>
    <h2 style="background:#25d366;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        WhatsApp (via Twilio)
    </h2>
    <table class="form-table" role="presentation">
        <tr>
            <th><label for="whatsapp_enabled">Enable WhatsApp</label></th>
            <td><input type="checkbox" id="whatsapp_enabled" name="<?php echo $key; ?>[whatsapp_enabled]" value="1"
                <?php checked($opts['whatsapp_enabled']); ?>>
                <p class="description">
                    Requires a <a href="https://www.twilio.com/whatsapp" target="_blank">Twilio WhatsApp</a> account.
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="whatsapp_account_sid">Twilio Account SID</label></th>
            <td>
                <input type="password" class="regular-text" id="whatsapp_account_sid"
                    name="<?php echo $key; ?>[whatsapp_account_sid]"
                    value="<?php echo esc_attr($opts['whatsapp_account_sid']); ?>" autocomplete="off">
            </td>
        </tr>
        <tr>
            <th><label for="whatsapp_auth_token">Twilio Auth Token</label></th>
            <td>
                <input type="password" class="regular-text" id="whatsapp_auth_token"
                    name="<?php echo $key; ?>[whatsapp_auth_token]"
                    value="<?php echo esc_attr($opts['whatsapp_auth_token']); ?>" autocomplete="off">
            </td>
        </tr>
        <tr>
            <th><label for="whatsapp_from">From Number</label></th>
            <td>
                <input type="text" class="regular-text" id="whatsapp_from"
                    name="<?php echo $key; ?>[whatsapp_from]"
                    value="<?php echo esc_attr($opts['whatsapp_from']); ?>">
                <p class="description">Your Twilio WhatsApp number, e.g. <code>whatsapp:+14155238886</code></p>
            </td>
        </tr>
        <tr>
            <th><label for="whatsapp_to">To Number / Group</label></th>
            <td>
                <input type="text" class="regular-text" id="whatsapp_to"
                    name="<?php echo $key; ?>[whatsapp_to]"
                    value="<?php echo esc_attr($opts['whatsapp_to']); ?>">
                <p class="description">
                    Recipient number(s), e.g. <code>whatsapp:+919876543210</code>.
                    For multiple recipients, separate with commas.
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="whatsapp_message_tpl">Message Template</label></th>
            <td>
                <textarea class="large-text" rows="5" id="whatsapp_message_tpl"
                    name="<?php echo $key; ?>[whatsapp_message_tpl]"><?php echo esc_textarea($opts['whatsapp_message_tpl']); ?></textarea>
            </td>
        </tr>
    </table>
    <?php
}

function tj360_render_slack_section(array $opts) {
    $key = TJ360_OPTIONS_KEY;
    ?>
    <h2 style="background:#4a154b;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        Slack
    </h2>
    <table class="form-table" role="presentation">
        <tr>
            <th><label for="slack_enabled">Enable Slack</label></th>
            <td><input type="checkbox" id="slack_enabled" name="<?php echo $key; ?>[slack_enabled]" value="1"
                <?php checked($opts['slack_enabled']); ?>>
                <p class="description">Post to a Slack channel via Incoming Webhook.</p>
            </td>
        </tr>
        <tr>
            <th><label for="slack_webhook_url">Webhook URL</label></th>
            <td>
                <input type="url" class="large-text" id="slack_webhook_url"
                    name="<?php echo $key; ?>[slack_webhook_url]"
                    value="<?php echo esc_url($opts['slack_webhook_url']); ?>">
                <p class="description">
                    Create one at <a href="https://api.slack.com/messaging/webhooks" target="_blank">api.slack.com/messaging/webhooks</a>.
                    Format: <code>https://hooks.slack.com/services/…</code>
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="slack_channel">Channel Override</label></th>
            <td>
                <input type="text" class="regular-text" id="slack_channel"
                    name="<?php echo $key; ?>[slack_channel]"
                    value="<?php echo esc_attr($opts['slack_channel']); ?>">
                <p class="description">Optional. Override the default webhook channel, e.g. <code>#jobs</code>.</p>
            </td>
        </tr>
        <tr>
            <th><label for="slack_username">Bot Username</label></th>
            <td>
                <input type="text" class="regular-text" id="slack_username"
                    name="<?php echo $key; ?>[slack_username]"
                    value="<?php echo esc_attr($opts['slack_username']); ?>">
            </td>
        </tr>
        <tr>
            <th><label for="slack_icon_emoji">Icon Emoji</label></th>
            <td>
                <input type="text" class="small-text" id="slack_icon_emoji"
                    name="<?php echo $key; ?>[slack_icon_emoji]"
                    value="<?php echo esc_attr($opts['slack_icon_emoji']); ?>">
                <p class="description">e.g. <code>:briefcase:</code></p>
            </td>
        </tr>
    </table>
    <?php
}

function tj360_render_discord_section(array $opts) {
    $key = TJ360_OPTIONS_KEY;
    ?>
    <h2 style="background:#5865f2;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        Discord
    </h2>
    <table class="form-table" role="presentation">
        <tr>
            <th><label for="discord_enabled">Enable Discord</label></th>
            <td><input type="checkbox" id="discord_enabled" name="<?php echo $key; ?>[discord_enabled]" value="1"
                <?php checked($opts['discord_enabled']); ?>>
                <p class="description">Post to a Discord channel via Webhook.</p>
            </td>
        </tr>
        <tr>
            <th><label for="discord_webhook_url">Webhook URL</label></th>
            <td>
                <input type="url" class="large-text" id="discord_webhook_url"
                    name="<?php echo $key; ?>[discord_webhook_url]"
                    value="<?php echo esc_url($opts['discord_webhook_url']); ?>">
                <p class="description">
                    Create one in Discord: Channel Settings → Integrations → Webhooks.
                    Format: <code>https://discord.com/api/webhooks/…</code>
                </p>
            </td>
        </tr>
        <tr>
            <th><label for="discord_username">Bot Username</label></th>
            <td>
                <input type="text" class="regular-text" id="discord_username"
                    name="<?php echo $key; ?>[discord_username]"
                    value="<?php echo esc_attr($opts['discord_username']); ?>">
            </td>
        </tr>
    </table>
    <?php
}

function tj360_render_general_section(array $opts) {
    $key = TJ360_OPTIONS_KEY;
    ?>
    <h2 style="background:#555;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px">
        General Settings
    </h2>
    <table class="form-table" role="presentation">
        <tr>
            <th><label for="max_message_length">Max Description Length</label></th>
            <td>
                <input type="number" class="small-text" id="max_message_length"
                    name="<?php echo $key; ?>[max_message_length]"
                    value="<?php echo intval($opts['max_message_length']); ?>" min="50" max="4096">
                <p class="description">Characters of job description included in the <code>{description}</code> variable.</p>
            </td>
        </tr>
        <tr>
            <th><label for="batch_delay_seconds">Delay Between Sends (seconds)</label></th>
            <td>
                <input type="number" class="small-text" id="batch_delay_seconds"
                    name="<?php echo $key; ?>[batch_delay_seconds]"
                    value="<?php echo intval($opts['batch_delay_seconds']); ?>" min="0" max="30">
                <p class="description">Pause between sending to each channel to avoid rate limits.</p>
            </td>
        </tr>
    </table>
    <?php
}

// ============================================================
// NOTIFICATION TRIGGER: fires when a job_listing is published
// ============================================================

add_action('publish_job_listing', 'tj360_on_job_published', 20, 2);
add_action('publish_post',        'tj360_on_post_published', 20, 2);

function tj360_on_job_published(int $post_id, WP_Post $post) {
    tj360_send_all_channel_notifications($post);
}

function tj360_on_post_published(int $post_id, WP_Post $post) {
    // Only for job_listing post type (guard against regular posts)
    if ($post->post_type !== 'job_listing') return;
    tj360_send_all_channel_notifications($post);
}

// ============================================================
// DISPATCHER: send to all enabled channels
// ============================================================

function tj360_send_all_channel_notifications(WP_Post $post) {
    $opts = tj360_get_settings();

    $vars = tj360_build_template_vars($post, $opts);

    if ($opts['telegram_enabled'] && $opts['telegram_bot_token'] && $opts['telegram_channel_id']) {
        tj360_send_telegram($opts, $vars);
        if ($opts['batch_delay_seconds'] > 0) sleep((int)$opts['batch_delay_seconds']);
    }

    if ($opts['whatsapp_enabled'] && $opts['whatsapp_account_sid'] && $opts['whatsapp_auth_token']
        && $opts['whatsapp_from'] && $opts['whatsapp_to']) {
        tj360_send_whatsapp($opts, $vars);
        if ($opts['batch_delay_seconds'] > 0) sleep((int)$opts['batch_delay_seconds']);
    }

    if ($opts['slack_enabled'] && $opts['slack_webhook_url']) {
        tj360_send_slack($opts, $vars);
        if ($opts['batch_delay_seconds'] > 0) sleep((int)$opts['batch_delay_seconds']);
    }

    if ($opts['discord_enabled'] && $opts['discord_webhook_url']) {
        tj360_send_discord($opts, $vars);
    }
}

// ============================================================
// TEMPLATE VARIABLES BUILDER
// ============================================================

function tj360_build_template_vars(WP_Post $post, array $opts): array {
    $title       = get_the_title($post);
    $company     = get_post_meta($post->ID, '_company_name', true) ?: '';
    $location    = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
    $apply_url   = get_post_meta($post->ID, '_application', true) ?: get_permalink($post);
    $url         = get_permalink($post);
    $description = wp_strip_all_tags(get_the_content(null, false, $post));

    $max_len = max(50, intval($opts['max_message_length'] ?? 200));
    if (mb_strlen($description) > $max_len) {
        $description = mb_substr($description, 0, $max_len - 3) . '...';
    }

    return [
        '{title}'       => $title,
        '{company}'     => $company,
        '{location}'    => $location,
        '{url}'         => $url,
        '{apply_url}'   => $apply_url,
        '{description}' => $description,
        '{date}'        => get_the_date('', $post),
    ];
}

function tj360_render_template(string $template, array $vars): string {
    return str_replace(array_keys($vars), array_values($vars), $template);
}

// ============================================================
// TELEGRAM
// ============================================================

function tj360_send_telegram(array $opts, array $vars) {
    $token   = $opts['telegram_bot_token'];
    $chat_id = $opts['telegram_channel_id'];
    $text    = tj360_render_template($opts['telegram_message_tpl'], $vars);

    $endpoint = "https://api.telegram.org/bot{$token}/sendMessage";

    $response = wp_remote_post($endpoint, [
        'timeout' => 15,
        'headers' => ['Content-Type' => 'application/json'],
        'body'    => wp_json_encode([
            'chat_id'                  => $chat_id,
            'text'                     => $text,
            'parse_mode'               => 'Markdown',
            'disable_web_page_preview' => false,
        ]),
    ]);

    if (is_wp_error($response)) {
        error_log('[TJ360 Channel Poster] Telegram error: ' . $response->get_error_message());
    } else {
        $code = wp_remote_retrieve_response_code($response);
        if ($code !== 200) {
            error_log('[TJ360 Channel Poster] Telegram HTTP ' . $code . ': ' . wp_remote_retrieve_body($response));
        }
    }
}

// ============================================================
// WHATSAPP (Twilio)
// ============================================================

function tj360_send_whatsapp(array $opts, array $vars) {
    $sid        = $opts['whatsapp_account_sid'];
    $auth_token = $opts['whatsapp_auth_token'];
    $from       = $opts['whatsapp_from'];
    $text       = tj360_render_template($opts['whatsapp_message_tpl'], $vars);

    $endpoint = "https://api.twilio.com/2010-04-01/Accounts/{$sid}/Messages.json";

    // Support comma-separated recipients
    $recipients = array_map('trim', explode(',', $opts['whatsapp_to']));

    foreach ($recipients as $to) {
        if (empty($to)) continue;

        $response = wp_remote_post($endpoint, [
            'timeout'  => 15,
            'headers'  => [
                'Authorization' => 'Basic ' . base64_encode("{$sid}:{$auth_token}"),
            ],
            'body' => [
                'From' => $from,
                'To'   => $to,
                'Body' => $text,
            ],
        ]);

        if (is_wp_error($response)) {
            error_log('[TJ360 Channel Poster] WhatsApp error to ' . $to . ': ' . $response->get_error_message());
        } else {
            $code = wp_remote_retrieve_response_code($response);
            if ($code < 200 || $code >= 300) {
                error_log('[TJ360 Channel Poster] WhatsApp HTTP ' . $code . ' to ' . $to . ': ' . wp_remote_retrieve_body($response));
            }
        }
    }
}

// ============================================================
// SLACK
// ============================================================

function tj360_send_slack(array $opts, array $vars) {
    $webhook = $opts['slack_webhook_url'];
    $title   = $vars['{title}'];
    $company = $vars['{company}'];
    $loc     = $vars['{location}'];
    $url     = $vars['{url}'];

    $payload = [
        'username'   => $opts['slack_username'] ?: 'TechJobs360',
        'icon_emoji' => $opts['slack_icon_emoji'] ?: ':briefcase:',
        'attachments' => [
            [
                'color'      => '#0073aa',
                'title'      => $title,
                'title_link' => $url,
                'fields'     => [
                    ['title' => 'Company',  'value' => $company, 'short' => true],
                    ['title' => 'Location', 'value' => $loc,     'short' => true],
                ],
                'footer'    => 'TechJobs360',
                'ts'        => time(),
            ],
        ],
    ];

    if (!empty($opts['slack_channel'])) {
        $payload['channel'] = $opts['slack_channel'];
    }

    $response = wp_remote_post($webhook, [
        'timeout' => 15,
        'headers' => ['Content-Type' => 'application/json'],
        'body'    => wp_json_encode($payload),
    ]);

    if (is_wp_error($response)) {
        error_log('[TJ360 Channel Poster] Slack error: ' . $response->get_error_message());
    } else {
        $code = wp_remote_retrieve_response_code($response);
        if ($code !== 200) {
            error_log('[TJ360 Channel Poster] Slack HTTP ' . $code . ': ' . wp_remote_retrieve_body($response));
        }
    }
}

// ============================================================
// DISCORD
// ============================================================

function tj360_send_discord(array $opts, array $vars) {
    $webhook = $opts['discord_webhook_url'];
    $title   = $vars['{title}'];
    $company = $vars['{company}'];
    $loc     = $vars['{location}'];
    $url     = $vars['{url}'];

    $payload = [
        'username' => $opts['discord_username'] ?: 'TechJobs360',
        'embeds'   => [
            [
                'title'       => $title,
                'url'         => $url,
                'color'       => 0x0073aa,
                'fields'      => [
                    ['name' => 'Company',  'value' => $company ?: '—', 'inline' => true],
                    ['name' => 'Location', 'value' => $loc,            'inline' => true],
                ],
                'footer'      => ['text' => 'TechJobs360 — New Job Alert'],
                'timestamp'   => date('c'),
            ],
        ],
    ];

    $response = wp_remote_post($webhook, [
        'timeout' => 15,
        'headers' => ['Content-Type' => 'application/json'],
        'body'    => wp_json_encode($payload),
    ]);

    if (is_wp_error($response)) {
        error_log('[TJ360 Channel Poster] Discord error: ' . $response->get_error_message());
    } else {
        $code = wp_remote_retrieve_response_code($response);
        // Discord returns 204 No Content on success
        if ($code !== 200 && $code !== 204) {
            error_log('[TJ360 Channel Poster] Discord HTTP ' . $code . ': ' . wp_remote_retrieve_body($response));
        }
    }
}

// ============================================================
// TEST NOTIFICATION (admin-post handler)
// ============================================================

// ============================================================
// BULK PUBLISH DRAFTS — one-click backlog clearer
// ============================================================

add_action('admin_post_tj360_publish_drafts', 'tj360_handle_publish_drafts');
function tj360_handle_publish_drafts() {
    if (!current_user_can('manage_options')) wp_die('Unauthorized');
    check_admin_referer('tj360_publish_drafts', 'tj360_publish_nonce');

    tj360_grant_job_listing_caps();

    global $wpdb;

    // 1. Find all draft job_listings (we need IDs for cache flush + content cleanup)
    $draft_ids = $wpdb->get_col(
        "SELECT ID FROM {$wpdb->posts}
         WHERE post_type = 'job_listing' AND post_status = 'draft'"
    );
    $total = count($draft_ids);

    if ($total === 0) {
        wp_safe_redirect(add_query_arg([
            'page' => 'tj360-channel-poster', 'tab' => 'sources',
            'settings-updated' => 'bulk_published', 'count' => 0, 'total' => 0,
        ], admin_url('options-general.php')));
        exit;
    }

    // 2. Strip leading [BLOCKED: ...] lines from each draft's content
    foreach ($draft_ids as $pid) {
        $content = $wpdb->get_var($wpdb->prepare(
            "SELECT post_content FROM {$wpdb->posts} WHERE ID = %d", $pid
        ));
        $clean = preg_replace('/^\s*\[BLOCKED:[^\]]*\]\s*\n?/m', '', (string) $content);
        $clean = ltrim($clean, "\n");
        if ($clean !== $content) {
            $wpdb->update($wpdb->posts, ['post_content' => $clean], ['ID' => $pid], ['%s'], ['%d']);
        }
    }

    // 3. Force-publish via direct SQL — bypasses save_post / transition_post_status hooks
    $published = $wpdb->query(
        "UPDATE {$wpdb->posts}
         SET post_status = 'publish',
             post_modified = NOW(),
             post_modified_gmt = UTC_TIMESTAMP()
         WHERE post_type = 'job_listing' AND post_status = 'draft'"
    );

    // 4. Clear cache so the published posts show up immediately
    foreach ($draft_ids as $pid) {
        clean_post_cache($pid);
    }
    wp_cache_flush();
    if (function_exists('flush_rewrite_rules')) {
        flush_rewrite_rules(false);
    }

    wp_safe_redirect(add_query_arg([
        'page'             => 'tj360-channel-poster',
        'tab'              => 'sources',
        'settings-updated' => 'bulk_published',
        'count'            => (int) $published,
        'total'            => $total,
    ], admin_url('options-general.php')));
    exit;
}

// ============================================================
// REST: force-publish all drafts via direct SQL (no hooks)
// POST /wp-json/tj360/v1/force-publish-drafts
// ============================================================
add_action('rest_api_init', function () {
    register_rest_route('tj360/v1', '/force-publish-drafts', [
        'methods'  => 'POST',
        'callback' => 'tj360_rest_force_publish_drafts',
        'permission_callback' => function () { return current_user_can('manage_options'); },
    ]);
});

function tj360_rest_force_publish_drafts(WP_REST_Request $req) {
    global $wpdb;
    tj360_grant_job_listing_caps();

    $draft_ids = $wpdb->get_col(
        "SELECT ID FROM {$wpdb->posts}
         WHERE post_type = 'job_listing' AND post_status = 'draft'"
    );
    $total = count($draft_ids);

    if ($total === 0) {
        return ['ok' => true, 'total' => 0, 'published' => 0, 'cleaned' => 0];
    }

    $cleaned = 0;
    foreach ($draft_ids as $pid) {
        $content = $wpdb->get_var($wpdb->prepare(
            "SELECT post_content FROM {$wpdb->posts} WHERE ID = %d", $pid
        ));
        $clean = preg_replace('/^\s*\[BLOCKED:[^\]]*\]\s*\n?/m', '', (string) $content);
        $clean = ltrim($clean, "\n");
        if ($clean !== $content) {
            $wpdb->update($wpdb->posts, ['post_content' => $clean], ['ID' => $pid], ['%s'], ['%d']);
            $cleaned++;
        }
    }

    $published = $wpdb->query(
        "UPDATE {$wpdb->posts}
         SET post_status = 'publish',
             post_modified = NOW(),
             post_modified_gmt = UTC_TIMESTAMP()
         WHERE post_type = 'job_listing' AND post_status = 'draft'"
    );

    foreach ($draft_ids as $pid) {
        clean_post_cache($pid);
    }
    wp_cache_flush();

    return [
        'ok'        => true,
        'total'     => $total,
        'published' => (int) $published,
        'cleaned'   => $cleaned,
    ];
}

add_action('admin_post_tj360_test_notification', 'tj360_handle_test_notification');
function tj360_handle_test_notification() {
    if (!current_user_can('manage_options')) {
        wp_die('Unauthorized');
    }
    check_admin_referer('tj360_test_notification', 'tj360_test_nonce');

    // Get the latest published job_listing
    $posts = get_posts([
        'post_type'      => 'job_listing',
        'post_status'    => 'publish',
        'posts_per_page' => 1,
        'orderby'        => 'date',
        'order'          => 'DESC',
    ]);

    if (empty($posts)) {
        // Fallback: use latest post of any type
        $posts = get_posts([
            'post_status'    => 'publish',
            'posts_per_page' => 1,
            'orderby'        => 'date',
            'order'          => 'DESC',
        ]);
    }

    if (!empty($posts)) {
        tj360_send_all_channel_notifications($posts[0]);
        $notice = 'test_sent';
    } else {
        $notice = 'no_posts';
    }

    wp_safe_redirect(add_query_arg([
        'page'             => 'tj360-channel-poster',
        'settings-updated' => $notice,
    ], admin_url('options-general.php')));
    exit;
}
