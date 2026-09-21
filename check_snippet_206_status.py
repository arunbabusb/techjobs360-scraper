import requests

env = {}
with open('.env') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"\'')

wp_url = env.get('TECHJOBS_WP_URL', env.get('WP_URL'))
wp_user = env.get('TECHJOBS_WP_USERNAME', env.get('WP_USERNAME'))
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', env.get('WP_APP_PASSWORD'))

auth = (wp_user, wp_pass)
r = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
data = r.json()
print('ID:', data.get('id'), 'Active:', data.get('active'), 'Name:', data.get('name'))
if not data.get('active'):
    print('Warning: Snippet 206 is NOT active! Activating it now...')
    r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'active': True})
    print('Activation status:', r_act.status_code)
