import requests
import json
import re
import time

# 1. Read credentials from .env
env = {}
with open('.env', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip('"\'')

wp_url = env.get('TECHJOBS_WP_URL', env.get('WP_URL')).rstrip('/')
wp_user = env.get('TECHJOBS_WP_USERNAME', env.get('WP_USERNAME'))
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', env.get('WP_APP_PASSWORD'))

auth = (wp_user, wp_pass)

# 2. Fetch current active snippet 206
r = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
snippet_data = r.json()
code = snippet_data.get('code', '')
print(f"Fetched Snippet 206 (Length: {len(code)} chars, Active: {snippet_data.get('active')})")

# 3. Update version in header
code = re.sub(r'Version:\s*7\.[0-9]+\.[0-9]+', 'Version: 7.5.0', code)

# 4. Prepare comprehensive Ad & Title Shield block
target_ad_regex = re.compile(
    r'/\*\s*AdSense Auto-Ad Overlap Protection Shield\s*\*/.*?\.page-header\s*\{[^}]+\}',
    re.DOTALL
)

complete_shield_css = """/* ============================================================
           AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.5.0)
           ============================================================ */
        /* Outer Ad Containers: Safe Margins, Stacking and Absolute Clearance */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        .tj360-ad-slot,
        .code-block {
            clear: both !important;
            display: block !important;
            margin-top: 36px !important;
            margin-bottom: 42px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            position: relative !important;
            z-index: 2 !important;
            max-width: 100% !important;
            text-align: center !important;
        }

        /* CRITICAL RESET: Neutralize inner Google iframe shift.
           NEVER apply margins or relative positioning to Google internal iframes/hosts! */
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
        }

        /* Category Archive and Taxonomy Page Header Container */
        .site-content header.page-header,
        header.page-header {
            clear: both !important;
            display: block !important;
            margin-top: 40px !important;
            margin-bottom: 26px !important;
            padding-top: 14px !important;
            position: relative !important;
            z-index: 10 !important;
            text-align: center !important;
        }

        /* Category Archive Title */
        .page-title,
        .site-content header.page-header .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(26px, 4vw, 36px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 18px !important;
            margin-bottom: 16px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* Single Post and Job Listing Entry Header */
        header.entry-header,
        .single .site-main article header.entry-header,
        .single-post header.entry-header,
        .single-job_listing header.entry-header {
            clear: both !important;
            display: block !important;
            margin-top: 30px !important;
            margin-bottom: 24px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* H1 Title on Single Posts and Pages */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .single-job_listing h1.entry-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 14px !important;
            margin-bottom: 1.25rem !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* Curated Internal Ad Slot Card */
        .tj360-ad-slot {
            background: #f8fafc !important;
            border: 1px dashed #cbd5e1 !important;
            border-radius: 12px !important;
            padding: 18px 16px 14px !important;
            box-sizing: border-box !important;
        }

        .tj360-ad-label {
            display: block !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.08em !important;
            text-transform: uppercase !important;
            color: #94a3b8 !important;
            margin-bottom: 12px !important;
            line-height: 1 !important;
            text-align: center !important;
        }"""

if target_ad_regex.search(code):
    code = target_ad_regex.sub(complete_shield_css, code)
    print("Found and replaced old ad block with Complete Shield CSS!")
else:
    print("Warning: regex didn't match, checking direct string replace...")
    idx = code.find('AdSense Auto-Ad Overlap Protection Shield')
    if idx != -1:
        # Find end of .page-header
        idx_end = code.find('}', code.find('.page-header', idx)) + 1
        code = code[:idx-10] + complete_shield_css + code[idx_end:]
        print("Replaced via index matching!")

# 5. Save locally
with open('snippet_206_v750_final.php', 'w', encoding='utf-8') as f:
    f.write(code)
print(f"Saved snippet_206_v750_final.php ({len(code)} chars)")

# 6. Deploy to WordPress
payload = {
    'name': 'TechJobs360 Elite Growth, Monetization & UX Design System (v7.5.0 - Ad Clearance & Title Position Engine)',
    'code': code
}
r_deploy = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json=payload)
print(f"Deployment HTTP Status: {r_deploy.status_code}")

# Verify active status
r_status = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
print(f"Verified Active: {r_status.json().get('active')}")

# 7. Purge Cache
print("\nPurging LiteSpeed cache...")
try:
    requests.get(f'{wp_url}/?LSCWP_CTRL=PURGE_ALL', headers={'X-LiteSpeed-Purge': '*'}, timeout=10)
    print("Cache Purge request sent successfully!")
except Exception as e:
    print(f"Cache purge error: {e}")
