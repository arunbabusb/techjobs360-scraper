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

# Let's inspect snippet_206_v740.php around H1 and Ad
print("Has old_ad_block:", """        /* AdSense Auto-Ad Overlap Protection Shield */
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
        }""" in code)
