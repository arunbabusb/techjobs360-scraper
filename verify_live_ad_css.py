import requests
import re
import time

url = f"https://www.techjobs360.com/category/software-engineering/?v={int(time.time())}"
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
print('HTTP Status:', r.status_code)
html = r.text

# Check if new CSS rules are present in the response
checks = [
    ("Title & Header Position Refinement Engine", "TITLE & HEADER POSITION REFINEMENT ENGINE" in html),
    ("Category Archive header margin-top: 38px", "margin-top: 38px !important;" in html),
    ("Page title margin-top: 18px", "margin-top: 18px !important;" in html),
    ("Ad Placement Refinement & Overlap Immunity Engine", "AD PLACEMENT REFINEMENT & OVERLAP IMMUNITY ENGINE" in html),
    ("Outer ad margin-bottom: 42px", "margin-bottom: 42px !important;" in html),
    ("Inner aswift iframe margin: 0 reset", "div[id^=\"aswift_\"]" in html and "margin: 0 !important;" in html),
    ("Old aswift 24px margin removed", "div[id^=\"aswift_\"],\n        iframe[id^=\"aswift_\"] {\n            clear: both !important;\n            margin: 24px" not in html)
]

print('\n--- VERIFICATION RESULTS ---')
all_passed = True
for name, passed in checks:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    if not passed:
        all_passed = False

if all_passed:
    print("\nALL VERIFICATIONS PASSED LIVE ON PRODUCTION!")
else:
    print("\nSome verifications failed!")
