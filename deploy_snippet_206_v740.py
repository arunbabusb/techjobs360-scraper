import os
import json
import base64
import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# 1. Read .env
env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com").rstrip("/")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

# 2. Fetch current Snippet 206
req = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets/206", headers=headers)
with urllib.request.urlopen(req) as r:
    snippet_data = json.loads(r.read().decode())
    current_code = snippet_data.get("code", "")

print(f"Current Snippet 206 Code Length: {len(current_code)} chars")

# Update Version in header
current_code = re.sub(r'Version:\s*7\.[0-9]+\.[0-9]+', 'Version: 7.4.0', current_code)

# 3. Add Google Fonts Enqueue to tj360_human_design_and_schemas_head
fonts_enqueue = """    echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\\n";
    echo '<link href="https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,300..800;1,14..32,300..800&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">' . "\\n";"""

if "family=Plus+Jakarta+Sans" not in current_code:
    current_code = current_code.replace(
        "echo '<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\" crossorigin>' . \"\\n\";",
        fonts_enqueue
    )

# 4. Update CSS tokens in :root
current_code = re.sub(
    r'--tj-font-stack:\s*[^;]+;',
    '--tj-font-stack: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;\n            --tj-font-heading: "Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;',
    current_code
)

# 5. Add Headings font family rule
if "--tj-font-heading" in current_code and "h1, h2, h3, h4, h5, h6," not in current_code:
    heading_rule = """
        h1, h2, h3, h4, h5, h6,
        h1.entry-title,
        .entry-content h2,
        .entry-content h3 {
            font-family: var(--tj-font-heading) !important;
        }
"""
    current_code = current_code.replace("/* H1 Title */", heading_rule + "\n        /* H1 Title */")

# 6. Override theme chevron and normalize lists
old_list_pattern = r'/\* Lists & Bullet Points \*/.*?\.tj360-desc-body li \{[^}]+\}'
new_list_rules = """/* Lists & Bullet Points: Clean, Normal Upright, Eliminate Ugly Theme Chevron */
        .single .site-main .entry-content ul li::before,
        .single-job .site-content .site-main .entry-content ul li::before,
        .entry-content ul li::before {
            display: none !important;
            background: none !important;
            content: none !important;
            width: 0 !important;
            height: 0 !important;
        }
        .single-post .entry-content ul,
        .single-job_listing .entry-content ul,
        .entry-content ul,
        .tj360-job-detail ul,
        .tj360-desc-body ul {
            margin: 1.25rem 0 1.75rem !important;
            padding-left: 1.75rem !important;
            list-style: disc !important;
        }
        .single-post .entry-content li,
        .single-job_listing .entry-content li,
        .entry-content li,
        .tj360-job-detail li,
        .tj360-desc-body li {
            display: list-item !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 16px !important;
            font-weight: 400 !important;
            font-style: normal !important;
            line-height: 1.75 !important;
            color: var(--tj-text-main) !important;
            margin-bottom: 0.65rem !important;
            padding-left: 0.25rem !important;
        }

        /* Strong Emphasis */
        .entry-content strong,
        .entry-content b,
        .entry-content strong em,
        .entry-content em strong,
        .single-post .entry-content strong,
        .tj360-job-detail strong {
            font-weight: 700 !important;
            font-style: normal !important;
            color: var(--tj-heading) !important;
        }

        /* High-End Employer Compliance & Candidate Policies Box */
        .content-conclusion {
            background: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-left: 4px solid #2563eb !important;
            border-radius: 12px !important;
            padding: 24px 28px !important;
            margin: 32px 0 24px 0 !important;
            box-shadow: 0 4px 14px -2px rgba(15, 23, 42, 0.04) !important;
        }
        .content-conclusion ul {
            list-style: none !important;
            padding-left: 0 !important;
            margin: 0 !important;
        }
        .content-conclusion ul li {
            display: block !important;
            position: relative !important;
            padding-left: 26px !important;
            margin-bottom: 15px !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 15.5px !important;
            font-weight: 400 !important;
            font-style: normal !important;
            line-height: 1.7 !important;
            color: #334155 !important;
        }
        .content-conclusion ul li:last-child {
            margin-bottom: 0 !important;
        }
        .content-conclusion ul li::before {
            content: "✓" !important;
            position: absolute !important;
            left: 0 !important;
            top: 2px !important;
            color: #2563eb !important;
            font-weight: 800 !important;
            font-size: 14px !important;
            background: none !important;
            display: inline-block !important;
            width: auto !important;
            height: auto !important;
        }
        .content-conclusion strong,
        .content-conclusion b {
            color: #0f172a !important;
            font-weight: 700 !important;
            font-style: normal !important;
        }
        .content-conclusion em,
        .content-conclusion i,
        .content-conclusion span {
            font-style: normal !important;
            font-size: inherit !important;
        }

        /* AdSense Auto-Ad Overlap Protection Shield */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        div[id^="aswift_"],
        iframe[id^="aswift_"] {
            clear: both !important;
            margin: 24px auto !important;
            position: relative !important;
            z-index: 5 !important;
            max-width: 100% !important;
        }"""

