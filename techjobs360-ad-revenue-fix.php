<?php
/**
 * Plugin Name: TechJobs360 Ad Revenue Fix
 * Description: Restores AdSense earnings. 1) Excludes AdSense + Google Analytics scripts from Perfmatters "Delay JavaScript" so ads load for every visitor, not only after interaction. 2) Overrides legacy CSS that clipped mobile ads to 100px and hid in-feed ads. 3) Adds dark-mode color overrides so scraped job posts stay readable under the site's [data-theme="dark"] toggle.
 * Version: 1.1.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ============================================================
// 1. PERFMATTERS: never delay/defer ad + analytics scripts.
// Delayed adsbygoogle.js means visitors who don't scroll/tap
// (most search bounces) generate ZERO ad requests. Delayed gtag
// also undercounts traffic in GA4.
// ============================================================

const TJ360_SCRIPT_EXCLUSIONS = [
    'adsbygoogle',
    'googlesyndication.com',
    'googletagservices.com',
    'google_ad',
    'gtag',
    'googletagmanager.com',
];

add_filter('perfmatters_delay_js_exclusions', 'tj360_ad_exclusions');
add_filter('perfmatters_defer_js_exclusions', 'tj360_ad_exclusions');
function tj360_ad_exclusions($exclusions) {
    if (!is_array($exclusions)) $exclusions = [];
    foreach (TJ360_SCRIPT_EXCLUSIONS as $x) {
        if (!in_array($x, $exclusions, true)) $exclusions[] = $x;
    }
    return $exclusions;
}

// Same protection for LiteSpeed Cache / QUIC.cloud if active
add_filter('litespeed_optm_js_defer_exc', 'tj360_ad_exclusions');
add_filter('litespeed_optimize_js_excludes', 'tj360_ad_exclusions');

// ============================================================
// 2. CSS: undo ad-killing rules from the legacy "tj360-ad-control"
// snippet. Printed at wp_head priority 9999 so it wins the cascade
// over the inline blocks printed earlier in <head>.
//
// What it fixes:
//   - mobile ads were clipped to max-height:100px (a 250-300px ad
//     rendered ~35% visible → AdSense slashes bids for the whole site)
//   - in-feed ads after the first were display:none (requested but
//     never viewable → dead impressions, worse CPMs)
// ============================================================

add_action('wp_head', 'tj360_ad_recovery_css', 9999);
function tj360_ad_recovery_css(): void {
    ?>
    <style id="tj360-ad-recovery">
    @media (max-width: 768px) {
        .adsbygoogle,
        ins.adsbygoogle,
        .ad-container,
        [id*="ad-"] {
            max-height: none !important;
            overflow: visible !important;
        }
    }
    .tj-jobs-list .adsbygoogle:nth-child(n+2) {
        display: block !important;
    }
    ins.adsbygoogle {
        overflow: visible !important;
    }
    /* Reserve space for filled ads to avoid layout shift (CLS) */
    ins.adsbygoogle[data-ad-status="filled"] {
        min-height: 100px;
    }
    /* Truly unfilled ads may collapse — that's fine and policy-safe */
    ins.adsbygoogle[data-ad-status="unfilled"] {
        display: none !important;
    }

    /* ========================================================
       DARK-MODE FIX for scraped job posts.
       Job posts carry hardcoded LIGHT colors inline (.tjobs-* /
       .tj360-*). Under the site's [data-theme="dark"] toggle the
       page goes dark (#0f172a) but that inline text stayed dark
       grey — unreadable. These global overrides recolor every
       existing AND future job post for dark mode. Light mode is
       untouched. */
    [data-theme="dark"] .tjobs-header-card,
    [data-theme="dark"] .tj360-quick-facts {
        background: #1e293b !important;
        border-left-color: #3b82f6 !important;
    }
    [data-theme="dark"] .tjobs-company-name,
    [data-theme="dark"] .tjobs-description h2,
    [data-theme="dark"] .tjobs-description h3,
    [data-theme="dark"] .tjobs-section-h {
        color: #f1f5f9 !important;
        border-bottom-color: #334155 !important;
    }
    [data-theme="dark"] .tjobs-description,
    [data-theme="dark"] .tjobs-description p,
    [data-theme="dark"] .tjobs-description li,
    [data-theme="dark"] .tj360-description,
    [data-theme="dark"] .tj360-description p,
    [data-theme="dark"] .tj360-description li {
        color: #cbd5e1 !important;
    }
    [data-theme="dark"] .tjobs-apply-cta,
    [data-theme="dark"] .tj360-apply-box {
        background: #1e293b !important;
        border-color: #334155 !important;
    }
    [data-theme="dark"] .tjobs-apply-msg {
        color: #cbd5e1 !important;
    }
    /* Pastel badges/skills: deepen so light pills don't glare on dark */
    [data-theme="dark"] .tjobs-loc { background: #334155 !important; color: #e2e8f0 !important; }
    [data-theme="dark"] .tjobs-region { background: #1e3a5f !important; color: #bfdbfe !important; }
    [data-theme="dark"] .tjobs-skill { background: #064e3b !important; color: #a7f3d0 !important; }
    /* Apply button keeps its blue — just lift contrast on hover */
    [data-theme="dark"] .tjobs-apply-btn,
    [data-theme="dark"] .tj360-apply-btn { box-shadow: 0 2px 10px rgba(0,0,0,.5) !important; }
    </style>
    <?php
}

// ============================================================
// 3. Admin notice: remind to purge page cache once after activation
// (cached pages still contain the old delayed script markup).
// ============================================================

register_activation_hook(__FILE__, function () {
    update_option('tj360_adfix_needs_purge', 1);
});

add_action('admin_notices', function () {
    if (!current_user_can('manage_options')) return;
    if (!get_option('tj360_adfix_needs_purge')) return;
    echo '<div class="notice notice-warning is-dismissible"><p>'
        . '<strong>TechJobs360 Ad Revenue Fix:</strong> purge your page cache now '
        . '(LiteSpeed/QUIC.cloud → Purge All, and Perfmatters → Clear Used CSS) so the '
        . 'un-delayed AdSense script reaches visitors. '
        . '<a href="' . esc_url(add_query_arg('tj360_adfix_purged', '1')) . '">Done — dismiss</a>'
        . '</p></div>';
});

add_action('admin_init', function () {
    if (isset($_GET['tj360_adfix_purged']) && current_user_can('manage_options')) {
        delete_option('tj360_adfix_needs_purge');
    }
});
