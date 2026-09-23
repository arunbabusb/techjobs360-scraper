import urllib.request
import re
import json
import base64
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')

url = 'https://www.techjobs360.com/in-hand-salary-calculator/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36'})

with urllib.request.urlopen(req, timeout=20) as res:
    html = res.read().decode('utf-8')

print(f"Status: {res.status}, Length: {len(html)}")

# Check ad slots
ad_slots = re.findall(r'<div class="tj360-calc-ad-slot[^"]*"', html)
print(f"Ad slots found in live HTML: {len(ad_slots)}")
for slot in ad_slots:
    print(" ", slot)

# Check ad CSS rules
css_rules = [
    "display: flex !important",
    "align-items: center !important",
    ".tj360-calculator-root .tj360-calc-grid > .google-auto-placed",
    "margin-left: auto !important",
    "tj360-calc-ad-slot"
]
print("\nChecking CSS Rules:")
for rule in css_rules:
    print(f"  Has '{rule}': {rule in html}")

# Check Script Engine
print("\nChecking Script Engine:")
print(f"  Has 'tj360-core-calculator-engine': {'tj360-core-calculator-engine' in html}")

# Find all scripts
m_b64 = re.search(r'id="tj360-core-calculator-engine"[^>]*src="data:text/javascript;base64,([^"]+)"', html)
if m_b64:
    js = base64.b64decode(m_b64.group(1)).decode('utf-8')
    print("  Engine is loaded via data:text/javascript base64")
else:
    m_raw = re.search(r'<script id="tj360-core-calculator-engine"[^>]*>(.*?)</script>', html, re.DOTALL)
    if m_raw:
        js = m_raw.group(1)
        print("  Engine is loaded raw in script tag")
    else:
        js = ""
        print("  [ERROR] Engine NOT found!")

if js:
    print(f"  JS length: {len(js)}")
    print(f"  Has <p>: {'<p>' in js}")
    print(f"  Has </p>: {'</p>' in js}")
    print(f"  Has &#038;: {'&#038;' in js}")
    print(f"  Has window.tjCalc: {'window.tjCalc' in js}")
    print(f"  Has window.tjSyncSlider: {'window.tjSyncSlider' in js}")
    print(f"  Has window.tjComputePayroll: {'window.tjComputePayroll' in js}")
    
    with open("live_tested_engine.js", "w", encoding="utf-8") as f:
        f.write(js)
    
    # Test syntax with node --check
    p = subprocess.run(["node", "--check", "live_tested_engine.js"], capture_output=True, text=True)
    print(f"  Node syntax check exit code: {p.returncode}")
    if p.returncode != 0:
        print("  Node stderr:", p.stderr)
    else:
        print("  ✅ ZERO SYNTAX ERRORS in Node.js validation!")

    # Test math with node evaluation
    node_eval_code = js + """
    var p12 = window.tjComputePayroll(1200000);
    console.log('12 LPA In-Hand/mo:', Math.round(p12.monthlyInHand), 'Annual In-Hand:', Math.round(p12.annualInHand), 'Tax/yr:', Math.round(p12.activeTax));
    var p775 = window.tjComputePayroll(775000);
    console.log('7.75 LPA In-Hand/mo:', Math.round(p775.monthlyInHand), 'Annual In-Hand:', Math.round(p775.annualInHand), 'Tax/yr:', Math.round(p775.activeTax));
    var p50 = window.tjComputePayroll(5000000);
    console.log('50 LPA In-Hand/mo:', Math.round(p50.monthlyInHand), 'Annual In-Hand:', Math.round(p50.annualInHand), 'Tax/yr:', Math.round(p50.activeTax));
    """
    with open("live_eval_test.js", "w", encoding="utf-8") as f:
        f.write(node_eval_code)
    
    p2 = subprocess.run(["node", "live_eval_test.js"], capture_output=True, text=True)
    print("\nCalculations Output:")
    print(p2.stdout)
    if p2.stderr:
        print("Calculations Stderr:", p2.stderr)
