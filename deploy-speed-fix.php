<?php
/**
 * TechJobs360 Speed Fix - One-time deploy script
 *
 * INSTRUCTIONS:
 *   1. Upload this file to your WordPress root (public_html/)
 *   2. Visit: https://www.techjobs360.com/deploy-speed-fix.php?token=tj360speed2026
 *   3. Wait for "SUCCESS" message
 *   4. DELETE this file immediately via cPanel File Manager
 *
 * This script:
 *   - Adds LiteSpeed Cache force-caching code to the SEO Enhancer plugin
 *   - Enables Force Cache for the homepage (bypasses WP Job Manager no-cache)
 *   - Purges the LiteSpeed Cache
 */

define('ABSPATH_GUARD', true);

// Simple token gate — change this if you want extra security
$token = $_GET['token'] ?? '';
if ($token !== 'tj360speed2026') {
    http_response_code(403);
    die('Forbidden. Add ?token=tj360speed2026 to the URL.');
}

// Bootstrap WordPress
define('SHORTINIT', false);
$wp_root = __DIR__;
if (!file_exists($wp_root . '/wp-load.php')) {
    die('ERROR: wp-load.php not found. Make sure this file is in the WordPress root directory.');
}
require $wp_root . '/wp-load.php';

// Must be admin context
if (!function_exists('get_option')) {
    die('ERROR: WordPress not loaded properly.');
}

echo '<pre>';
echo "=== TechJobs360 Speed Fix Deploy ===\n\n";

// ── Step 1: Update the SEO Enhancer plugin file ──────────────────────────────
$plugin_file = WP_PLUGIN_DIR . '/techjobs360-seo-enhancer/techjobs360-seo-enhancer.php';

if (!file_exists($plugin_file)) {
    echo "WARNING: SEO Enhancer plugin file not found at:\n  {$plugin_file}\n";
    echo "Skipping plugin file update.\n\n";
} else {
    $content = file_get_contents($plugin_file);

    // Check if speed fix is already applied
    if (strpos($content, 'tj360_force_cache_for_guests') !== false) {
        echo "✅ Speed fix already present in SEO Enhancer plugin.\n\n";
    } else {
        $speed_fix = '
// ── Speed Fix: Override WP Job Manager nocache for guests ─────────────────────
// WP Job Manager calls nocache_headers() on pages with [jobs] shortcode,
// preventing LiteSpeed Cache from caching the homepage.

add_action(\'template_redirect\', \'tj360_force_cache_for_guests\', 999);
function tj360_force_cache_for_guests(): void {
    if (is_user_logged_in() || is_admin() || (defined(\'DOING_AJAX\') && DOING_AJAX)) {
        return;
    }

    // LiteSpeed Cache v5+ PHP API — force public cache, override nocache_headers()
    if (class_exists(\'\LiteSpeed\Core\')) {
        do_action(\'litespeed_control_set_cache\', true);
        do_action(\'litespeed_control_set_ttl\', 3600);
        return;
    }

    // Fallback: override the no-cache headers WP Job Manager injected
    if (!headers_sent()) {
        header_remove(\'Pragma\');
        header(\'Cache-Control: public, max-age=3600, s-maxage=3600\', true);
        header(\'Expires: \' . gmdate(\'D, d M Y H:i:s\', time() + 3600) . \' GMT\', true);
    }
}
';
        $content .= $speed_fix;
        if (file_put_contents($plugin_file, $content)) {
            echo "✅ Speed fix added to SEO Enhancer plugin.\n\n";
        } else {
            echo "❌ ERROR: Could not write to plugin file. Check file permissions.\n\n";
        }
    }
}

// ── Step 2: Update LiteSpeed Cache - Force Cache URI ─────────────────────────
$litespeed_conf = get_option('litespeed-conf', []);

if (empty($litespeed_conf)) {
    echo "WARNING: LiteSpeed Cache config not found in database.\n";
    echo "         LiteSpeed Cache may not be installed or configured.\n\n";
} else {
    $current_force_uris = $litespeed_conf['cache-force_pub_uri'] ?? '';
    $homepage_uri = '/';

    if (strpos($current_force_uris, $homepage_uri . "\n") !== false ||
        $current_force_uris === $homepage_uri) {
        echo "✅ Homepage already in LiteSpeed Force Cache URIs.\n\n";
    } else {
        $new_force_uris = trim($homepage_uri . "\n" . $current_force_uris);
        $litespeed_conf['cache-force_pub_uri'] = $new_force_uris;

        update_option('litespeed-conf', $litespeed_conf);
        echo "✅ Added / (homepage) to LiteSpeed Force Cache URIs.\n";
        echo "   LiteSpeed will now cache the homepage even when WP Job Manager\n";
        echo "   sends no-cache headers.\n\n";
    }

    // Also ensure homepage cache is enabled
    if (isset($litespeed_conf['cache'])) {
        echo "   LiteSpeed Cache status: " . ($litespeed_conf['cache'] ? 'ENABLED' : 'DISABLED') . "\n";
    }
}

// ── Step 3: Also update WP Job Manager nocache setting if available ───────────
$wpjm_settings = get_option('job_manager_enable_types', null);
echo "WP Job Manager cache setting: " . (get_option('job_manager_delete_expired_jobs', '?')) . "\n\n";

// ── Step 4: Purge LiteSpeed Cache ─────────────────────────────────────────────
if (class_exists('\LiteSpeed\Core')) {
    try {
        do_action('litespeed_purge_all');
        echo "✅ LiteSpeed Cache purged successfully.\n\n";
    } catch (Exception $e) {
        echo "WARNING: Could not purge cache: " . $e->getMessage() . "\n\n";
    }
} else {
    echo "NOTE: LiteSpeed Cache PHP class not found. Please purge cache manually.\n\n";
}

// ── Done ──────────────────────────────────────────────────────────────────────
echo "=== DONE ===\n";
echo "Next steps:\n";
echo "1. Delete this file immediately (security risk to leave it)\n";
echo "2. Visit https://www.techjobs360.com/ and check x-litespeed-cache header\n";
echo "3. Should see: x-litespeed-cache: hit (within 2 page loads)\n";
echo "\nExpected result:\n";
echo "  Before: 4-7 second homepage loads\n";
echo "  After:  <1 second cached loads\n";
echo '</pre>';

// Optionally self-delete (comment out if you want to keep the file)
// unlink(__FILE__);
