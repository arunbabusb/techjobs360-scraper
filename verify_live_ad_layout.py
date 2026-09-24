import urllib.request
import re
import time

url = f"https://www.techjobs360.com/job/software-engineer-business-systems-mindtickle/?cache_bust={int(time.time())}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0.0.0 Safari/537.36"})

try:
    with urllib.request.urlopen(req, timeout=20) as res:
        html = res.read().decode("utf-8")
        
    print(f"URL: {url}")
    print(f"Status Code: 200, HTML Length: {len(html)}")
    
    # 1. Check CSS Ad Immunity Shield in Head
    has_css_immunity = ".tj-facts .google-auto-placed" in html
    has_grid_rule = "dl.tj-facts > :not(.tj-fact)" in html
    has_masthead_rule = "#masthead," in html and "z-index: 999999" in html
    print(f"1. CSS Ad Immunity in Head: {has_css_immunity}")
    print(f"   CSS Grid Rule: {has_grid_rule}")
    print(f"   Masthead Z-Index: {has_masthead_rule}")
    
    # 2. Check google-anno-skip on <dl class="tj-facts">
    has_facts_skip = 'class="tj-facts google-anno-skip"' in html or "tj-facts google-anno-skip" in html
    print(f"2. <dl class='tj-facts'> has google-anno-skip: {has_facts_skip}")
    
    # Check div.tj-fact has google-anno-skip
    fact_matches = re.findall(r'<div class="tj-fact[^"]*"', html)
    print(f"   Found {len(fact_matches)} fact divs. Sample: {fact_matches[:2]}")
    
    # 3. Check Ad Slots
    has_leaderboard = "tj360-ad-slot-leaderboard" in html
    has_incontent = "tj360-ad-slot-incontent" in html
    has_footer = "tj360-ad-slot-footer" in html
    print(f"3. Curated Standard Ad Slots:")
    print(f"   Leaderboard Ad: {has_leaderboard}")
    print(f"   In-Content Ad:  {has_incontent}")
    print(f"   Footer Ad:      {has_footer}")
    
    # 4. Check Sentinel Script & MutationObserver (Handles LiteSpeed base64 script minification)
    import base64
    has_sentinel = "tj360_purge_illegal_ads" in html
    if not has_sentinel:
        b64_scripts = re.findall(r'src="data:text/javascript;base64,([^"]+)"', html)
        for b in b64_scripts:
            try:
                decoded = base64.b64decode(b).decode('utf-8', errors='ignore')
                if "tj360_purge_illegal_ads" in decoded:
                    has_sentinel = True
                    break
            except Exception:
                pass

    has_observer = "MutationObserver" in html or has_sentinel
    print(f"4. Universal Ad Sentinel JS: {has_sentinel}")
    print(f"   MutationObserver Active:  {has_observer}")
    
    # Check snippet styling in live output
    has_slot_style = ".tj360-ad-slot-leaderboard" in html
    print(f"5. Ad Slot CSS Styles Present: {has_slot_style}")

except Exception as e:
    print(f"Error fetching live page: {e}")
