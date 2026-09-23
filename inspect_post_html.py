import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open('sample_post_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Find entry-content
idx = html.find('class="entry-content')
if idx == -1:
    idx = html.find("class='entry-content")

if idx != -1:
    content = html[idx:idx+25000]
else:
    content = html[:25000]

print("=== FOUND LINKS IN ENTRY-CONTENT ===")
for m in re.finditer(r'<a\b([^>]*)>(.*?)</a>', content, re.DOTALL | re.IGNORECASE):
    attrs = m.group(1)
    text = re.sub(r'<[^>]+>', '', m.group(2)).strip()
    print(f"TEXT: {text[:50]}")
    print(f"  ATTRS: {attrs.strip()}")
    print("-" * 40)

print("\n=== STYLES / COLORS IN CONTENT ===")
for m in re.finditer(r'style="([^"]*)"', content, re.IGNORECASE):
    style = m.group(1)
    if any(k in style for k in ['color', 'background', 'font']):
        print(f"STYLE: {style}")
