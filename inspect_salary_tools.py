import urllib.request

url = 'https://www.techjobs360.com/salary-tools/?nocache=105'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8', errors='ignore')

idx = html.find('<div class="entry-content"')
if idx != -1:
    print(html[idx:idx+1500].encode('ascii', 'replace').decode('ascii'))
else:
    print("entry-content div not found")
