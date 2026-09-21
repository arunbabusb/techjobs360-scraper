import os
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
r = requests.get(f'{wp_url}/wp-json/wp/v2/plugins', auth=auth)
print('Plugins status:', r.status_code)
if r.status_code == 200:
    for p in r.json():
        if any(x in p.get('plugin', '').lower() for x in ['ad', 'insert', 'banner', 'google', 'sense']):
            print(p.get('plugin'), p.get('status'), p.get('name'))
