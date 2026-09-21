import urllib.request
import re

url = "https://www.techjobs360.com/category/career-guide/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

print("HTML length:", len(html))
# Check if body has any classes
body_match = re.search(r'<body[^>]*class=[\"\'](.*?)[\"\']', html)
if body_match:
    print("Body classes:", body_match.group(1))

# Check main content area
main_match = re.search(r'<main[^>]*>(.*?)</main>', html, re.S)
if main_match:
    print("Main content length:", len(main_match.group(1)))
    # print first 500 chars of main
    print("Main preview:", main_match.group(1)[:500].strip())
else:
    print("No <main> tag found!")

# Check articles or posts listed
articles = re.findall(r'<article[^>]*id=[\"\']post-(\d+)[\"\']', html)
print("Articles found on page:", articles)
