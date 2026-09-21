import urllib.request

def check_url(url, label):
    print(f"\n--- Checking {label}: {url} ---")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode("utf-8")
    
    print("Contains old 'retina-brand':", "retina-brand" in html)
    print("Contains new 'benchmarked':", "benchmarked" in html)
    
    # Check footer area
    footer_idx = html.find("<footer")
    if footer_idx != -1:
        footer_html = html[footer_idx:]
        print("Privacy Policy in footer:", "privacy-policy" in footer_html.lower())
    
    # Check secondary sidebar widget area
    aside_idx = html.find("id=\"secondary\"")
    if aside_idx != -1:
        aside_html = html[aside_idx:aside_idx + 4000]
        print("Privacy Policy in sidebar/footer widgets:", "privacy-policy" in aside_html.lower())

check_url("https://www.techjobs360.com/", "Homepage")
check_url("https://www.techjobs360.com/salesforce-developer-at-pure-storage/", "Pure Storage Post")
check_url("https://www.techjobs360.com/managercustomer-success-at-rubrik/", "Rubrik Post")
check_url("https://www.techjobs360.com/senior-partner-manager-channels-indian-gsi-at-datadog/", "Datadog Post")
