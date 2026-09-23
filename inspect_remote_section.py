import os
import sys
import json
import urllib.request
import re

sys.stdout.reconfigure(encoding='utf-8')

WP_URL = "https://www.techjobs360.com"

# Fetch all posts in category 663 (remote-tech-jobs)
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?categories=663&per_page=50", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as res:
    posts = json.loads(res.read().decode("utf-8"))

print(f"Total Remote Tech Jobs posts: {len(posts)}\n")

emoji_regex = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\u2b50-\u2b55\u200d\ufe0f]", flags=re.UNICODE)

for p in posts:
    pid = p["id"]
    title = p["title"]["rendered"]
    date = p["date"]
    featured_media = p.get("featured_media", 0)
    meta = p.get("meta", {})
    company = meta.get("_company_name", "") or meta.get("fsp_employer", "")
    content = p.get("content", {}).get("rendered", "")
    
    title_emojis = emoji_regex.findall(title)
    content_emojis = emoji_regex.findall(content)
    
    print(f"Post ID: {pid}")
    print(f"  Title: {title}")
    print(f"  Date: {date} | Featured Media ID: {featured_media}")
    print(f"  Company Meta: '{company}'")
    print(f"  Title Emojis: {set(title_emojis) if title_emojis else 'None'}")
    print(f"  Content Emojis: {set(content_emojis) if content_emojis else 'None'}")
    
    # Check what company is mentioned in content
    comp_match = re.search(r"Apply for .*? at ([A-Za-z0-9\s]+)", content)
    if comp_match:
        print(f"  Company found in content CTA: '{comp_match.group(1).strip()}'")
    print("-" * 50)
