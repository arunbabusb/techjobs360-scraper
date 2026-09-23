import urllib.request
import re
import time
import sys

sys.stdout.reconfigure(encoding='utf-8')

url = f"https://www.techjobs360.com/staff-software-development-engineer-browser-extension-react/?v_check={int(time.time())}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8")

print(f"Fetched live HTML: {len(html)} bytes")

# 1. Verify CSS in live page
css_pos = html.find('tj360-human-design-system')
if css_pos != -1:
    css_block = html[css_pos:css_pos+25000]
    print("[CSS] Found 'tj360-human-design-system' stylesheet!")
    print("  Version v7.6.0 present:", "v7.6.0" in css_block)
    print("  Has '.entry-content a[href*=\"calculator\"]':", '.entry-content a[href*="calculator"]' in css_block)
    print("  Has '.entry-content a[href*=\"cv-builder\"]':", '.entry-content a[href*="cv-builder"]' in css_block)
    print("  Has strict '.entry-content p a':", '.entry-content p a' in css_block)
    print("  Has 'text-decoration-color: #93c5fd':", 'text-decoration-color: #93c5fd' in css_block)
else:
    print("[CSS] Could not locate 'tj360-human-design-system' in response.")

# 2. Check all relevant links
print("\n[LINKS] Checking occurrences of calculator & resume links:")
for m in re.finditer(r'<a\b([^>]*)>(.*?)</a>', html, re.DOTALL | re.IGNORECASE):
    link_text = re.sub(r'<[^>]+>', '', m.group(2)).strip()
    attrs = m.group(1).strip()
    if any(k in link_text.lower() for k in ["salary calculator", "in-hand", "resume"]):
        print(f"  TEXT: '{link_text}'")
        print(f"    ATTRS: {attrs}")
