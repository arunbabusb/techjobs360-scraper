import urllib.request
import re

url = "https://www.techjobs360.com/category/product-tech-operations/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
try:
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
        print("Status:", resp.status, "HTML size:", len(html))
        title = re.search(r'<title>(.*?)</title>', html)
        print("Title:", title.group(1) if title else "No title")
        articles = re.findall(r'<article[^>]*id=[\"\']post-(\d+)[\"\']', html)
        print(f"Total articles on category page: {len(articles)}")
        # Check if SEO description is present in page HTML
        print("SEO Description present in HTML:", "Curated tech career opportunities across Product Management" in html)
except Exception as e:
    print("Error:", e)
