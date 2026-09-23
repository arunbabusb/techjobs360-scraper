import os
import sys
import json
import urllib.request
import base64
import time

sys.stdout.reconfigure(encoding='utf-8')

WP_URL      = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = "***REMOVED***"

creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
}

with open("snippet_206_v770.php", "r", encoding="utf-8") as f:
    s_code = f.read()

s_code = s_code.replace("v7.7.0 - Fluid Responsive Desktop & Mobile Typography Engine", "v7.8.0 - Rock-Solid Calculator Engine & Zero-WPAutoP Defense")

old_cleaner = """// 7. CLEANUP CALCULATOR & HUB MARKUP POST-WPAUTOP
add_filter('the_content', 'tj360_clean_calculator_markup', 99);
function tj360_clean_calculator_markup($content) {
    if (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false)) {
        $content = preg_replace('/<p>\s*<\/p>/', '', $content);
        $content = preg_replace('/<p>\s*(<\/?(?:div|section|table|tr|td|thead|tbody|th|button|ul|li|details|summary|h[1-6]|select|input)[^>]*>)\s*<\/p>/is', '$1', $content);
        $content = preg_replace('/(<\/?(?:button|span)[^>]*>)\s*<br\s*\/?>/is', '$1', $content);
        $content = preg_replace('/<br\s*\/?>\s*(<\/?(?:button|span)[^>]*>)/is', '$1', $content);
    }
    return $content;
}"""

new_cleaner = """// 7. PERMANENT WPAUTOP DISABLE & CLEANUP FOR CALCULATOR TOOLS (v7.8.0)
add_action('template_redirect', 'tj360_disable_wpautop_on_tools');
function tj360_disable_wpautop_on_tools() {
    if (is_page(array(20489, 19921, 19881, 169714)) || is_page(array('in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator', 'salary-tools'))) {
        remove_filter('the_content', 'wpautop');
    }
}

add_filter('the_content', 'tj360_clean_calculator_markup', 99);
function tj360_clean_calculator_markup($content) {
    if (is_page(array(20489, 19921, 19881, 169714)) || (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false))) {
        $content = str_replace(array('<p></p>', '<p> </p>', '<p>&nbsp;</p>', '<p><br></p>', '<p><br/></p>', '<p><br /></p>'), '', $content);
    }
    return $content;
}"""

if old_cleaner in s_code:
    s_code = s_code.replace(old_cleaner, new_cleaner)
    print("[OK] Replaced old catastrophic regex with clean disable_wpautop!")
else:
    print("[ERROR] old_cleaner not found in s_code!")
    sys.exit(1)

with open("snippet_206_v780_clean.php", "w", encoding="utf-8") as f:
    f.write(s_code)

print("Saved snippet_206_v780_clean.php, length:", len(s_code))

snippet_name = "TechJobs360 Elite Growth, Monetization & UX Design System (v7.8.0 - Rock-Solid Calculator Engine & Zero-WPAutoP Defense)"
req_s = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps({"name": snippet_name, "code": s_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

print("Deploying Snippet 206 v7.8.0 to WordPress...")
with urllib.request.urlopen(req_s, timeout=30) as res:
    resp = json.loads(res.read().decode("utf-8"))
    print("✅ Snippet 206 v7.8.0 deployed! Status:", res.status, "Active:", resp.get("active"), "Name:", resp.get("name"))
