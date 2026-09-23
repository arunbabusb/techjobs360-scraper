import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

slugs = ['in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator']

for slug in slugs:
    url = f'https://www.techjobs360.com/{slug}/'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0.0.0'})
    with urllib.request.urlopen(req, timeout=15) as res:
        html = res.read().decode('utf-8')
    ad_slots = re.findall(r'<div class="tj360-calc-ad-slot[^>]*>', html)
    has_engine = 'tj360-core-calculator-engine' in html
    has_p_in_js = bool(re.search(r'<script[^>]*id="tj360-core-calculator-engine"[^>]*>.*?<p>.*?</script>', html, re.DOTALL))
    print(f"Page /{slug}/ | Status: {res.status} | HTML Len: {len(html)} | Ad Slots: {len(ad_slots)} | Engine Present: {has_engine} | <p> in Script: {has_p_in_js}")
