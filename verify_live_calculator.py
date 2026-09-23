import urllib.request
import re

url = 'https://www.techjobs360.com/in-hand-salary-calculator/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0.0.0'})
with urllib.request.urlopen(req) as res:
    html = res.read().decode('utf-8')

print('Live status:', res.status, 'HTML len:', len(html))
print('Has engine id:', 'tj360-core-calculator-engine' in html)

matches = re.findall(r'<script id="tj360-core-calculator-engine"[^>]*>(.*?)</script>', html, re.DOTALL)
print('Engine script occurrences:', len(matches))
for i, js in enumerate(matches):
    print(f'Occurrence {i} len:', len(js))
    print(f'Occurrence {i} has <p>:', '<p>' in js)
    print(f'Occurrence {i} has </p>:', '</p>' in js)
    with open(f'live_engine_{i}.js', 'w', encoding='utf-8') as f:
        f.write(js)

with open('live_rendered_calc.html', 'w', encoding='utf-8') as f:
    f.write(html)
