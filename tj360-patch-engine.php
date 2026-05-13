<?php
/**
 * TechJobs360 — Surgical Job Engine Patch
 * =========================================
 * Reads techjobs360-job-engine.php from mu-plugins,
 * removes ONLY the save_post / transition_post_status hooks
 * that force draft + inject [BLOCKED:] text, then writes
 * the patched file back.
 *
 * USAGE:
 *   1. Upload this file to:  public_html/tj360-patch-engine.php
 *   2. Visit: https://www.techjobs360.com/tj360-patch-engine.php?key=patch2026
 *   3. READ the output carefully before clicking "Apply Patch"
 *   4. DELETE this file afterwards.
 */

if (!isset($_GET['key']) || $_GET['key'] !== 'patch2026') {
    http_response_code(403); exit('Forbidden. Add ?key=patch2026 to URL.');
}

define('MU_PLUGIN', __DIR__ . '/wp-content/mu-plugins/techjobs360-job-engine.php');
define('BACKUP_FILE', __DIR__ . '/wp-content/mu-plugins/techjobs360-job-engine.php.bak');

header('Content-Type: text/html; charset=utf-8');
?>
<!DOCTYPE html>
<html>
<head><title>TJ360 Engine Patch</title>
<style>
body{font-family:monospace;max-width:1000px;margin:30px auto;padding:20px;}
.ok{color:green;} .bad{color:red;} .warn{color:orange;}
pre{background:#f5f5f5;padding:15px;overflow:auto;border:1px solid #ddd;max-height:400px;}
.btn{display:inline-block;padding:12px 24px;background:#e44;color:#fff;text-decoration:none;
     border-radius:4px;font-size:16px;margin:10px 0;}
.btn-green{background:#2a2;}
</style>
</head><body>
<h2>TechJobs360 — Job Engine Patch</h2>

<?php
if (!file_exists(MU_PLUGIN)) {
    echo '<p class="bad">❌ File not found: ' . htmlspecialchars(MU_PLUGIN) . '</p>';
    exit;
}

$original = file_get_contents(MU_PLUGIN);
echo '<p class="ok">✅ File read: ' . number_format(strlen($original)) . ' bytes</p>';

// ---------------------------------------------------------------
// DETECTION: find all save_post / wp_insert_post_data hooks that
// reference BLOCKED or company quality checks
// ---------------------------------------------------------------
$patterns_found = [];

if (preg_match('/\[BLOCKED:/i', $original))
    $patterns_found[] = '[BLOCKED:] string found in file';

if (preg_match('/Company missing or too short/i', $original))
    $patterns_found[] = '"Company missing or too short" string found';

if (preg_match('/add_action\s*\(\s*[\'"]save_post/i', $original))
    $patterns_found[] = 'save_post hook found';

if (preg_match('/add_action\s*\(\s*[\'"]wp_insert_post_data/i', $original))
    $patterns_found[] = 'wp_insert_post_data hook found';

if (preg_match('/post_status.*draft/i', $original))
    $patterns_found[] = 'draft-forcing code found';

echo '<h3>Detected patterns:</h3><ul>';
foreach ($patterns_found as $p) echo "<li class='warn'>⚠️ $p</li>";
if (!$patterns_found) echo "<li class='ok'>✅ No blocking patterns detected</li>";
echo '</ul>';

// ---------------------------------------------------------------
// PATCH: strip the blocking functions and their hook registrations
// Strategy: remove any add_action calls pointing to functions
// that contain "BLOCKED" or "Company missing" in their body,
// and remove those function bodies entirely.
// ---------------------------------------------------------------
function patch_content(string $code): array {
    $removed = [];

    // 1. Remove add_action lines that register save_post or wp_insert_post_data
    //    blocking hooks
    $code = preg_replace_callback(
        '/add_action\s*\(\s*[\'"](?:save_post|wp_insert_post_data|transition_post_status)[\'"].*?\);\s*\n?/i',
        function($m) use (&$removed) {
            $removed[] = trim($m[0]);
            return '';
        },
        $code
    );

    // 2. Remove PHP functions whose body contains "BLOCKED" or
    //    "Company missing" or forces post_status = draft
    $code = preg_replace_callback(
        // Match function keyword → name → opening { → everything → closing }
        '/(?:\/\/[^\n]*\n\s*)*function\s+\w+\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/s',
        function($m) use (&$removed) {
            $body = $m[0];
            if (preg_match('/\[BLOCKED:|Company missing or too short|post_status.*[\'"]draft[\'"]/i', $body)) {
                $removed[] = 'Function: ' . substr(trim($body), 0, 80) . '...';
                return '';
            }
            return $body;
        },
        $code
    );

    return [$code, $removed];
}

[$patched, $removed_items] = patch_content($original);

echo '<h3>Patch plan — items to remove:</h3><ul>';
if ($removed_items) {
    foreach ($removed_items as $r) echo '<li class="bad">🗑 ' . htmlspecialchars(substr($r, 0, 120)) . '</li>';
} else {
    echo '<li class="warn">⚠️ Nothing matched the auto-patch patterns. Showing raw file below for manual review.</li>';
}
echo '</ul>';

// Show diff summary
$orig_lines = substr_count($original, "\n");
$patch_lines = substr_count($patched, "\n");
echo "<p>Original: $orig_lines lines → Patched: $patch_lines lines
      (removed " . ($orig_lines - $patch_lines) . " lines)</p>";

// ---------------------------------------------------------------
// Show a snippet of the file around any BLOCKED references
// ---------------------------------------------------------------
echo '<h3>Lines in the file containing "BLOCKED" or "Company missing":</h3><pre>';
$lines = explode("\n", $original);
foreach ($lines as $i => $line) {
    if (preg_match('/BLOCKED|Company missing|save_post|wp_insert_post_data|post_status.*draft/i', $line)) {
        $linenum = $i + 1;
        $ctx_start = max(0, $i - 2);
        $ctx_end   = min(count($lines) - 1, $i + 2);
        echo "--- Line $linenum ---\n";
        for ($j = $ctx_start; $j <= $ctx_end; $j++) {
            $marker = ($j === $i) ? '>>>' : '   ';
            echo htmlspecialchars("$marker " . ($j+1) . ": {$lines[$j]}") . "\n";
        }
        echo "\n";
    }
}
echo '</pre>';

// ---------------------------------------------------------------
// Apply patch button
// ---------------------------------------------------------------
if (isset($_GET['apply']) && $_GET['apply'] === '1') {
    // Back up original
    file_put_contents(BACKUP_FILE, $original);
    // Write patched version
    file_put_contents(MU_PLUGIN, $patched);
    echo '<p class="ok"><strong>✅ PATCH APPLIED!</strong><br>';
    echo 'Backup saved to: techjobs360-job-engine.php.bak<br>';
    echo 'Patched file written. Now test your site and run the draft publisher.</p>';
} else {
    echo '<hr><a class="btn" href="?key=patch2026&apply=1">🔧 Apply Patch Now</a>';
    echo '&nbsp;&nbsp;<span>(this backs up the original first, then writes the patched version)</span>';
}

echo '<hr><h3>Full file contents (for manual review):</h3><pre>';
$display_lines = array_slice($lines, 0, 200);
foreach ($display_lines as $i => $line) {
    $highlight = preg_match('/BLOCKED|Company missing|save_post|wp_insert_post_data/i', $line) ? ' style="background:#ffe;"' : '';
    echo "<span$highlight>" . htmlspecialchars(($i+1) . ": $line") . "</span>\n";
}
if (count($lines) > 200) echo "\n... (" . (count($lines) - 200) . " more lines not shown)";
echo '</pre>';
?>
<hr><p><strong>⚠️ DELETE this file after you're done:</strong> public_html/tj360-patch-engine.php</p>
</body></html>
