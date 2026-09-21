import urllib.request

url = 'https://www.techjobs360.com/salesforce-developer-at-pure-storage/?nocache=4'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

idx = html.find('Interested in this opportunity')
if idx != -1:
    print(html[idx-50:idx+900].encode('ascii', 'replace').decode('ascii'))
