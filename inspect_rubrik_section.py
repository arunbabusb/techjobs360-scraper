import urllib.request
import re

req = urllib.request.Request("https://www.techjobs360.com/managercustomer-success-at-rubrik/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

# Find the section in screenshot: "Join Us in Securing and Accelerating"
idx = html.find("Join Us in Securing and Accelerating")
if idx != -1:
    print("Found section in HTML!")
    print(html[idx-150:idx+600])
else:
    print("Not found by exact title, searching for Rubrik:")
    for m in re.finditer(r'Rubrik \(RBRK\)', html):
        print(html[m.start()-100:m.start()+400])
