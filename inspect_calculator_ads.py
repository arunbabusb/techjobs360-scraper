import re

with open('live_calculator_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

print("File size:", len(html))

# 1. Search for all scripts and ad-related code
scripts = re.findall(r'<script[^>]*>.*?</script>', html, re.DOTALL)
print(f"Total scripts: {len(scripts)}")
for idx, s in enumerate(scripts):
    if any(k in s.lower() for k in ['adsbygoogle', 'google-auto-placed', 'ad_client', 'adinserter', 'calc', 'salary']):
        print(f"\n--- Script {idx} ({len(s)} bytes) ---")
        print(s[:300] + ("..." if len(s) > 300 else ""))

# 2. Check for Ad Inserter or any injected blocks
blocks = re.findall(r'<div[^>]*class=[\'"][^\'"]*(?:code-block|ad|ads|banner)[^\'"]*[\'"][^>]*>.*?(?:</div>|$)', html, re.DOTALL | re.IGNORECASE)
print(f"\nTotal potential ad blocks found: {len(blocks)}")
for b in blocks[:10]:
    print("\nAd Block:", b[:200])

# 3. Check what is in .entry-content
entry_content_match = re.search(r'<div class="entry-content"[^>]*>(.*?)</div>\s*<!-- \.entry-content -->', html, re.DOTALL)
if not entry_content_match:
    entry_content_match = re.search(r'<div class="entry-content"[^>]*>(.*?)(?:</article>|</main>)', html, re.DOTALL)

if entry_content_match:
    content = entry_content_match.group(1)
    print(f"\nEntry content length: {len(content)}")
    # Find any ad or iframe or ins in entry-content
    ads_in_content = re.findall(r'(<(?:ins|div|iframe)[^>]*(?:adsbygoogle|ad-|ad_|code-block)[^>]*>.*?</(?:ins|div|iframe)>)', content, re.DOTALL | re.IGNORECASE)
    print(f"Ads in entry-content: {len(ads_in_content)}")
    for a in ads_in_content:
        print("Ad inside content:", a[:200])
else:
    print("\nCould not locate entry-content")

# 4. Check CSS styles for ads in the page
ad_css_matches = re.findall(r'([^{}]*(?:adsbygoogle|google-auto-placed|code-block|tj360-ad)[^{}]*\{[^{}]*\})', html, re.IGNORECASE)
print(f"\nAd CSS rules found: {len(ad_css_matches)}")
for c in ad_css_matches:
    print("CSS:", c.strip())
