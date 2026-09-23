import urllib.request
import json

env = {}
with open('.env', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip('"\'')

key = env.get('WEBPUSHR_KEY', '')
token = env.get('WEBPUSHR_AUTH_TOKEN', '')

headers = {
    'webpushrKey': key,
    'webpushrAuthToken': token,
    'Content-Type': 'application/json'
}

test_payload = {
    'title': 'Test TechJobs360',
    'message': 'Testing push notification endpoint',
    'target_url': 'https://www.techjobs360.com/'
}

for ep in ['https://api.webpushr.com/v1/notification/send/all', 'https://api.webpushr.com/v1/notification/send/segment']:
    print('Testing endpoint:', ep)
    payload = dict(test_payload)
    if 'segment' in ep:
        payload['segment'] = ['683998']
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(ep, data=data, headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req) as resp:
            print('Status:', resp.status)
            print('Response:', resp.read().decode())
    except urllib.error.HTTPError as he:
        print('HTTP Error:', he.code, he.read().decode())
    except Exception as e:
        print('Error:', e)
