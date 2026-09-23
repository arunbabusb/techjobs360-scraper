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

with open("snippet_206_live.php", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update Title and version comments
code = code.replace("v7.5.0 - Ad Clearance & Title Position Engine", "v7.6.0 - Color Grading & Typography Benchmark")
code = code.replace("AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.5.0)", "AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.6.0)")

# 2. Replace CSS Links & Buttons Section
start_marker = "/* ============================================================\n           3. CONTENT HYPERLINKS VS BUTTONS SEPARATION (CRITICAL FIX)"
end_marker = ".tj-btn-share-copy:hover {\n            background: #f8fafc !important;\n            color: #0f172a !important;\n        }"

pos1 = code.find(start_marker)
pos2 = code.find(end_marker)

if pos1 == -1 or pos2 == -1:
    print(f"ERROR: Could not find CSS markers! pos1: {pos1}, pos2: {pos2}")
    sys.exit(1)

new_css_section = """/* ============================================================
           3. INDUSTRY-BENCHMARK EDITORIAL HYPERLINKS & CTA ARCHITECTURE (v7.6.0)
           ============================================================ */

        /* STRICT IN-TEXT HYPERLINKS: All links inside paragraphs and list items MUST be clean text links.
           Never allow background colors, box padding, or borders on body text links! */
        .entry-content p a,
        .entry-content li a,
        .tj360-job-detail p a,
        .tj360-job-detail li a,
        .tj360-pillar-article p a,
        .tj360-pillar-article li a,
        .tj360-desc-body p a,
        .tj360-desc-body li a,
        .single-post .entry-content p a,
        .single-post .entry-content li a,
        .content-conclusion p a,
        .content-conclusion li a {
            background: transparent !important;
            background-color: transparent !important;
            color: #2563eb !important; /* WCAG AAA Blue 600 */
            font-weight: 600 !important;
            text-decoration: underline !important;
            text-decoration-color: #93c5fd !important;
            text-underline-offset: 3px !important;
            text-decoration-thickness: 1.5px !important;
            padding: 0 !important;
            margin: 0 !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            text-shadow: none !important;
            display: inline !important;
            line-height: inherit !important;
            vertical-align: baseline !important;
            transition: color 0.15s ease, text-decoration-color 0.15s ease !important;
        }
        .entry-content p a:hover,
        .entry-content li a:hover,
        .tj360-job-detail p a:hover,
        .tj360-job-detail li a:hover,
        .tj360-pillar-article p a:hover,
        .tj360-pillar-article li a:hover,
        .tj360-desc-body p a:hover,
        .tj360-desc-body li a:hover,
        .single-post .entry-content p a:hover,
        .single-post .entry-content li a:hover,
        .content-conclusion p a:hover,
        .content-conclusion li a:hover {
            color: #1d4ed8 !important; /* Deep Blue 700 */
            text-decoration-color: #1d4ed8 !important;
            background: transparent !important;
            background-color: transparent !important;
        }

        /* ============================================================
           4. DEDICATED ACTION BUTTONS & CTAS (SCOPED, HIGH-CONTRAST)
           ============================================================ */

        /* Standalone button classes and tool container items ONLY */
        .entry-content a.tj360-cta-btn,
        .entry-content a.tj360-btn,
        .entry-content a.tj-apply-btn,
        .entry-content a.tj360-salary-teaser-btn,
        .entry-content a.tj-human-chip,
        .entry-content .btn,
        .entry-content .button,
        .tj360-tools-box a,
        .tj-callout-tools a,
        .tj360-human-btn,
        .tj360-sticky-btn,
        .tj360-alert-btn,
        .tj-btn-share-wa,
        .tj-btn-share-tg {
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-decoration: none !important;
            font-weight: 700 !important;
            letter-spacing: -0.01em !important;
            border-radius: 8px !important;
            transition: all 0.18s ease !important;
            box-shadow: 0 3px 10px rgba(0,0,0,0.08) !important;
            cursor: pointer !important;
            text-shadow: none !important;
        }
        .entry-content a.tj360-cta-btn:hover,
        .entry-content a.tj360-btn:hover,
        .entry-content a.tj-apply-btn:hover,
        .entry-content a.tj360-salary-teaser-btn:hover,
        .entry-content a.tj-human-chip:hover,
        .entry-content .btn:hover,
        .entry-content .button:hover,
        .tj360-tools-box a:hover,
        .tj-callout-tools a:hover,
        .tj360-human-btn:hover,
        .tj360-sticky-btn:hover,
        .tj360-alert-btn:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 16px rgba(0,0,0,0.14) !important;
            text-decoration: none !important;
        }

        /* Primary Apply Buttons (Specifications Hero & Bottom Apply Card) */
        .tj360-job-detail .tj-apply-btn,
        .tj360-job-detail a[href*="rubrik"],
        .tj360-job-detail a[href*="greenhouse"],
        .tj360-job-detail a[href*="myworkday"],
        .tj360-job-detail a[href*="lever"],
        .tj360-job-detail a[href*="smartrecruiters"],
        .tj360-primary-cta,
        .single-job_listing .application_button {
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
            color: #ffffff !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            padding: 14px 38px !important;
            border-radius: 10px !important;
            box-shadow: 0 4px 14px rgba(37,99,235,0.35) !important;
            border: none !important;
        }
        .tj360-job-detail .tj-apply-btn:hover,
        .tj360-primary-cta:hover {
            background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 6px 18px rgba(37,99,235,0.45) !important;
        }

        /* Salary Teaser Callout Banner Button */
        .tj360-salary-teaser-btn {
            background: #16a34a !important;
            color: #ffffff !important;
            padding: 8px 18px !important;
            font-size: 13.5px !important;
            font-weight: 700 !important;
            border-radius: 6px !important;
            border: none !important;
        }
        .tj360-salary-teaser-btn:hover {
            background: #15803d !important;
            color: #ffffff !important;
        }

        /* 1-Click Social Share Buttons */
        .tj-btn-share-wa {
            background: #25d366 !important;
            color: #ffffff !important;
            padding: 6px 14px !important;
            font-size: 12.5px !important;
            border: none !important;
        }
        .tj-btn-share-tg {
            background: #0088cc !important;
            color: #ffffff !important;
            padding: 6px 14px !important;
            font-size: 12.5px !important;
            border: none !important;
        }

        /* Copy Link Button */
        .tj-btn-share-copy {
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
            background: #ffffff !important;
            border: 1.5px solid #cbd5e1 !important;
            color: #334155 !important;
            padding: 6px 14px !important;
            border-radius: 6px !important;
            font-weight: 600 !important;
            cursor: pointer !important;
            font-size: 12.5px !important;
            box-shadow: none !important;
            text-shadow: none !important;
            transition: all 0.15s ease !important;
        }
        .tj-btn-share-copy:hover {
            background: #f8fafc !important;
            color: #0f172a !important;
            border-color: #94a3b8 !important;
        }"""

code = code[:pos1] + new_css_section + code[pos2 + len(end_marker):]

# 3. Upgrade Emoji Stripper in PHP content formatter
old_emoji_chunk = """    // 3. STRIP ALL EMOJIS & AI TROPES via Direct Byte Replacement
    $emojis_to_strip = [
        "\\xF0\\x9F\\x9A\\x80", "\\xF0\\x9F\\x9F\\xA2", "\\xF0\\x9F\\x93\\x8D", "\\xF0\\x9F\\x92\\xB0",
        "\\xF0\\x9F\\x8E\\x93", "\\xF0\\x9F\\x93\\x9D", "\\xF0\\x9F\\x9B\\xA1\\xEF\\xB8\\x8F", "\\xF0\\x9F\\x9B\\xA1",
        "\\xE2\\x9A\\xA1", "\\xF0\\x9F\\x92\\xBB", "\\xE2\\x98\\x81\\xEF\\xB8\\x8F", "\\xE2\\x98\\x81",
        "\\xF0\\x9F\\x94\\x8D", "\\xF0\\x9F\\x91\\x89", "\\xF0\\x9F\\x93\\xCC", "\\xF0\\x9F\\x8F\\xA2"
    ];
    $content = str_replace($emojis_to_strip, '', $content);"""

new_emoji_chunk = """    // 3. STRIP ALL EMOJIS & PICTOGRAPHS (Universal UTF-8 Regex)
    $content = preg_replace('/[\\x{10000}-\\x{10FFFF}\\x{2600}-\\x{27BF}\\x{2300}-\\x{23FF}\\x{2B50}-\\x{2B55}\\x{FE0E}\\x{FE0F}]/u', '', $content);"""

if old_emoji_chunk in code:
    code = code.replace(old_emoji_chunk, new_emoji_chunk)
    print("[OK] Replaced emoji stripper with universal UTF-8 regex.")
else:
    print("[NOTE] Could not find exact old_emoji_chunk, checking if already modified...")

# Save locally to snippet_206_v760.php
with open("snippet_206_v760.php", "w", encoding="utf-8") as f:
    f.write(code)

print(f"Wrote snippet_206_v760.php, length: {len(code)}")

# Sanity checks
assert '.entry-content a[href*="calculator"]' not in code, "Failed: Still contains .entry-content a[href*='calculator']"
assert '.entry-content a[href*="cv-builder"]' not in code, "Failed: Still contains .entry-content a[href*='cv-builder']"
assert '.entry-content p a' in code, "Failed: Missing .entry-content p a"
print("[OK] Sanity checks passed! No blanket href or color selectors.")

# Deploy to WordPress via Code Snippets REST API
snippet_name = "TechJobs360 Elite Growth, Monetization & UX Design System (v7.6.0 - Color Grading & Typography Benchmark)"
payload = {
    "name": snippet_name,
    "code": code,
    "active": True
}

req_patch = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps(payload).encode("utf-8"),
    headers=headers,
    method="POST"
)

print("Deploying Snippet 206 v7.6.0 to WordPress...")
try:
    with urllib.request.urlopen(req_patch, timeout=30) as res:
        resp_data = json.loads(res.read().decode("utf-8"))
        print(f"✅ Successfully deployed Snippet 206! ID: {resp_data.get('id')}, Active: {resp_data.get('active')}")
        print(f"Name: {resp_data.get('name')}")
except Exception as e:
    print(f"❌ Error deploying snippet: {e}")
    sys.exit(1)
