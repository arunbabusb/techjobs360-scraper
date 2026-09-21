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

# Restore snippet 206 with code_740 first
with open('snippet_206_v740.php', 'r', encoding='utf-8') as f:
    code = f.read()

# Let's test a very simple H1 modification:
# change font-family to var(--tj-font-heading) and margin-top: 20px
simple_h1 = """        /* H1 Title */
        .site-content header.page-header,
        header.page-header {
            clear: both !important;
            margin-top: 36px !important;
            margin-bottom: 24px !important;
            position: relative !important;
            z-index: 10 !important;
        }
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            margin-top: 16px !important;
            margin-bottom: 1.25rem !important;
            position: relative !important;
            z-index: 10 !important;
        }"""

old_h1_rule = """        /* H1 Title */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .page-title {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.025em !important;
            margin-bottom: 1.25rem !important;
        }"""

code_mod = code.replace(old_h1_rule, simple_h1)

r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_mod})
r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Simple H1 activate status:', r_act.status_code)
if r_act.status_code == 200:
    print('Simple H1 passed!')
else:
    print('Simple H1 failed:', r_act.text)
