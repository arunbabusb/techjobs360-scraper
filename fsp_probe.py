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
    $t = $wpdb->get_col("SHOW TABLES LIKE '%fsp%'"); $o['tables'] = $t;
    foreach ($t as $tb) {
      $cols = $wpdb->get_col("SHOW COLUMNS FROM `$tb`"); $o['cols:' . $tb] = $cols;
      $o['count:' . $tb] = (int) $wpdb->get_var("SELECT COUNT(*) FROM `$tb`");
      if (preg_match('/channel|account/', $tb) && !preg_match('/status|sessions|schedule/', $tb)) {
        $rs = $wpdb->get_results("SELECT * FROM `$tb` LIMIT 12", ARRAY_A);
        foreach ($rs as &$r) { foreach ($r as $k => $v) { if (preg_match('/token|secret|password|cookie|auth|proxy|options|data|access/i', $k)) { $r[$k] = '[masked]'; } else { $r[$k] = substr((string) $v, 0, 300); } } }
        $o['rows:' . $tb] = $rs;
      }
    }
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
