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
r = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Activate status:', r.status_code)
print('Response:', r.text[:300])

r2 = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
print('Now active is:', r2.json().get('active'))
