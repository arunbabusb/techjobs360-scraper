<?php
/**
 * Plugin Name: FSPoster – WP Job Manager Bridge
 * Description: Exposes hidden WP Job Manager meta fields as public aliases so FSPoster can read them via {custom_field_*} template tags. Also documents the correct LinkedIn and Telegram templates.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// FIELD MAP
// WP Job Manager stores these with a leading underscore, which
// makes them "hidden" and invisible to FSPoster's custom_field
// template tag. We copy them to plain-name aliases on every save.
// Fallbacks ensure the template never shows an empty placeholder.
// ============================================================
define('FSWJM_FIELD_MAP', [
    // alias          => [ meta key,          fallback if empty          ]
    'fsp_employer'    => [ '_company_name',   'A Leading Tech Company'   ],
    'fsp_location'    => [ '_job_location',   'Remote'                   ],
    'fsp_apply_url'   => [ '_application',    ''                         ],
    'fsp_deadline'    => [ '_job_expires',    ''                         ],
]);

// ============================================================
// SYNC: copy hidden fields → public aliases on every job save
// ============================================================

add_action('save_post_job_listing', 'fswjm_sync_fields', 20, 1);

function fswjm_sync_fields(int $post_id): void {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) {
        return;
    }

    foreach (FSWJM_FIELD_MAP as $alias => $cfg) {
        [$source, $fallback] = $cfg;
        $value = get_post_meta($post_id, $source, true) ?: $fallback;
        update_post_meta($post_id, $alias, $value);
    }
}

// Also fire when the scraper publishes via REST API (transition_post_status)
add_action('transition_post_status', 'fswjm_on_status_transition', 20, 3);

function fswjm_on_status_transition(string $new, string $old, WP_Post $post): void {
    if ($post->post_type !== 'job_listing') return;
    if ($new !== 'publish') return;
    fswjm_sync_fields($post->ID);
}

// ============================================================
// ADMIN PAGE – bulk-sync existing jobs + template reference
// ============================================================

add_action('admin_menu', 'fswjm_add_admin_page');

function fswjm_add_admin_page(): void {
    add_options_page(
        'FSPoster–WJM Bridge',
        'FSPoster WJM Bridge',
        'manage_options',
        'fswjm-bridge',
        'fswjm_render_admin_page'
    );
}

function fswjm_render_admin_page(): void {
    if (!current_user_can('manage_options')) {
        wp_die('Unauthorized');
    }

    $notice = '';

    // Handle bulk-sync action
    if (isset($_POST['fswjm_bulk_sync']) && check_admin_referer('fswjm_bulk_sync_action')) {
        $jobs = get_posts([
            'post_type'      => 'job_listing',
            'post_status'    => 'any',
            'posts_per_page' => -1,
            'fields'         => 'ids',
        ]);
        foreach ($jobs as $id) {
            fswjm_sync_fields($id);
        }
        $count  = count($jobs);
        $notice = "<div class='notice notice-success is-dismissible'><p>Synced <strong>{$count}</strong> job(s) successfully.</p></div>";
    }

    echo $notice;
    ?>
    <div class="wrap">
        <h1>FSPoster – WP Job Manager Bridge</h1>
        <p>
            WP Job Manager stores its meta fields with a leading underscore (e.g. <code>_company_name</code>),
            which marks them as "hidden" in WordPress and prevents FSPoster from reading them via
            <code>{custom_field_*}</code> tags. This plugin automatically copies those values to
            plain-name public aliases every time a job is saved or published.
        </p>

        <h2>Field Aliases Created</h2>
        <table class="widefat" style="max-width:520px">
            <thead>
                <tr>
                    <th>FSPoster tag to use</th>
                    <th>Reads from (WP Job Manager)</th>
                </tr>
            </thead>
            <tbody>
                <tr><td><code>{custom_field_fsp_employer}</code></td><td><code>_company_name</code></td></tr>
                <tr><td><code>{custom_field_fsp_location}</code></td><td><code>_job_location</code></td></tr>
                <tr><td><code>{custom_field_fsp_apply_url}</code></td><td><code>_application</code></td></tr>
                <tr><td><code>{custom_field_fsp_deadline}</code></td><td><code>_job_expires</code></td></tr>
            </tbody>
        </table>

        <h2 style="margin-top:28px">Bulk-Sync Existing Jobs</h2>
        <p>Run this once after installing the plugin to populate aliases for all previously published jobs.</p>
        <form method="post">
            <?php wp_nonce_field('fswjm_bulk_sync_action'); ?>
            <?php submit_button('Sync All Jobs Now', 'primary', 'fswjm_bulk_sync', false); ?>
        </form>

        <hr style="margin-top:32px">

        <h2>Recommended FSPoster Templates</h2>
        <p>Copy these into <strong>FSPoster → Accounts → LinkedIn (or Telegram) → Post Template</strong>.</p>

        <?php fswjm_render_linkedin_template_box(); ?>
        <?php fswjm_render_telegram_template_box(); ?>
    </div>
    <?php
}

function fswjm_render_linkedin_template_box(): void {
    $tpl = fswjm_linkedin_template();
    ?>
    <h3 style="background:#0a66c2;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px;display:inline-block">
        LinkedIn Template
    </h3>
    <p>Clean, professional layout. Uses only fields that always have a value — no stray placeholders.</p>
    <textarea class="large-text" rows="16" readonly
        onclick="this.select()"
        style="font-family:monospace;font-size:13px;background:#f9f9f9;border:1px solid #ccd0d4;padding:12px"
    ><?php echo esc_textarea($tpl); ?></textarea>
    <p class="description">Click the box to select all, then copy.</p>
    <?php
}

function fswjm_render_telegram_template_box(): void {
    $tpl = fswjm_telegram_template();
    ?>
    <h3 style="background:#0088cc;color:#fff;padding:8px 14px;border-radius:4px;margin-top:24px;display:inline-block">
        Telegram Template
    </h3>
    <p>Markdown-friendly. Bold title, clean structure, direct apply link.</p>
    <textarea class="large-text" rows="13" readonly
        onclick="this.select()"
        style="font-family:monospace;font-size:13px;background:#f9f9f9;border:1px solid #ccd0d4;padding:12px"
    ><?php echo esc_textarea($tpl); ?></textarea>
    <p class="description">Enable <strong>Markdown</strong> parse mode in FSPoster's Telegram account settings.</p>
    <?php
}

// ============================================================
// TEMPLATE DEFINITIONS
// ============================================================

function fswjm_linkedin_template(): string {
    return <<<'TPL'
🚀 We're hiring: {title}

{custom_field_fsp_employer} is looking for a talented {title} to join their team in {custom_field_fsp_location}.

📋 About the role:
{excerpt}

✅ Apply here → {short_link}

#TechJobs #Hiring #RemoteWork #CareerOpportunities
TPL;
}

function fswjm_telegram_template(): string {
    return <<<'TPL'
🚀 *{title}*

🏢 *Company:* {custom_field_fsp_employer}
📍 *Location:* {custom_field_fsp_location}

{excerpt}

🔗 [Apply now]({short_link})

#TechJobs #Hiring
TPL;
}
