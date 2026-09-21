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

url = 'https://api.webpushr.com/v1/notification/send/all'
headers = {
    'webpushrKey': key,
    'webpushrAuthToken': token,
    'Content-Type': 'application/json'
}

req = urllib.request.Request(url, data=b'{}', headers=headers, method='POST')
try:
    with urllib.request.urlopen(req) as resp:
        print('Status:', resp.status, resp.read().decode())
except urllib.error.HTTPError as he:
    print('HTTP Code:', he.code)
    print('Response:', he.read().decode())
except Exception as e:
    print('Error:', e)
