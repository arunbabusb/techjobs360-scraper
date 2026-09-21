with open('single_post_sample.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

# Search for <h1 class="entry-title">
import re
m = re.search(r'(<header[^>]*class=[\"\'][^\"\']*entry-header.*?)(?=<div class=[\"\']entry-content)', html, re.DOTALL)
if m:
    print('Found entry-header block:')
    print(m.group(1)[:1500])
else:
    # Find h1 in body
    for m in re.finditer(r'<h1[^>]*>.*?</h1>', html, re.DOTALL):
        print('Found H1:', m.group(0))
