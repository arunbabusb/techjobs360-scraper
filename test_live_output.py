import requests
import time

url = f'https://www.techjobs360.com/category/software-engineering/?t={int(time.time())}'
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
html = r.text
print('Length:', len(html))
print('Has margin: 36px auto 42px:', 'margin: 36px auto 42px' in html)
print('Has margin: 0 !important; for aswift:', 'margin: 0 !important;' in html)
print('Has .page-header margin-top: 40px:', 'margin-top: 40px !important;' in html)

# Let's print the actual style block from HTML
idx = html.find('AdSense Auto-Ad Overlap Protection Shield')
if idx != -1:
    print('\n--- Live Style in Page ---')
    print(html[idx:idx+400])
else:
    print('\nAdSense Auto-Ad Overlap Protection Shield not found!')
