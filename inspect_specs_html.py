import urllib.request
import re

url = 'https://www.techjobs360.com/managercustomer-success-at-rubrik/?nocache=20'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

body_start = html.find('<body')
m = re.search(r'SPECIFICATIONS', html[body_start:], re.IGNORECASE)
if m:
    idx = body_start + m.start()
    print("Found in body at", idx)
    print(html[idx-100:idx+1500].encode('ascii', 'replace').decode('ascii'))
else:
    print("Not found in body")
