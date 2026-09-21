import urllib.request
import re

url = 'https://www.techjobs360.com/managercustomer-success-at-rubrik/?nocache=15'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

# Find the button HTML
m = re.search(r'(<a[^>]*href=[^>]*rubrik\.com[^>]*>.*?</a>)', html, re.DOTALL)
if m:
    print("Found Rubrik Apply Button:")
    print(m.group(0).encode('ascii', 'replace').decode('ascii'))

# Check CSS in head
style_match = re.search(r'<style id="tj360-human-design-system"[^>]*>(.*?)</style>', html, re.DOTALL)
if style_match:
    css = style_match.group(1)
    # verify that our button rules exist
    print("\nCSS verification:")
    for rule in [
        '.entry-content a[style*="background"]',
        'color: #ffffff !important;',
        'text-decoration: none !important;',
        '.entry-content p a:not([style*="background"])',
        '#tj360-sub-form'
    ]:
        print(f"  * '{rule}' in CSS: {rule in css}")
