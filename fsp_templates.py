#!/usr/bin/env python3
"""Updates FS Poster per-channel post text (backup first, read-back verify).
Installs a temporary admin-only route, reads it, then deletes the snippet. Secrets are masked."""
import os, sys, time, json
import requests
WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-probe/1.0"}
NAME = "TJ360 temp FS Poster templates (delete)"
CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/fsp-tpl', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function () {
    global $wpdb; $P = $wpdb->prefix; $E = "{custom_field_fsp_employer}"; $L = "{custom_field_fsp_location}"; $S = "{custom_field_fsp_summary}";
    $t = array(
      16 => "\xF0\x9F\x86\x95 {post_title}\n\xF0\x9F\x8F\xA2 $E\n\xF0\x9F\x93\x8D $L\n\n$S\n\n\xF0\x9F\x91\x89 Apply & full details: {post_url}\n\n\xF0\x9F\x93\xA3 New jobs every day \xE2\x86\x92 t.me/techjobs360\n\xF0\x9F\x94\x81 Forward this to a friend who is job hunting\n#TechJobs360 #IndiaJobs #Hiring",
      7  => "\xF0\x9F\x9A\x80 Hiring: {post_title}\n\xF0\x9F\x8F\xA2 $E\n\xF0\x9F\x93\x8D $L\n\n$S\n\n\xE2\x9C\x85 Apply & full details \xF0\x9F\x91\x89 {post_url}\n\n\xF0\x9F\x94\x94 Follow TechJobs360 for fresh tech & core engineering jobs every day.\n#TechJobs360 #Hiring #IndiaJobs #Engineering #Careers",
      13 => "\xF0\x9F\x9A\x80 Now Hiring: {post_title}\n\xF0\x9F\x8F\xA2 $E\n\xF0\x9F\x93\x8D $L\n\n$S\n\n\xF0\x9F\x94\x97 Apply: link in bio \xE2\x86\x92 techjobs360.com\n\xF0\x9F\x92\xBE Save \xC2\xB7 \xF0\x9F\x93\xA4 Share \xC2\xB7 Follow for daily jobs\n#TechJobs360 #IndiaJobs #Hiring #JobsInIndia #EngineeringJobs #Careers",
      15 => "\xF0\x9F\x86\x95 {post_title}\n\xF0\x9F\x8F\xA2 $E \xC2\xB7 \xF0\x9F\x93\x8D $L\n\n$S\n\nApply \xF0\x9F\x91\x89 {post_url}\n#TechJobs360 #IndiaJobs #Hiring"
    );
    $o = array('backup_option' => ''); $bk = array();
    $rows = $wpdb->get_results("SELECT id, custom_settings FROM {$P}fsp_channels WHERE is_deleted=0 AND id IN (7,13,15,16)", ARRAY_A);
    foreach ($rows as $r) { $bk[$r['id']] = $r['custom_settings']; }
    $key = 'tj360_fsp_tpl_backup'; if (!get_option($key)) { add_option($key, $bk, '', 'no'); } $o['backup_option'] = $key;
    foreach ($rows as $r) {
      $cs = json_decode($r['custom_settings'], true); if (!is_array($cs)) { $o['skip_'.$r['id']] = 'bad json'; continue; }
      $cs['custom_post_data']['post_content'] = $t[(int)$r['id']]; $cs['custom_post_data']['use_custom_post_content'] = true;
      $wpdb->update($P.'fsp_channels', array('custom_settings' => wp_json_encode($cs, JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES)), array('id' => (int)$r['id']));
    }
    foreach ($wpdb->get_results("SELECT id, custom_settings FROM {$P}fsp_channels WHERE id IN (7,13,15,16)", ARRAY_A) as $r) { $c = json_decode($r['custom_settings'], true); $o['readback'][$r['id']] = $c['custom_post_data']['post_content'] ?? 'MISSING'; }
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
    print(json.dumps(api("GET", "/tj360/v1/fsp-tpl"), indent=1)[:5000])
finally:
    if s:
        try: requests.delete(f"{WP}/wp-json/code-snippets/v1/snippets/{s['id']}", auth=AUTH, headers=UA, timeout=60); print("template snippet deleted")
        except Exception as e: print("delete failed", e)
