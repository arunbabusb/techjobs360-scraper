#!/usr/bin/env python3
"""READ-ONLY look at how FS Poster stores its Telegram message template.
Installs a temporary admin-only route, reads it, then deletes the snippet. Secrets are masked."""
import os, sys, time, json
import requests
WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-probe/1.0"}
NAME = "TJ360 temp FS Poster probe (delete)"
CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/fsp-probe', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function () {
    global $wpdb; $o = array();
    $rows = $wpdb->get_results("SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'fsp%telegram%' OR option_name LIKE 'fsp%twitter%' OR option_name LIKE 'fsp%share%' OR option_name LIKE 'fsp%hashtag%' LIMIT 80");
    foreach ($rows as $r) { $n = $r->option_name; $v = $r->option_value; if (preg_match('/token|secret|password|key|auth|cookie/i', $n)) { $v = '[masked]'; } $o['opt:' . $n] = substr($v, 0, 1500); }
    $P = $wpdb->prefix;
    $o['templates'] = $wpdb->get_results("SELECT id,title,provider,ai_model,type,prompt,fallback_text,config FROM {$P}fsp_ai_templates", ARRAY_A);
    $o['log_status_counts'] = $wpdb->get_results("SELECT status, COUNT(*) c FROM {$P}fsp_ai_logs WHERE created_at > DATE_SUB(NOW(), INTERVAL 7 DAY) GROUP BY status", ARRAY_A);
    $cols = $wpdb->get_col("SHOW COLUMNS FROM {$P}fsp_channels"); $o['channel_cols'] = $cols;
    $o['fsp_tables'] = $wpdb->get_col("SHOW TABLES LIKE '%fsp%'");
    foreach ($o['fsp_tables'] as $t) { if (preg_match('/(account|node|channel|schedule|log)/', $t)) { $o['cnt_'.$t] = $wpdb->get_var("SELECT COUNT(*) FROM `$t`"); } }
        $o['channels'] = $wpdb->get_results("SELECT c.id, c.channel_type, s.social_network FROM {$P}fsp_channels c LEFT JOIN {$P}fsp_channel_sessions s ON s.id=c.channel_session_id WHERE c.is_deleted=0", ARRAY_A);
    $o['tags'] = array(); $dir = WP_PLUGIN_DIR.'/fs-poster'; if (is_dir($dir)) { $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS)); $n=0; foreach ($it as $f) { if (++$n>6000) break; if (substr((string)$f,-4)!=='.php') continue; $c = @file_get_contents((string)$f); if ($c && preg_match_all('/custom_field[a-z_]*|\{cf[: ]|\{terms|\{post_url|\{content_short|\{excerpt/', $c, $m)) { foreach ($m[0] as $t) $o['tags'][$t] = 1; } } $o['tags'] = array_keys($o['tags']); }
    $o['jobmeta'] = $wpdb->get_col("SELECT DISTINCT meta_key FROM {$wpdb->postmeta} WHERE meta_key LIKE '\\_job\\_%' OR meta_key LIKE '\\_company%' OR meta_key LIKE 'fsp\\_%' LIMIT 40");
    foreach ($o['channels'] as &$c) { $c['custom_settings'] = substr((string) $c['custom_settings'], 0, 1500); }
    $pl = get_option('active_plugins'); $o['fs_plugins'] = array_values(array_filter($pl, function ($p) { return stripos($p, 'fs-poster') !== false || stripos($p, 'fsposter') !== false; }));
    return $o;
  }));
});
"""
def api(m, p, b=None):
    r = requests.request(m, f"{WP}/wp-json{p}", auth=AUTH, json=b, headers=UA, timeout=60)
    if r.status_code >= 400: raise RuntimeError(f"{m} {p}: {r.status_code} {r.text[:300]}")
    return r.json()
s = None
try:
    ex = next((x for x in (api("GET", "/code-snippets/v1/snippets") or []) if x.get("name") == NAME), None)
    body = {"name": NAME, "code": CODE, "scope": "global", "active": True}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print("snippet", s.get("id"), "active", s.get("active"), "err", str(s.get("code_error") or "")[:300])
    time.sleep(8)
    print(json.dumps(api("GET", "/tj360/v1/fsp-probe"), indent=1)[:6000])
finally:
    if s:
        try: requests.delete(f"{WP}/wp-json/code-snippets/v1/snippets/{s['id']}", auth=AUTH, headers=UA, timeout=60); print("probe snippet deleted")
        except Exception as e: print("delete failed", e)
