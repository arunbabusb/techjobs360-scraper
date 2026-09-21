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

# Test 1: Just change margin from 24px to 0 for inner iframes
test1_ad_block = """        /* AdSense Auto-Ad Overlap Protection Shield */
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
        }"""

code_test1 = base_code.replace(old_ad_block, test1_ad_block)

r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_test1})
r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Test 1 activate status:', r_act.status_code)
if r_act.status_code != 200:
    print('Test 1 error:', r_act.text)
else:
    print('Test 1 passed!')
