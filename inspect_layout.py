import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('sample_post_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Check layout containers
print("=== LAYOUT CONTAINERS ===")
matches = re.findall(r'<div[^>]*class=[\'"][^\'"]*(?:site-main|content-area|site-content|container|entry-content|primary)[^\'"]*[\'"][^>]*>', html)
for m in matches[:10]:
    print(m)

# Check if there is a sidebar on single post
has_sidebar = 'id="secondary"' in html or 'class="widget-area"' in html
print(f"\nHas Sidebar on single post: {has_sidebar}")

# Check theme stylesheet links
print("\n=== THEME CSS LINKS ===")
css_links = re.findall(r'<link[^>]*rel=[\'"]stylesheet[\'"][^>]*href=[\'"]([^\'"]*)[\'"][^>]*>', html)
for link in css_links:
    if 'theme' in link or 'jobscout' in link or 'style' in link:
        print(link)
