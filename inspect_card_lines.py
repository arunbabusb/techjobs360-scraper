import urllib.request
import re

url = 'https://www.techjobs360.com/managercustomer-success-at-rubrik/?nocache=25'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

body_start = html.find('<body')
m = re.search(r'Overview.*?Key Specifications.*?</a>', html[body_start:], re.DOTALL | re.IGNORECASE)
if m:
    card_html = m.group(0)
    print("Found Card HTML:")
    for line in card_html.splitlines():
        if line.strip():
            print(" ", repr(line.strip()))
