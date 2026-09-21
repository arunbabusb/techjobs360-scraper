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

with open('snippet_206_v750.php', 'r', encoding='utf-8') as f:
    code = f.read()

payload = {
    'name': 'TechJobs360 Elite Growth, Monetization & UX Design System (v7.5.0 - Ad Clearance & Title Position Engine)',
    'code': code,
    'active': True
}

print('Deploying Snippet 206 v7.5.0...')
r = requests.post(
    f'{wp_url}/wp-json/code-snippets/v1/snippets/206',
    auth=auth,
    json=payload,
    headers={'Content-Type': 'application/json'}
)
print('Status:', r.status_code)
if r.status_code in [200, 201]:
    res = r.json()
    print('Successfully deployed Snippet 206 v7.5.0!')
    print('ID:', res.get('id'), 'Name:', res.get('name'))
else:
    print('Error deploying snippet:', r.text[:500])
