import requests
import re

with open('cat_software_eng_page.html', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

css_links = re.findall(r'<link[^>]+rel=[\"\']stylesheet[\"\'][^>]+href=[\"\']([^\"\']+)[\"\']', content)
for link in css_links:
    if 'jobscout' in link or 'theme' in link or 'style.min.css' in link or 'style.css' in link:
        print('Theme CSS link:', link)
        try:
            r = requests.get(link, timeout=5)
            # Find rules mentioning page-header or page-title or archive
            pattern = re.compile(r'([^{}]*(?:page-header|page-title|site-content|entry-header)[^{}]*\{[^{}]*\})', re.IGNORECASE)
            for m in pattern.findall(r.text)[:15]:
                print('--- Match in', link.split('/')[-1], '---')
                print(m.strip())
        except Exception as e:
            print('Error fetching:', e)
