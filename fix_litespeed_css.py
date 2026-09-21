import os
import json
import base64
import urllib.request

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

# PHP code to purge CSS/JS, purge all, and check LiteSpeed options
php_code = r"""
// Complete LiteSpeed CSS/JS and Page Cache Purge
if (defined('LSCWP_V')) {
    do_action('litespeed_purge_cssjs');
    do_action('litespeed_purge_all');
}

// Check LiteSpeed conf options
$conf = get_option('litespeed.conf.opt.optm-css_comb');
$comb_ext = get_option('litespeed.conf.opt.optm-css_comb_ext_inl');
$minify = get_option('litespeed.conf.opt.optm-css_min');

// If CSS combine is generating 404 missing files, disable CSS combine so theme styles load reliably!
// In LiteSpeed Cache: 0 = disabled, 1 = enabled
update_option('litespeed.conf.opt.optm-css_comb', 0);
update_option('litespeed.conf.opt.optm-css_comb_ext_inl', 0);

if (class_exists('\LiteSpeed\Purge')) {
    \LiteSpeed\Purge::purge_all();
}
if (class_exists('\LiteSpeed\Optimizer')) {
    // Purge optimizer cache
}
do_action('litespeed_purge_all');
"""

req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": php_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=15) as res:
        print(f"Snippet 314 update & purge executed: {res.status}")
except Exception as e:
    print(f"Error: {e}")
