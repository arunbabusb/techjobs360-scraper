import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

req = urllib.request.Request("https://www.techjobs360.com/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    html = res.read().decode("utf-8", errors="ignore")
    matches = re.findall(r'https?://[^\s"\'<>]*discover-hero-pure-storage[^\s"\'<>]*', html)
    print("Pure Storage matches:", matches[:3])
    if matches:
        urllib.request.urlretrieve(matches[0], "live_purestorage_hero_thumb.jpg")
        print("Downloaded:", matches[0])
