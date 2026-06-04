<?php
/**
 * Plugin Name: TJ360 Quality Monitor (mu-plugin)
 * Description: Daily quality report email to admin, surfaces pollution
 *              attempts, stale scrapers, mail-send failures, and any
 *              new pattern that slips past the existing defense layers.
 *              The missing visibility piece in the prevention plan.
 *
 * This is the "stop it from happening again" layer that ties all the
 * existing defenses (mail-fix, scraper-trace, continuous-strip,
 * .htaccess allowlist) together with a daily digest so any new bug
 * is caught within 24 hours instead of accumulating for a week.
 */
if (!defined('ABSPATH')) exit;

const TJ360_QM_HOOK = 'tj360_quality_monitor_daily';

// Schedule daily run (idempotent — survives plugin reloads)
add_action('init', function () {
    if (!wp_next_scheduled(TJ360_QM_HOOK)) {
        // Run at 06:00 UTC daily — early enough that user sees it with morning coffee
        $next = strtotime('tomorrow 06:00 UTC');
        wp_schedule_event($next, 'daily', TJ360_QM_HOOK);
    }
});

add_action(TJ360_QM_HOOK, 'tj360_qm_run_report');

// Also expose a "send now" admin URL for testing: /?tj360_qm_run=<secret>
add_action('init', function () {
    if (!isset($_GET['tj360_qm_run'])) return;
    if (!current_user_can('manage_options')) return;
    tj360_qm_run_report();
    wp_die('Quality monitor report sent. Check ' . get_option('admin_email'));
});


