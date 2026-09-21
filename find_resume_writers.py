import urllib.request
import re

url = 'https://www.techjobs360.com/salesforce-developer-at-pure-storage/?nocache=3'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

idx = html.find('Hire Resume Writers')
if idx != -1:
    print("Found 'Hire Resume Writers':")
    print(html[idx-100:idx+200])
else:
    print("'Hire Resume Writers' not found")
