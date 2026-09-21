import urllib.request
import re

urls = [
    "https://www.techjobs360.com/?s=coinbase",
    "https://www.techjobs360.com/staff-software-engineer-security-platform-at-coinbase/",
    "https://www.techjobs360.com/"
]

headers = {"User-Agent": "Mozilla/5.0"}
for u in urls:
    try:
        req = urllib.request.Request(u, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as res:
            html_text = res.read().decode("utf-8", errors="ignore")
            discover_matches = re.findall(r'https?://[^\s"\'<>]*(?:discover-brand|benchmarked)[^\s"\'<>]*', html_text)
            print(f"URL: {u}")
            unique_matches = list(set(discover_matches))
            print(f"  Count: {len(discover_matches)}")
            for m in unique_matches[:5]:
                print(f"   -> {m}")
    except Exception as e:
        print(f"URL: {u} -> {e}")
