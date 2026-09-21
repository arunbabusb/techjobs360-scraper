import urllib.request
import re

urls = [
    'https://www.techjobs360.com/in-hand-salary-calculator/?nocache=100',
    'https://www.techjobs360.com/salary-calculator/?nocache=100',
    'https://www.techjobs360.com/tech-salary-calculator/?nocache=100',
    'https://www.techjobs360.com/salary-tools/?nocache=100'
]

print("Verifying live calculator pages...")

for url in urls:
    clean_url = url.split('?')[0]
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
            status = resp.status
            size = len(html)
            
            print(f"\n==============================================")
            print(f"URL: {clean_url}")
            print(f"HTTP Status: {status} | Size: {size} bytes")
            
            if "salary-tools" in clean_url:
                has_hub_cards = 'In-Hand Salary Calculator' in html and 'Offer Hike' in html and 'Free ATS Resume Maker' in html and 'Verified Tech Jobs' in html
                print(f"Tools Hub 4 Cards Present: {has_hub_cards}")
            else:
                has_budget_badge = 'FY 2025' in html and 'Sec 115BAC' in html
                has_dual_tabs = 'tab-btn-inhand' in html and 'tab-btn-hike' in html
                has_payslip = 'PAYSLIP FOR CURRENT MONTH' in html
                has_city_col = 'City Cost of Living' in html
                has_wa_share = 'btn-share-wa' in html
                has_faq_schema = '"@type": "FAQPage"' in html
                
                print(f"Budget 2025/26 Sec 115BAC Badge: {has_budget_badge}")
                print(f"Dual Tabs (In-Hand + Hike): {has_dual_tabs}")
                print(f"Official Corporate Pay Slip: {has_payslip}")
                print(f"City Cost of Living Estimator: {has_city_col}")
                print(f"WhatsApp Viral Share: {has_wa_share}")
                print(f"FAQ Schema: {has_faq_schema}")
    except Exception as e:
        print(f"Failed fetching {clean_url}: {e}")
