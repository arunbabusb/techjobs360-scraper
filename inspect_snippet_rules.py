# Let's inspect the exact CSS rules in Snippet 206 v7.4.0 related to ads and headers
with open('snippet_206_current.php', 'r', encoding='utf-8') as f:
    php = f.read()

import re
css_match = re.search(r'<style id="tj360-human-design-system">(.*?)</style>', php, re.DOTALL)
if css_match:
    css = css_match.group(1)
    # Find all occurrences of ads, auto-placed, page-title, page-header, entry-title
    for selector in ['.google-auto-placed', 'ins.adsbygoogle', 'aswift', 'page-title', 'page-header', 'entry-title', 'entry-header', 'tj360-ad-slot']:
        print(f'=== Matches for: {selector} ===')
        for block in re.findall(rf'([^{{}}]*{re.escape(selector)}[^{{}}]*\{{[^{{}}]*\}})', css):
            print(block.strip())
            print('-'*40)
