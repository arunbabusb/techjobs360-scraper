import urllib.request
import re

urls = [
    'https://www.techjobs360.com/managercustomer-success-at-rubrik/?nocache=10',
    'https://www.techjobs360.com/salesforce-developer-at-pure-storage/?nocache=10'
]

for url in urls:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    
    print(f"\n======================================")
    print(f"URL: {url.split('?')[0]}")
    print("======================================")
    
    # 1. Check if broken text 'Subscribed! You will receive' is leaked in HTML
    has_leaked_text = "Subscribed! You will receive new hiring updates.'][;" in html or "Subscribed! You will receive new hiring updates.</span>\'});" in html
    print(f"Leaked Text Bug Present: {has_leaked_text} (should be False)")
    
    # 2. Check if clean alert form is present
    has_clean_alert = 'id="tj360-sub-form"' in html and 'id="tj360-sub-success"' in html
    print(f"Clean Alert Form with Handler: {has_clean_alert} (should be True)")
    
    # 3. Check CSS rules in head for button text color protection
    has_btn_override = '.entry-content a[style*="background"]' in html and 'color: #ffffff !important;' in html
    print(f"Button White Text Override Present: {has_btn_override} (should be True)")
    
    # 4. Check that content link rule doesn't match buttons with backgrounds
    has_safe_links = '.entry-content p a:not([style*="background"])' in html
    print(f"Safe Content Links Rule Present: {has_safe_links} (should be True)")
    
    # 5. Check if alert card markup is clean
    m = re.search(r'<div class="tj360-alert-card">.*?</div>\s*</div>', html, re.DOTALL)
    if m:
        clean_alert = m.group(0).encode('ascii', 'replace').decode('ascii')
        print("\nAlert Card Markup:")
        print(clean_alert)
