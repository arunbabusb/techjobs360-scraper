<?php
/**
 * TechJobs360 Speed Optimizer — one-time installer (cPanel-friendly)
 *
 * WHAT IT DOES
 *   Installs techjobs360-speed-optimizer.php into wp-content/mu-plugins/ (auto-loads,
 *   can't be accidentally deactivated) and purges the LiteSpeed cache so optimized
 *   pages go live immediately.
 *
 * HOW TO USE (cPanel → File Manager)
 *   1. Upload BOTH of these files to your WordPress root (the folder with wp-load.php):
 *        - deploy-speed-optimize.php        (this file)
 *        - techjobs360-speed-optimizer.php  (the plugin)
 *   2. Visit: https://www.techjobs360.com/deploy-speed-optimize.php?token=tj360speed2026
 *   3. Read the SUCCESS output, then DELETE BOTH files from the web root (security).
 *      (The plugin keeps running from mu-plugins — you're only deleting the web-root copies.)
 *
 * No database settings are changed and no theme files are touched. To undo later,
 * just delete wp-content/mu-plugins/techjobs360-speed-optimizer.php.
 */

// ── Token gate ───────────────────────────────────────────────────────────────
$token = $_GET['token'] ?? '';
if (!hash_equals('tj360speed2026', (string) $token)) {
    http_response_code(403);
    die('Forbidden. Add ?token=tj360speed2026 to the URL.');
}

// ── Bootstrap WordPress ──────────────────────────────────────────────────────
$wp_root = __DIR__;
if (!file_exists($wp_root . '/wp-load.php')) {
    die('ERROR: wp-load.php not found. Upload this file to your WordPress root (the folder containing wp-load.php).');
}
require $wp_root . '/wp-load.php';

if (!function_exists('get_option')) {
    die('ERROR: WordPress did not load properly.');
}

header('Content-Type: text/plain; charset=utf-8');
echo "=== TechJobs360 Speed Optimizer — Installer ===\n\n";

// ── Locate the plugin source (next to this file, or already in the web root) ──
$candidates = [
    $wp_root . '/techjobs360-speed-optimizer.php',
    __DIR__   . '/techjobs360-speed-optimizer.php',
];
$source = '';
foreach ($candidates as $c) {
    if (file_exists($c)) { $source = $c; break; }
}
if ($source === '') {
    die("ERROR: techjobs360-speed-optimizer.php was not found next to this installer.\n"
      . "Upload it to the same folder and reload this page.\n");
}

// Sanity-check it's really our plugin before copying it anywhere.
$plugin_code = file_get_contents($source);
if (strpos($plugin_code, 'Plugin Name: TechJobs360 Speed Optimizer') === false) {
    die("ERROR: techjobs360-speed-optimizer.php doesn't look like the expected plugin file.\n");
}

// ── Ensure the mu-plugins directory exists ───────────────────────────────────
$mu_dir = defined('WPMU_PLUGIN_DIR') ? WPMU_PLUGIN_DIR : WP_CONTENT_DIR . '/mu-plugins';
if (!is_dir($mu_dir)) {
    if (!wp_mkdir_p($mu_dir)) {
        die("ERROR: could not create {$mu_dir}. Create it manually in File Manager, then re-run.\n");
    }
    echo "Created mu-plugins directory: {$mu_dir}\n";
}

// ── Install / update the mu-plugin ───────────────────────────────────────────
$target = $mu_dir . '/techjobs360-speed-optimizer.php';
$already = file_exists($target) && file_get_contents($target) === $plugin_code;

if ($already) {
    echo "Already up to date: {$target}\n";
} elseif (file_put_contents($target, $plugin_code) !== false) {
    echo "Installed: {$target}\n";
} else {
    die("ERROR: could not write to {$target}. Check folder permissions (755) and try again.\n");
}

// ── Purge LiteSpeed cache so the new markup goes live ────────────────────────
if (class_exists('\\LiteSpeed\\Core') || has_action('litespeed_purge_all')) {
    do_action('litespeed_purge_all');
    echo "LiteSpeed cache purged.\n";
} else {
    echo "NOTE: LiteSpeed not detected here — purge your page cache manually\n";
    echo "      (LiteSpeed / QUIC.cloud → Purge All, and Perfmatters → Clear Used CSS).\n";
}

echo "\n=== SUCCESS ===\n";
echo "Next steps:\n";
echo "  1. DELETE both web-root files now: deploy-speed-optimize.php and the root copy of\n";
echo "     techjobs360-speed-optimizer.php (the active copy lives safely in mu-plugins).\n";
echo "  2. Open the site in a private window and hard-refresh.\n";
echo "  3. Apply the Perfmatters / LiteSpeed / QUIC.cloud toggles in SPEED_OPTIMIZATION_GUIDE.md.\n";
echo "  4. Re-test at https://pagespeed.web.dev/ (mobile + desktop).\n";
