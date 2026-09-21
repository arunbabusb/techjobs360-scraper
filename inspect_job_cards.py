import urllib.request

url = 'https://www.techjobs360.com/managercustomer-success-at-rubrik/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

content_start = html.find('<div class="entry-content"')
if content_start != -1:
    snippet = html[content_start:content_start+2500]
    print("--- ACTUAL ENTRY CONTENT BODY ---")
    print(snippet)
