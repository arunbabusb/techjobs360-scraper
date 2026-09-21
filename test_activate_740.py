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

# Let's see what snippet 206 has right now on the server
r = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
data = r.json()
print('Current on server name:', data.get('name'))
print('Current on server active:', data.get('active'))

# Try to put snippet_206_v740.php (which was active and working)
with open('snippet_206_v740.php', 'r', encoding='utf-8') as f:
    code_740 = f.read()

r_up = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json={'code': code_740})
print('Upload 740 status:', r_up.status_code)

r_act = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206/activate', auth=auth)
print('Activate 740 status:', r_act.status_code)
print('Response:', r_act.text[:300])

r_chk = requests.get(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth)
print('After 740 active is:', r_chk.json().get('active'))
