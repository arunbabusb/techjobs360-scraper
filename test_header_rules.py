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

# Fetch current active snippet 206
r = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
code = r.json().get('code', '')

# Test adding page-header and page-title styles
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

new_h1_rule = """        /* Category Archive / Taxonomy Page Header */
        .site-content > header.page-header,
        header.page-header {
            clear: both !important;
            display: block !important;
            margin-top: 40px !important;
            margin-bottom: 28px !important;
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

        /* Single Post / Single Job Listing Entry Header */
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

        /* H1 Title on Single Posts & Pages */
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
        }"""

code_test2 = code.replace(old_h1_rule, new_h1_rule)
r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_test2})
r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Test 2 (Header & Title) activate status:', r_act.status_code)
if r_act.status_code == 200:
    print('Test 2 passed!')
else:
    print('Test 2 failed:', r_act.text)
