<?php
/**
 * TJ360 Job Intelligence Pro — Admin Dashboard
 *
 * Reprocessing never loops posts in-request (that times out at a few hundred
 * jobs): "Reprocess all" clears the processed stamps in ONE SQL statement and
 * kicks the background sweep, which drains the backlog in mutex-locked,
 * 25-job batches (deliberately paced to avoid overloading the database).
 */

if (!defined('ABSPATH')) exit;

class TJ360_Admin {
    private static $instance = null;

    public static function instance() {
        if (self::$instance === null) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    public function init() {
        add_action('admin_menu', array($this, 'add_menu_pages'));
        add_action('add_meta_boxes', array($this, 'add_intelligence_meta_box'));
        add_action('admin_post_tj360_reprocess_all', array($this, 'handle_reprocess_all'));
        add_action('admin_post_tj360_run_sweep', array($this, 'handle_run_sweep'));
    }

    public function add_menu_pages() {
        add_menu_page(
            'TJ360 Intelligence', 'Intelligence', 'manage_options',
            'tj360-intelligence', array($this, 'render_dashboard_page'),
            'dashicons-superhero', 30
        );
    }

    public function render_dashboard_page() {
        require_once TJ360_JIP_PATH . 'admin/class-tj360-admin-stats.php';
        $stats = new TJ360_Admin_Stats();

        $total        = $stats->get_total_jobs();
        $processed    = $stats->get_total_processed();
        $pending      = $stats->get_pending_count();
        $uncategorized= $stats->get_uncategorized_count();
        $avg_conf     = $stats->get_avg_confidence();
        $low_conf     = $stats->get_low_confidence_count();
        $duplicates   = $stats->get_duplicates_count();
        $recent_jobs  = $stats->get_recent_processed(12);
        $next_sweep   = wp_next_scheduled(TJ360_Intelligence::CRON_HOOK);
        ?>
        <div class="wrap tj360-admin-wrap">
            <h1>TJ360 Job Intelligence Pro</h1>
            <?php if (isset($_GET['tj360_msg'])): ?>
                <div class="notice notice-success is-dismissible"><p><?php echo esc_html(sanitize_text_field(wp_unslash($_GET['tj360_msg']))); ?></p></div>
            <?php endif; ?>

            <div class="tj360-stats-grid">
                <div class="tj360-stat-card"><h3>Jobs (live + pending)</h3><div class="stat-value"><?php echo esc_html(number_format_i18n($total)); ?></div></div>
                <div class="tj360-stat-card"><h3>Processed (engine v<?php echo esc_html(TJ360_JIP_ENGINE_VERSION); ?>)</h3><div class="stat-value good"><?php echo esc_html(number_format_i18n($processed)); ?></div></div>
                <div class="tj360-stat-card"><h3>Awaiting processing</h3><div class="stat-value <?php echo $pending > 0 ? 'warning' : 'good'; ?>"><?php echo esc_html(number_format_i18n($pending)); ?></div></div>
                <div class="tj360-stat-card"><h3>Uncategorized (live)</h3><div class="stat-value <?php echo $uncategorized > 0 ? 'bad' : 'good'; ?>"><?php echo esc_html(number_format_i18n($uncategorized)); ?></div></div>
                <div class="tj360-stat-card"><h3>Avg. confidence</h3><div class="stat-value <?php echo $avg_conf > 70 ? 'good' : 'warning'; ?>"><?php echo esc_html($avg_conf); ?>%</div></div>
                <div class="tj360-stat-card"><h3>Low confidence (&lt;40%)</h3><div class="stat-value"><?php echo esc_html(number_format_i18n($low_conf)); ?></div></div>
                <div class="tj360-stat-card"><h3>Duplicates caught</h3><div class="stat-value"><?php echo esc_html(number_format_i18n($duplicates)); ?></div></div>
                <div class="tj360-stat-card"><h3>Next background sweep</h3><div class="stat-value" style="font-size:16px;">
                    <?php echo $next_sweep ? esc_html(human_time_diff(time(), $next_sweep) . ' from now') : 'not scheduled'; ?>
                </div></div>
            </div>

            <div class="tj360-actions">
                <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>" style="display:inline-block;margin-right:10px;">
                    <?php wp_nonce_field('tj360_actions'); ?>
                    <input type="hidden" name="action" value="tj360_run_sweep">
                    <button type="submit" class="button button-primary">Process awaiting jobs now</button>
                </form>
                <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>" style="display:inline-block;">
                    <?php wp_nonce_field('tj360_actions'); ?>
                    <input type="hidden" name="action" value="tj360_reprocess_all">
                    <button type="submit" class="button" onclick="return confirm('Re-run the intelligence engine on ALL jobs? They will be drained in background batches over the next minutes/hours — the site stays up throughout.');">
                        Reprocess all jobs (background)
                    </button>
                </form>
            </div>

            <h2>Recently processed</h2>
            <table class="wp-list-table widefat fixed striped">
                <thead><tr>
                    <th>Job</th><th>Categories</th><th>Region</th><th>Mode / Level</th><th>Confidence</th><th>Status</th>
                </tr></thead>
                <tbody>
                <?php if (empty($recent_jobs)): ?>
                    <tr><td colspan="6">No jobs processed yet. New jobs are processed as they arrive; the background sweep picks up the backlog within 15 minutes.</td></tr>
                <?php else: foreach ($recent_jobs as $job):
                    $confidence = get_post_meta($job->ID, '_tj360_confidence', true);
                    $country    = get_post_meta($job->ID, '_tj360_country', true);
                    $city       = get_post_meta($job->ID, '_tj360_city', true);
                    $mode       = get_post_meta($job->ID, '_tj_work_mode', true);
                    $level      = get_post_meta($job->ID, '_tj_seniority', true);
                    $terms      = wp_get_post_terms($job->ID, 'job_listing_category', array('fields' => 'names'));
                    $cats       = (!is_wp_error($terms) && !empty($terms)) ? implode(', ', $terms) : '—';
                ?>
                    <tr>
                        <td><strong><a href="<?php echo esc_url(get_edit_post_link($job->ID)); ?>"><?php echo esc_html($job->post_title); ?></a></strong></td>
                        <td><?php echo esc_html($cats); ?></td>
                        <td><?php echo esc_html(trim($city . ($city && $country ? ', ' : '') . $country) ?: '—'); ?></td>
                        <td><?php echo esc_html(trim($mode . ($mode && $level ? ' / ' : '') . $level) ?: '—'); ?></td>
                        <td>
                            <?php if ($confidence !== ''): ?>
                                <div class="confidence-bar">
                                    <div class="confidence-fill" style="width:<?php echo esc_attr(min(100, (int) $confidence)); ?>%;background:<?php echo (int) $confidence > 70 ? '#46b450' : ((int) $confidence > 40 ? '#ffb900' : '#dc3232'); ?>"></div>
                                    <span><?php echo esc_html($confidence); ?>%</span>
                                </div>
                            <?php else: ?>—<?php endif; ?>
                        </td>
                        <td><?php echo esc_html($job->post_status); ?></td>
                    </tr>
                <?php endforeach; endif; ?>
                </tbody>
            </table>

            <p style="margin-top:16px;color:#666;">
                Classification dictionaries live in <code>data/</code>
                (<code>category-rules.php</code>, <code>skills.php</code>, <code>cities.php</code>,
                <code>regions.php</code>, <code>salary-patterns.php</code>). After editing rules, bump
                <code>TJ360_JIP_ENGINE_VERSION</code> — the sweep re-enriches every job automatically.
            </p>
        </div>

        <style>
            .tj360-stats-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:16px; margin:20px 0; }
            .tj360-stat-card { background:#fff; padding:16px 20px; border:1px solid #ccd0d4; border-radius:4px; box-shadow:0 1px 1px rgba(0,0,0,.04); }
            .tj360-stat-card h3 { margin:0 0 8px; color:#1d2327; font-size:13px; }
            .stat-value { font-size:30px; font-weight:600; color:#2271b1; }
            .stat-value.good { color:#46b450; }
            .stat-value.warning { color:#dba617; }
            .stat-value.bad { color:#dc3232; }
            .tj360-actions { margin:8px 0 24px; }
            .confidence-bar { background:#f0f0f1; border-radius:3px; height:20px; position:relative; width:100px; overflow:hidden; }
            .confidence-fill { height:100%; position:absolute; left:0; top:0; }
            .confidence-bar span { position:absolute; width:100%; text-align:center; font-size:11px; line-height:20px; color:#000; z-index:2; }
        </style>
        <?php
    }

    public function handle_run_sweep() {
        if (!current_user_can('manage_options')) wp_die('Unauthorized');
        check_admin_referer('tj360_actions');

        TJ360_Intelligence::instance()->run_sweep();
        $remaining = count(TJ360_Intelligence::get_pending_ids(1));
        $msg = $remaining
            ? 'Processed a batch; the background sweep continues draining the rest.'
            : 'All jobs are processed.';
        wp_safe_redirect(admin_url('admin.php?page=tj360-intelligence&tj360_msg=' . rawurlencode($msg)));
        exit;
    }

    public function handle_reprocess_all() {
        if (!current_user_can('manage_options')) wp_die('Unauthorized');
        check_admin_referer('tj360_actions');

        global $wpdb;
        // One statement instead of N wp_update_post() calls: clear the stamps,
        // then let the (immediately kicked) sweep drain the backlog in batches.
        $cleared = $wpdb->query(
            "DELETE m FROM {$wpdb->postmeta} m
             INNER JOIN {$wpdb->posts} p ON p.ID = m.post_id
             WHERE m.meta_key = '_tj360_processed' AND p.post_type = 'job_listing'"
        );
        wp_schedule_single_event(time() + 5, TJ360_Intelligence::CRON_HOOK);

        $msg = sprintf('%d jobs queued for reprocessing; the background sweep will drain them in batches.', (int) $cleared);
        wp_safe_redirect(admin_url('admin.php?page=tj360-intelligence&tj360_msg=' . rawurlencode($msg)));
        exit;
    }

    public function add_intelligence_meta_box() {
        add_meta_box(
            'tj360_intelligence_meta', 'TJ360 Intelligence',
            array($this, 'render_intelligence_meta_box'),
            'job_listing', 'side', 'high'
        );
    }

    public function render_intelligence_meta_box($post) {
        $processed = get_post_meta($post->ID, '_tj360_processed', true);

        if (!$processed) {
            echo '<p><em>Not processed yet — it will be enriched on save or by the next background sweep.</em></p>';
            return;
        }

        $rows = array(
            'Confidence'  => get_post_meta($post->ID, '_tj360_confidence', true) . '%',
            'Location'    => trim(get_post_meta($post->ID, '_tj360_city', true) . ', ' . get_post_meta($post->ID, '_tj360_country', true), ', '),
            'Work mode'   => get_post_meta($post->ID, '_tj_work_mode', true),
            'Seniority'   => get_post_meta($post->ID, '_tj_seniority', true),
            'Salary band' => get_post_meta($post->ID, '_tj360_salary_band', true),
        );
        echo '<ul style="margin:0 0 8px;">';
        foreach ($rows as $label => $value) {
            echo '<li><strong>' . esc_html($label) . ':</strong> ' . esc_html($value !== '' ? $value : '—') . '</li>';
        }
        echo '</ul>';

        $skills_json = get_post_meta($post->ID, '_tj360_skills', true);
        $skills = $skills_json ? json_decode($skills_json, true) : array();
        if (!empty($skills)) {
            echo '<div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:8px;">';
            foreach ($skills as $skill) {
                echo '<span style="background:#e0e0e0;padding:2px 6px;border-radius:3px;font-size:11px;">' . esc_html($skill) . '</span>';
            }
            echo '</div>';
        }

        echo '<hr><label><input type="checkbox" name="tj360_force_reprocess" value="1"> Force re-process on save</label>';
    }
}
