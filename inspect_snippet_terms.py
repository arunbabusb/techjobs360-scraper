with open('snippet_206_current.php', 'r', encoding='utf-8') as f:
    php = f.read()

import re
styles = re.findall(r'<style[^>]*>(.*?)</style>', php, re.DOTALL)
css = styles[0]

for term in ['adsbygoogle', 'google-auto-placed', 'aswift', 'page-title', 'page-header', 'entry-title', 'entry-header', 'tj360-ad-slot']:
    print(f'=== Matches for: {term} ===')
    for line in css.split('\n'):
        if term in line:
            print('  ', line)
