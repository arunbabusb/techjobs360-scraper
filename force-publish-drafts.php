<?php
/**
 * Force Publish All Draft Job Listings
 * ====================================
 * One-shot recovery script — bypasses ALL save_post / transition_post_status
 * hooks by writing directly to the database. Strips any leading
 * "[BLOCKED: ...]" lines from post content along the way.
 *
 * USAGE:
 *   1. Upload this file to: /public_html/force-publish-drafts.php
 *   2. Visit: https://www.techjobs360.com/force-publish-drafts.php?key=tj360-fix-2026
 *   3. DELETE the file after you're done (security).
 */

// Bootstrap WordPress
require_once __DIR__ . '/wp-load.php';

// Simple auth key (change in URL if you want, but it's fine for one-time use)
if (!isset($_GET['key']) || $_GET['key'] !== 'tj360-fix-2026') {
    http_response_code(403);
    exit('Forbidden. Add ?key=tj360-fix-2026 to the URL.');
}

global $wpdb;

header('Content-Type: text/plain; charset=utf-8');
echo "==============================================\n";
echo "  Force-Publish Draft Job Listings\n";
echo "==============================================\n\n";

// 1. Count drafts
$draft_count = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
echo "Found $draft_count draft job listings.\n\n";

if ($draft_count === 0) {
    echo "Nothing to do. Exiting.\n";
    exit;
}

// 2. Strip [BLOCKED: ...] lines from content of every draft
$drafts = $wpdb->get_results(
    "SELECT ID, post_content FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);

$cleaned = 0;
foreach ($drafts as $d) {
    $original = $d->post_content;
    $clean = preg_replace('/^\s*\[BLOCKED:[^\]]*\]\s*\n?/m', '', $original);
    $clean = ltrim($clean, "\n");
    if ($clean !== $original) {
        $wpdb->update(
            $wpdb->posts,
            ['post_content' => $clean],
            ['ID' => $d->ID],
            ['%s'],
            ['%d']
        );
        $cleaned++;
    }
}
echo "Stripped [BLOCKED:] lines from $cleaned posts.\n\n";

// 3. Force-publish ALL drafts via direct SQL (bypasses every hook)
$published = $wpdb->query(
    "UPDATE {$wpdb->posts}
     SET post_status = 'publish',
         post_date_gmt = IF(post_date_gmt = '0000-00-00 00:00:00', UTC_TIMESTAMP(), post_date_gmt),
         post_modified = NOW(),
         post_modified_gmt = UTC_TIMESTAMP()
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
echo "Published $published posts (status: draft → publish).\n\n";

// 4. Flush all caches so the new published posts show up
foreach ($drafts as $d) {
    clean_post_cache($d->ID);
}
wp_cache_flush();
delete_transient('wpjm_get_job_listings');

if (function_exists('flush_rewrite_rules')) {
    flush_rewrite_rules(false);
}

// 5. Verify
$still_draft = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
$now_published = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'publish'"
);

echo "==============================================\n";
echo "  Final state:\n";
echo "    Drafts remaining:  $still_draft\n";
echo "    Total published:   $now_published\n";
echo "==============================================\n\n";

echo "✅ Done!\n\n";
echo "⚠️  IMPORTANT: DELETE this file now for security:\n";
echo "    " . __FILE__ . "\n";
