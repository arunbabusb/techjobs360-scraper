<?php
/**
 * Plugin Name: TJ360 Job Intelligence Pro
 * Plugin URI:  https://techjobs360.com
 * Description: Rules-based engine that automatically categorizes, standardizes and enriches every incoming job listing (GitHub scraper, Apify/Make.com webhooks, WP All Import, manual posting) so no job is ever left uncategorized and every smart filter stays populated.
 * Version:     2.0.1
 * Author:      TJ360
 * Text Domain: tj360-jip
 * Requires PHP: 7.4
 */

if (!defined('ABSPATH')) exit;

define('TJ360_JIP_VERSION', '2.0.1');

// Bump this when classification rules change: jobs stamped with an older
// engine version are picked up again by the background sweep and re-enriched.
define('TJ360_JIP_ENGINE_VERSION', '2.0.0');

define('TJ360_JIP_PATH', plugin_dir_path(__FILE__));
define('TJ360_JIP_URL', plugin_dir_url(__FILE__));

require_once TJ360_JIP_PATH . 'includes/class-tj360-taxonomy-manager.php';
require_once TJ360_JIP_PATH . 'includes/class-tj360-intelligence.php';

function tj360_jip_init() {
    TJ360_Taxonomy_Manager::instance()->init();
    TJ360_Intelligence::instance()->init();
}
add_action('plugins_loaded', 'tj360_jip_init');

register_activation_hook(__FILE__, function() {
    TJ360_Taxonomy_Manager::instance()->activate();
    TJ360_Intelligence::schedule_sweep();
    flush_rewrite_rules();
});

register_deactivation_hook(__FILE__, function() {
    TJ360_Intelligence::unschedule_sweep();
});

if (is_admin()) {
    require_once TJ360_JIP_PATH . 'admin/class-tj360-admin.php';
    TJ360_Admin::instance()->init();
}
