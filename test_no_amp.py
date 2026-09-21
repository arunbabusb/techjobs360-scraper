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
    base_code = f.read()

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

# Exact same as combined_shield, but NO ampersands in comments
combined_shield_no_amp = """        /* Ad Overlap Defense and Title Clearance Engine */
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

        /* Neutralize inner iframe overflow */
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
        }

        /* Title and Header Clearance Shield */
        .site-content header.page-header,
        header.page-header,
        header.entry-header {
            clear: both !important;
            display: block !important;
            margin-top: 38px !important;
            margin-bottom: 26px !important;
            padding-top: 14px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        .page-title,
        .site-content header.page-header .page-title,
        h1.entry-title,
        .single-post h1.entry-title {
            clear: both !important;
            display: block !important;
            margin-top: 18px !important;
            margin-bottom: 18px !important;
            position: relative !important;
            z-index: 10 !important;
            line-height: 1.32 !important;
        }"""

code_test = base_code.replace(old_ad_block, combined_shield_no_amp)

r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_test})
print('Upload status:', r_up.status_code)
r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Activate status:', r_act.status_code)
if r_act.status_code == 200:
    print('SUCCESS! Active is now true!')
    r_chk = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
    print('Active is:', r_chk.json().get('active'))
else:
    print('Failed:', r_act.text)
