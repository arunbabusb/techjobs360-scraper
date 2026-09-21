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
r = requests.get(f'{wp_url}/wp-json/code-snippets/v1', auth=auth)
if r.status_code == 200:
    data = r.json()
    print('Routes:', list(data.get('routes', {}).keys()))
    for route, details in data.get('routes', {}).items():
        if '206' in route or 'snippets/(?P' in route:
            print(route, [ep.get('methods') for ep in details.get('endpoints', [])])
