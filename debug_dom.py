import urllib.request
import re

url = 'https://www.techjobs360.com/managercustomer-success-at-rubrik/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

body_tag = re.search(r'<body[^>]*>', html)
article_tag = re.search(r'<article[^>]*>', html)
entry_content = re.search(r'<div[^>]*class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>', html)

if body_tag: print('BODY:', body_tag.group(0))
if article_tag: print('ARTICLE:', article_tag.group(0))
if entry_content: print('ENTRY CONTENT:', entry_content.group(0))

# Check what CSS rules from tj360-human-design-system are loaded
css_match = re.search(r'<style id="tj360-human-design-system"[^>]*>(.*?)</style>', html, re.DOTALL)
if css_match:
    print("\n--- TJ360 HUMAN CSS PRESENT ---")
    print(css_match.group(1)[:2500])
else:
    print("\n--- TJ360 HUMAN CSS NOT FOUND IN PAGE ---")
