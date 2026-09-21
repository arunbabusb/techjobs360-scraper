import requests
import re

url = 'https://www.techjobs360.com/salesforce-developer-at-pure-storage/'
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
print('Single post status:', r.status_code)
html = r.text

with open('single_post_sample.html', 'w', encoding='utf-8') as f:
    f.write(html)

# Look at entry-header and entry-title
idx = html.find('entry-title')
if idx != -1:
    print('--- Single post entry-title surroundings ---')
    print(html[max(0, idx-300):min(len(html), idx+600)])
