import requests
import time

url = f"https://www.techjobs360.com/category/software-engineering/?verify={int(time.time())}"
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}, timeout=15)
html = r.text

print(f"Status: {r.status_code}, HTML length: {len(html)}")

checks = [
    ("v7.5.0 Engine comment", "AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.5.0)" in html),
    ("Page-header margin-top: 40px", "margin-top: 40px !important;" in html),
    ("Page-title margin-top: 18px", "margin-top: 18px !important;" in html),
    ("Page-title z-index: 10", "z-index: 10 !important;" in html),
    ("Ad outer margin: 36px auto 42px", "margin: 36px auto 42px !important;" in html),
    ("Inner aswift margin: 0 reset", "div[id^=\"aswift_\"]" in html and "margin: 0 !important;" in html),
    ("Curated .tj360-ad-slot card style", ".tj360-ad-slot {" in html and "background: #f8fafc" in html),
]

print("\n--- PRODUCTION VERIFICATION ---")
all_ok = True
for name, passed in checks:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    if not passed:
        all_ok = False

if all_ok:
    print("\nALL v7.5.0 STYLES VERIFIED 100% LIVE ON PRODUCTION!")
else:
    print("\nSome checks failed to appear in HTML.")