function tj360_qm_run_report() {
    global $wpdb;

    // 1. Job creation in last 24h, broken down by source
    $rows_by_source = $wpdb->get_results("
        SELECT COALESCE(NULLIF(pm.meta_value, ''), '(untagged)') AS source, COUNT(*) AS cnt
        FROM {$wpdb->posts} p
        LEFT JOIN {$wpdb->postmeta} pm ON pm.post_id = p.ID AND pm.meta_key = '_tj360pro_source'
        WHERE p.post_type='job_listing' AND p.post_status='publish'
          AND p.post_date_gmt > DATE_SUB(UTC_TIMESTAMP(), INTERVAL 1 DAY)
        GROUP BY source
        ORDER BY cnt DESC LIMIT 50
    ");
    $total_24h = 0;
    foreach ($rows_by_source as $r) $total_24h += (int)$r->cnt;

    // 2. Pollution attempts caught by each layer
    $pollution = [
        'embedded_css'         => (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish' AND post_content LIKE '%tjobs360-styles%'"),
        'embedded_jsonld'      => (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish' AND post_content LIKE '%application/ld+json%'"),
        'entity_encoded_html'  => (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish' AND post_content LIKE '&lt;div%'"),
        'entity_encoded_title' => (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish' AND (post_title LIKE '%&amp;%' OR post_title LIKE '%&#%')"),
    ];

    // 3. Trace log: pollution attempts caught by Layer 2 in last 24h
    $trace_log = WP_CONTENT_DIR . '/tj360-scraper-trace.log';
    $trace_recent = ['total' => 0, 'polluted_attempts' => 0, 'unique_ips' => [], 'unique_uas' => []];
    if (file_exists($trace_log)) {
        $cutoff_ts = time() - 86400;
        // Read tail (last ~5000 lines)
        $lines = @file($trace_log, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
        $lines = $lines ? array_slice($lines, -5000) : [];
        foreach ($lines as $l) {
            $e = json_decode($l, true);
            if (!$e) continue;
            $t = strtotime($e['time'] ?? '1970-01-01');
            if ($t < $cutoff_ts) continue;
            $trace_recent['total']++;
            if (($e['has_style_tag'] ?? 'no') === 'YES' || ($e['has_jsonld'] ?? 'no') === 'YES') {
                $trace_recent['polluted_attempts']++;
            }
            if (!empty($e['ip']))  $trace_recent['unique_ips'][$e['ip']]  = ($trace_recent['unique_ips'][$e['ip']]  ?? 0) + 1;
            if (!empty($e['ua']))  $trace_recent['unique_uas'][$e['ua']]  = ($trace_recent['unique_uas'][$e['ua']]  ?? 0) + 1;
        }
        arsort($trace_recent['unique_ips']);
        arsort($trace_recent['unique_uas']);
        $trace_recent['unique_ips'] = array_slice($trace_recent['unique_ips'], 0, 10, true);
        $trace_recent['unique_uas'] = array_slice($trace_recent['unique_uas'], 0, 10, true);
    }

    // 4. Continuous-strip log: pollution cleaned in last 24h
    $strip_log = WP_CONTENT_DIR . '/tj360-continuous-strip.log';
    $strip_cleaned_24h = 0;
    if (file_exists($strip_log)) {
        $lines = @file($strip_log, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
        $cutoff_ts = time() - 86400;
        foreach (($lines ?: []) as $l) {
            // line format: "2026-06-04T05:21:00+00:00 cleaned=12"
            if (preg_match('/^(\S+)\s+cleaned=(\d+)/', $l, $m)) {
                if (strtotime($m[1]) >= $cutoff_ts) $strip_cleaned_24h += (int)$m[2];
            }
        }
    }

    // 5. Mail health: send a self-test, capture result
    $mail_ok = wp_mail(get_option('admin_email'), '__tj360_qm_selftest__', 'self-test');
    // Don't actually want this self-test in the inbox — but it confirms wp_mail returns true
    // (The real digest email below is the visible one.)

    // 6. Alert subscriber stats
    $alerts_table = $wpdb->prefix . 'tj360_alerts';
    $alerts_total = $wpdb->get_var("SELECT COUNT(*) FROM $alerts_table");
    $alerts_confirmed = $wpdb->get_var("SELECT COUNT(*) FROM $alerts_table WHERE confirmed=1");

    // 7. Job DB snapshot
    $total_publish = (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish'");
    $total_trash   = (int)$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='trash'");
    $total_orphan  = (int)$wpdb->get_var("
        SELECT COUNT(*) FROM {$wpdb->posts} p
        LEFT JOIN {$wpdb->postmeta} pm ON pm.post_id = p.ID AND pm.meta_key = '_tj360pro_source'
        WHERE p.post_type='job_listing' AND p.post_status='publish' AND pm.meta_value IS NULL");

    // 8. Build the email
    $any_red_flag = $pollution['embedded_css'] > 0
                  || $pollution['embedded_jsonld'] > 0
                  || $pollution['entity_encoded_html'] > 0
                  || $pollution['entity_encoded_title'] > 50  // threshold
                  || !$mail_ok
                  || $trace_recent['polluted_attempts'] > 0;
    $flag_emoji = $any_red_flag ? '🚨' : '✅';

    $h = "<!DOCTYPE html><html><head><meta charset='utf-8'></head>
<body style='font-family:Inter,system-ui,sans-serif;background:#f8fafc;margin:0;padding:20px;color:#0f172a'>
<div style='max-width:720px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,.06)'>
  <div style='background:" . ($any_red_flag ? '#fef2f2' : '#ecfdf5') . ";padding:24px 28px;border-bottom:1px solid #e5e7eb'>
    <h1 style='margin:0;font-size:20px;color:" . ($any_red_flag ? '#991b1b' : '#065f46') . "'>$flag_emoji TJ360 Daily Quality Report</h1>
    <p style='margin:4px 0 0;font-size:13px;color:#64748b'>" . gmdate('Y-m-d') . " UTC · techjobs360.com</p>
  </div>
  <div style='padding:24px 28px'>";

    // Database snapshot
    $h .= "<h2 style='font-size:15px;margin:0 0 8px'>📊 Database snapshot</h2>";
    $h .= "<table style='width:100%;border-collapse:collapse;font-size:13px'>
        <tr><td style='padding:4px 0'>Publish</td><td style='text-align:right'><strong>" . number_format($total_publish) . "</strong></td></tr>
        <tr><td style='padding:4px 0'>Trash</td><td style='text-align:right;color:#64748b'>" . number_format($total_trash) . "</td></tr>
        <tr><td style='padding:4px 0'>Created in last 24h</td><td style='text-align:right;color:#0369a1'>+" . number_format($total_24h) . "</td></tr>
        <tr><td style='padding:4px 0'>Orphans (no source tag)</td><td style='text-align:right;color:" . ($total_orphan > 1000 ? '#dc2626' : '#64748b') . "'>" . number_format($total_orphan) . "</td></tr>
        </table>";

    // Pollution status (the core "is anything broken right now")
    $h .= "<h2 style='font-size:15px;margin:24px 0 8px'>🛡 Pollution defense status</h2>";
    $h .= "<table style='width:100%;border-collapse:collapse;font-size:13px'>";
    foreach ([
        'embedded_css'         => 'Jobs with embedded &lt;style&gt; in content',
        'embedded_jsonld'      => 'Jobs with embedded JSON-LD in content',
        'entity_encoded_html'  => 'Jobs with entity-encoded HTML (&amp;lt;div…)',
        'entity_encoded_title' => 'Jobs with HTML entities in title',
    ] as $k => $label) {
        $v = $pollution[$k];
        $color = $v > 0 ? '#dc2626' : '#16a34a';
        $icon = $v > 0 ? '⚠' : '✓';
        $h .= "<tr><td style='padding:4px 0'>$icon $label</td><td style='text-align:right;color:$color'><strong>$v</strong></td></tr>";
    }
    $h .= "</table>";

    // Pollution attempts caught (proof the defenses worked)
    $h .= "<h2 style='font-size:15px;margin:24px 0 8px'>🔍 Last 24h — insert attempts</h2>";
    $h .= "<table style='width:100%;border-collapse:collapse;font-size:13px'>
        <tr><td>Total inserts logged (Layer 2 trace)</td><td style='text-align:right'><strong>" . number_format($trace_recent['total']) . "</strong></td></tr>
        <tr><td>↳ pollution attempts blocked at insert</td><td style='text-align:right;color:" . ($trace_recent['polluted_attempts'] > 0 ? '#dc2626' : '#16a34a') . "'><strong>" . number_format($trace_recent['polluted_attempts']) . "</strong></td></tr>
        <tr><td>Pollution stripped by 60s cron (Layer 3)</td><td style='text-align:right;color:" . ($strip_cleaned_24h > 0 ? '#dc2626' : '#16a34a') . "'><strong>" . number_format($strip_cleaned_24h) . "</strong></td></tr>
        </table>";

    // Top inserter IPs and UAs (helps spot rogue scrapers)
    if (!empty($trace_recent['unique_ips'])) {
        $h .= "<h3 style='font-size:13px;margin:16px 0 6px;color:#475569'>Top 5 inserter IPs (24h)</h3>";
        $h .= "<table style='width:100%;border-collapse:collapse;font-size:12px;color:#475569'>";
        $i = 0;
        foreach ($trace_recent['unique_ips'] as $ip => $cnt) {
            if ($i++ >= 5) break;
            $h .= "<tr><td style='padding:2px 0;font-family:monospace'>$ip</td><td style='text-align:right'>" . number_format($cnt) . "</td></tr>";
        }
        $h .= "</table>";
    }
    if (!empty($trace_recent['unique_uas'])) {
        $h .= "<h3 style='font-size:13px;margin:16px 0 6px;color:#475569'>Top 5 inserter User-Agents (24h)</h3>";
        $h .= "<table style='width:100%;border-collapse:collapse;font-size:12px;color:#475569'>";
        $i = 0;
        foreach ($trace_recent['unique_uas'] as $ua => $cnt) {
            if ($i++ >= 5) break;
            $h .= "<tr><td style='padding:2px 0;font-family:monospace;word-break:break-all'>" . esc_html(substr($ua, 0, 80)) . "</td><td style='text-align:right;white-space:nowrap'>" . number_format($cnt) . "</td></tr>";
        }
        $h .= "</table>";
    }

    // By-source breakdown
    $h .= "<h2 style='font-size:15px;margin:24px 0 8px'>📥 New jobs by source (24h)</h2>";
    $h .= "<table style='width:100%;border-collapse:collapse;font-size:13px'>";
    foreach (array_slice($rows_by_source, 0, 25) as $r) {
        $sc = $r->source === '(untagged)' ? '#dc2626' : '#0f172a';
        $h .= "<tr><td style='padding:3px 0;color:$sc'>" . esc_html($r->source) . "</td><td style='text-align:right'>" . number_format($r->cnt) . "</td></tr>";
    }
    $h .= "</table>";

    // Infrastructure status
    $h .= "<h2 style='font-size:15px;margin:24px 0 8px'>⚙ Infrastructure</h2>";
    $h .= "<table style='width:100%;border-collapse:collapse;font-size:13px'>
        <tr><td>wp_mail() working</td><td style='text-align:right;color:" . ($mail_ok ? '#16a34a' : '#dc2626') . "'>" . ($mail_ok ? 'YES ✓' : 'NO ✗') . "</td></tr>
        <tr><td>Alert subscribers (total)</td><td style='text-align:right'><strong>" . number_format($alerts_total) . "</strong></td></tr>
        <tr><td>↳ confirmed</td><td style='text-align:right'>" . number_format($alerts_confirmed) . "</td></tr>
        </table>";

    $h .= "<p style='margin-top:32px;padding-top:16px;border-top:1px solid #e5e7eb;font-size:11px;color:#94a3b8;text-align:center'>
        Automated by TJ360 Quality Monitor mu-plugin · runs daily at 06:00 UTC<br>
        Adjust threshold or schedule by editing <code>mu-plugins/techjobs360-quality-monitor.php</code>
        </p>
        </div></div></body></html>";

    // Subject reflects status
    $subject = $any_red_flag ? '🚨 TJ360 Daily Quality — issues detected' : '✅ TJ360 Daily Quality — all clean';

    wp_mail(
        get_option('admin_email'),
        $subject,
        $h,
        ['Content-Type: text/html; charset=UTF-8']
    );
}
