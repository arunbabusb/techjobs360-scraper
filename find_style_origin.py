import requests

with open('cat_software_eng_page.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

import re
styles = re.findall(r'<style[^>]*>(.*?)</style>', html, re.DOTALL)
print('Total styles in cat_software_eng_page.html:', len(styles))
for i, s in enumerate(styles):
    if 'aswift' in s or 'adsbygoogle' in s:
        print(f'Style block {i+1} has ad rules! Length: {len(s)}')
        # Find where this style block is in the html
        idx = html.find(s[:80])
        print('Preceding 200 chars in HTML:')
        print(html[max(0, idx-200):idx])
