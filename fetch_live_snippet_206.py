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
print('Snippet 206 status:', r.status_code)
if r.status_code == 200:
    data = r.json()
    code = data.get('code', '')
    print('Live Code length:', len(code))
    with open('snippet_206_live.php', 'w', encoding='utf-8') as f:
        f.write(code)
    print('Saved snippet_206_live.php')
