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

# Test: add only header.page-header
test_css = """        /* AdSense Auto-Ad Overlap Protection Shield */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        .tj360-ad-slot,
        .code-block {
            clear: both !important;
            margin: 36px auto 42px !important;
            position: relative !important;
            z-index: 2 !important;
            max-width: 100% !important;
        }
        div[id^="aswift_"],
        iframe[id^="aswift_"] {
            margin: 0 !important;
            padding: 0 !important;
        }
        header.page-header {
            clear: both !important;
            margin-top: 40px !important;
            padding-top: 14px !important;
        }"""

code_test = base_code.replace(old_ad_block, test_css)
r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_test})
r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Header test activate status:', r_act.status_code)
if r_act.status_code == 200:
    print('Header test PASSED!')
else:
    print('Header test FAILED:', r_act.text)
