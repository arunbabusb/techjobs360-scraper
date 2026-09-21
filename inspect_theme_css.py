import urllib.request
import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

def check_css(url):
    print(f"\n=== Checking: {url} ===")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as res:
            text = res.read().decode("utf-8", errors="ignore")
            # Look for font-family
            fonts = re.findall(r'font-family:[^;]+;', text)
            print("Font families found:", set(fonts[:10]))
            
            # Look for content: "\203a" or li before
            li_rules = re.findall(r'[^{}]+li[^;{}]+::?before[^{}]+{[^}]+}', text)
            print("Li before rules:", li_rules[:5])
    except Exception as e:
        print("Error:", e)

check_css("https://www.techjobs360.com/wp-content/fonts/4e991f86130dbb9bcaf2b7c0b19baa1c.css")
check_css("https://www.techjobs360.com/wp-content/themes/jobscout/style.css")