current_code = re.sub(old_list_pattern, new_list_rules, current_code, flags=re.DOTALL)

# 7. Add Content Sanitizer Filter to the end of snippet 206
content_sanitizer = """
// 6. DYNAMIC CONTENT TYPOGRAPHY SANITIZER (Strip legacy 8pt & forced italics from scraped descriptions)
add_filter('the_content', 'tj360_sanitize_content_typography', 20);
function tj360_sanitize_content_typography($content) {
    if (!is_singular(['post', 'job_listing'])) {
        return $content;
    }
    // Strip micro font-size (8pt, 9pt, 10pt)
    $content = preg_replace('/font-size:\s*[0-9]+(?:\.[0-9]+)?(?:pt|px);?/i', '', $content);
    // Strip forced italics
    $content = preg_replace('/font-style:\s*italic;?/i', '', $content);
    // Strip inline fonts
    $content = preg_replace('/font-family:\s*[^;"]+;?/i', '', $content);
    // Clean empty style attributes
    $content = str_replace(['style=""', 'style=" "', 'style="  "'], '', $content);
    return $content;
}
"""

if "tj360_sanitize_content_typography" not in current_code:
    current_code += content_sanitizer

# Save modified code locally
with open("snippet_206_v740.php", "w", encoding="utf-8") as f:
    f.write(current_code)

# 8. Deploy to WordPress Code Snippets API
update_payload = {"code": current_code}
update_req = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps(update_payload).encode("utf-8"),
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(update_req, timeout=20) as resp:
        res = json.loads(resp.read().decode())
        print(f"✅ Successfully deployed Snippet 206 v7.4.0 (ID: {res.get('id')})!")
except Exception as e:
    print(f"❌ Error deploying snippet 206: {e}")
    sys.exit(1)

# 9. Clean Database content for recent Coinbase posts
print("\n--- Cleaning database content for recent Coinbase posts ---")
coinbase_post_ids = [170372, 170369, 170366]
for pid in coinbase_post_ids:
    try:
        p_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts/{pid}", headers=headers)
        with urllib.request.urlopen(p_req, timeout=15) as pres:
            p_data = json.loads(pres.read().decode())
            p_content = p_data["content"]["raw"] if "raw" in p_data["content"] else p_data["content"]["rendered"]
            
            # Sanitize content
            clean_p = re.sub(r'font-size:\s*[0-9]+(?:\.[0-9]+)?(?:pt|px);?', '', p_content, flags=re.IGNORECASE)
            clean_p = re.sub(r'font-style:\s*italic;?', '', clean_p, flags=re.IGNORECASE)
            clean_p = clean_p.replace('style=""', '').replace('style=" "', '')
            
            # Update post
            up_post = urllib.request.Request(
                f"{WP_URL}/wp-json/wp/v2/posts/{pid}",
                data=json.dumps({"content": clean_p}).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            with urllib.request.urlopen(up_post, timeout=15) as u_res:
                print(f"  Cleaned Post {pid} in database!")
    except Exception as e:
        print(f"  Note cleaning post {pid}: {e}")

# 10. Purge LiteSpeed Cache
try:
    urllib.request.urlopen(f"{WP_URL}/?LSCWP_CTRL=PURGE_ALL", timeout=10)
    print("\n✅ LiteSpeed Cache Purged successfully!")
except Exception as e:
    print(f"\nLiteSpeed Purge note: {e}")
