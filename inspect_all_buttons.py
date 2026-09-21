import urllib.request
import re

urls = [
    'https://www.techjobs360.com/managercustomer-success-at-rubrik/',
    'https://www.techjobs360.com/salesforce-developer-at-pure-storage/'
]

for u in urls:
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    
    print(f"\n======================================")
    print(f"URL: {u}")
    print("======================================")
    
    # Find all <a> tags that look like buttons or have style with background
    btn_matches = re.findall(r'(<a[^>]*style=["\'][^"\']*background[^"\']*["\'][^>]*>.*?</a>)', html, re.DOTALL)
    print(f"Found {len(btn_matches)} <a> tags with inline background:")
    for b in btn_matches:
        # print opening tag and inner text
        clean = re.sub(r'\s+', ' ', b)[:250]
        print("  *", clean)
    
    # Check for any button tags
    btn_tags = re.findall(r'(<button[^>]*>.*?</button>)', html, re.DOTALL)
    print(f"Found {len(btn_tags)} <button> tags:")
    for bt in btn_tags:
        clean = re.sub(r'\s+', ' ', bt)[:250]
        print("  #", clean)
