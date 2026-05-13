<?php
/**
 * TJ360 — Targeted Fix + Force Publish
 * Visit: /tj360-patch-engine.php?key=patch2026
 * DELETE after use.
 */
if (!isset($_GET['key']) || $_GET['key'] !== 'patch2026') {
    http_response_code(403); exit('Forbidden.');
}

require_once __DIR__ . '/wp-load.php';
global $wpdb;

header('Content-Type: text/plain; charset=utf-8');
echo "TJ360 Fix + Publish\n";
echo "===================\n\n";

// ── STEP 1: Remove the blocking wp_insert_post_data filter from job-engine ───
$mu      = __DIR__ . '/wp-content/mu-plugins/techjobs360-job-engine.php';
$removed = false;

if (file_exists($mu)) {
    $src = file_get_contents($mu);

    // Remove exactly the line that registers the blocking gate_insert filter
    $patched = preg_replace(
        '/[ \t]*add_filter\s*\(\s*[\'"]wp_insert_post_data[\'"]\s*,\s*\[\s*\$this\s*,\s*[\'"]gate_insert[\'"]\s*\][^)]*\)\s*;\s*\n?/i',
        '',
        $src
    );

    // Also remove any standalone add_filter for wp_insert_post_data targeting draft forcing
    $patched = preg_replace(
        '/[ \t]*add_filter\s*\(\s*[\'"]wp_insert_post_data[\'"].*?gate.*?\)\s*;\s*\n?/i',
        '',
        $patched
    );

    if ($patched !== $src) {
        file_put_contents($mu . '.bak', $src);
        file_put_contents($mu, $patched);
        $removed = true;
        echo "✅ PATCHED: removed wp_insert_post_data/gate_insert from job-engine.php\n";
        echo "   Backup saved as techjobs360-job-engine.php.bak\n\n";
    } else {
        // Try a line-by-line approach as fallback
        $lines_in  = explode("\n", $src);
        $lines_out = [];
        $dropped   = 0;
        foreach ($lines_in as $line) {
            if (stripos($line, 'wp_insert_post_data') !== false && stripos($line, 'gate_insert') !== false) {
                $dropped++;
                echo "   Dropped line: " . trim($line) . "\n";
            } else {
                $lines_out[] = $line;
            }
        }
        if ($dropped > 0) {
            file_put_contents($mu . '.bak', $src);
            file_put_contents($mu, implode("\n", $lines_out));
            $removed = true;
            echo "✅ PATCHED (line-by-line): removed $dropped line(s)\n\n";
        } else {
            echo "⚠️  Could not find the exact line — manual edit needed.\n";
            echo "   Look for: add_filter('wp_insert_post_data'... gate_insert ...) on line ~53\n\n";
        }
    }
} else {
    echo "⚠️  techjobs360-job-engine.php not found\n\n";
}

// ── STEP 2: Remove wp_insert_post_data filter at runtime (immediate effect) ──
// Remove any registered wp_insert_post_data hooks that force draft
global $wp_filter;
if (isset($wp_filter['wp_insert_post_data'])) {
    foreach ($wp_filter['wp_insert_post_data']->callbacks as $priority => $callbacks) {
        foreach ($callbacks as $tag => $cb) {
            $fn = $cb['function'];
            // Check if it's an object method (array callback)
            if (is_array($fn) && is_object($fn[0]) && method_exists($fn[0], 'gate_insert')) {
                remove_filter('wp_insert_post_data', $fn, $priority);
                echo "✅ Removed gate_insert hook at runtime (priority $priority)\n\n";
            }
        }
    }
}

// ── STEP 3: Strip [BLOCKED:] from all draft content ─────────────────────────
$drafts = $wpdb->get_results(
    "SELECT ID, post_content FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
$total   = count($drafts);
$cleaned = 0;
foreach ($drafts as $d) {
    $clean = preg_replace('/^\s*\[BLOCKED:[^\]]*\]\s*\n?/m', '', $d->post_content);
    $clean = ltrim($clean, "\n");
    if ($clean !== $d->post_content) {
        $wpdb->update($wpdb->posts, ['post_content' => $clean], ['ID' => $d->ID], ['%s'], ['%d']);
        $cleaned++;
    }
}
echo "Cleaned [BLOCKED:] from $cleaned / $total drafts\n\n";

// ── STEP 4: Force-publish ALL drafts via direct SQL ──────────────────────────
$published = $wpdb->query(
    "UPDATE {$wpdb->posts}
     SET post_status      = 'publish',
         post_modified     = NOW(),
         post_modified_gmt = UTC_TIMESTAMP()
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
echo "SQL publish: $published rows updated\n\n";

// ── STEP 5: Flush caches ─────────────────────────────────────────────────────
foreach ($drafts as $d) clean_post_cache($d->ID);
wp_cache_flush();
flush_rewrite_rules(false);

// ── STEP 6: Verify ───────────────────────────────────────────────────────────
$still_draft = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'draft'"
);
$now_live = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts}
     WHERE post_type = 'job_listing' AND post_status = 'publish'"
);

echo "==========================================\n";
echo "  Drafts remaining : $still_draft\n";
echo "  Total live jobs  : $now_live\n";
echo "==========================================\n\n";

if ($still_draft === 0) {
    echo "ALL DONE - every job is now live!\n";
} else {
    echo "WARNING: $still_draft still stuck.\n";
    echo "The blocking filter may still be active at runtime.\n";
    echo "Check other mu-plugins or theme functions.php.\n";
}

echo "\nDELETE this file: public_html/tj360-patch-engine.php\n";
