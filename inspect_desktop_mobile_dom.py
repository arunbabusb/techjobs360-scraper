import urllib.request
import re

def inspect_page(url, label):
    desktop_ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    mobile_ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1"
    
    print(f"\n==========================================")
    print(f"PAGE: {label} ({url})")
    print(f"==========================================")
    
    for device, ua in [("Desktop", desktop_ua), ("Mobile", mobile_ua)]:
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        
        print(f"\n--- {device} View ---")
        print(f"HTML Size: {len(html)} bytes")
        
        # Header components
        has_secondary_nav = "secondary-nav" in html
        has_main_nav = "main-navigation" in html
        has_toggle_btn = "btn-toggle-menu" in html or "close-main-nav-toggle" in html
        print(f"Header: Secondary Nav: {has_secondary_nav}, Main Nav: {has_main_nav}, Mobile Toggle Modal: {has_toggle_btn}")
        
        # Search / Hero
        has_banner = "banner" in html or "hero" in html or "wp-block-search" in html
        print(f"Hero/Search block present: {has_banner}")
        
        # Primary container & Sidebar
        has_primary = "id=\"primary\"" in html or "class=\"content-area\"" in html
        has_sidebar = "id=\"secondary\"" in html
        print(f"Content Area (#primary): {has_primary}, Sidebar (#secondary): {has_sidebar}")
        
        # Post articles / cards
        articles = re.findall(r'<article[^>]*class=[\"\'](.*?)[\"\']', html)
        print(f"Articles/Cards on page: {len(articles)}")
        if articles:
            print(f"First Article classes: {articles[0][:100]}")
            
        # Ad slots
        ads = re.findall(r'class=[\"\'](tj360-ad-slot|adsbygoogle|code-block[^\"\']*)[\"\']', html)
        print(f"Ad slots detected: {len(ads)}")
        
        # Footer
        has_footer = "<footer" in html
        print(f"Footer present: {has_footer}")

inspect_page("https://www.techjobs360.com/", "Homepage")
inspect_page("https://www.techjobs360.com/salesforce-developer-at-pure-storage/", "Single Job Post")
inspect_page("https://www.techjobs360.com/category/career-guide/", "Career Guide Archive")
