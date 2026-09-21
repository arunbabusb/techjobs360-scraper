import urllib.request
import re

url = 'https://www.techjobs360.com/salesforce-developer-at-pure-storage/?nocache=3'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

print('--- CHECKING ALERT CARD IN HTML ---')
idx = html.find('Get Notified for Similar Openings')
if idx != -1:
    print(html[idx-100:idx+600].encode('ascii', 'replace').decode('ascii'))

print('\n--- CHECKING ALL A TAGS WITH INLINE BACKGROUND ---')
for m in re.finditer(r'<a[^>]*style=["\'][^"\']*background[^"\']*["\'][^>]*>(.*?)</a>', html, re.DOTALL):
    print(m.group(0).encode('ascii', 'replace').decode('ascii'))
    print('---')
