import requests

env = {}
with open('.env') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip('"\'')

wp_url = env.get('TECHJOBS_WP_URL', env.get('WP_URL'))
wp_user = env.get('TECHJOBS_WP_USERNAME', env.get('WP_USERNAME'))
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', env.get('WP_APP_PASSWORD'))

auth = (wp_user, wp_pass)

with open('snippet_206_v740.php', 'r', encoding='utf-8') as f:
    code = f.read()

old_ad_block = """        /* AdSense Auto-Ad Overlap Protection Shield */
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

new_ad_block = """        /* ============================================================
           AD PLACEMENT REFINEMENT & OVERLAP IMMUNITY ENGINE
           ============================================================ */
        /* Outer Ad Containers: Safe Margins, Stacking & Absolute Clearance */
        .google-auto-placed,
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
            width: 100% !important;
            max-width: 100% !important;
            overflow: visible !important;
            text-align: center !important;
        }

        /* Specific Ad Slot In-Content Styling */
        ins.adsbygoogle {
            display: block !important;
            margin: 0 auto !important;
            clear: both !important;
            max-width: 100% !important;
        }

        /* CRITICAL RESET: Neutralize inner Google iframe shift.
           NEVER apply margins or relative positioning to Google's internal iframes/hosts! */
        ins.adsbygoogle div[id^="aswift_"],
        ins.adsbygoogle iframe[id^="aswift_"],
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
            vertical-align: bottom !important;
        }

        /* Dedicated Curated Ad Slot Card */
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
        }

        /* Ensure Site Content & Acc-Content Boundaries Maintain Proper Flow */
        #acc-content,
        .site-content,
        #primary,
        .content-area {
            position: relative !important;
            clear: both !important;
        }"""

code_test = code.replace(old_ad_block, new_ad_block)

r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_test})
print('Upload test status:', r_up.status_code)

r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Activate test status:', r_act.status_code)
if r_act.status_code != 200:
    print('Activate response:', r_act.text)
else:
    print('SUCCESS! Active is now true.')
