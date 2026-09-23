import urllib.request
import re
import time
import sys

sys.stdout.reconfigure(encoding='utf-8')

url = f"https://www.techjobs360.com/category/remote-tech-jobs/?v={int(time.time())}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8")

print(f"Remote Jobs Category Page: {len(html)} bytes")

# Extract titles
titles = re.findall(r'<h[23][^>]*class=[\'"][^\'"]*entry-title[^\'"]*[\'"][^>]*>.*?<a[^>]*>(.*?)</a>', html, re.DOTALL)
print(f"Found {len(titles)} titles on page:")
for t in titles:
    clean = re.sub(r'<[^>]+>', '', t).strip()
    print(f"  • {clean}")

# Check for emojis in the whole rendered HTML
emoji_pattern = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\u2b50-\u2b55\ufe0e\ufe0f]", flags=re.UNICODE)
emojis_found = emoji_pattern.findall(html)
print(f"\nEmojis found on category page: {len(emojis_found)}")
if emojis_found:
    print(f"Sample emojis: {emojis_found[:10]}")
