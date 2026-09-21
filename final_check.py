import urllib.request
import re

urls = [
    'https://www.techjobs360.com/managercustomer-success-at-rubrik/?nocache=50',
    'https://www.techjobs360.com/salesforce-developer-at-pure-storage/?nocache=50'
]

for u in urls:
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    
    print(f"\n==============================================")
    print(f"URL: {u.split('?')[0]}")
    print(f"==============================================")
    
    # Check for leaked text
    if "Subscribed! You will receive new hiring updates.'][;" in html:
        print("CRITICAL: Leaked text still present!")
    else:
        print("PASS: No leaked alert text.")
    
    # Check alert card
    if 'id="tj360-sub-form"' in html and 'id="tj360-sub-success"' in html:
        print("PASS: Clean Alert Form present.")
    else:
        print("FAIL: Alert Form not updated.")
        
    # Check button rules in CSS
    if '.entry-content a[style*="background"]' in html and 'color: #ffffff !important;' in html:
        print("PASS: Button white text rule active.")
    else:
        print("FAIL: Button rule missing.")
        
    # Check if text link rule excludes background styles
    if '.entry-content p a:not([style*="background"])' in html:
        print("PASS: Safe text links rule active.")
    else:
        print("FAIL: Text links rule not safe.")
