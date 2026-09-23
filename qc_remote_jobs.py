import os
import sys
import json
import urllib.request
import re
sys.stdout.reconfigure(encoding='utf-8')
env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(env_file):
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip("\"'"))

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))

def main():
    print("=" * 70)
    print("🔍 TechJobs360 Remote Jobs QC Inspection")
    print("=" * 70)
    
    # 1. Fetch Remote category
    cats = fetch_json(f"{WP_URL}/wp-json/wp/v2/categories?slug=remote-tech-jobs")
    if not cats:
        print("❌ Category 'remote-tech-jobs' not found!")
        return
    cat = cats[0]
    cat_id = cat["id"]
    print(f"Category: {cat['name']} (Slug: {cat['slug']}, ID: {cat_id}, Count: {cat['count']})")
    
    # Also check if there are other categories with 'remote'
    all_remote_cats = fetch_json(f"{WP_URL}/wp-json/wp/v2/categories?search=remote")
    print("\nAll categories matching 'remote':")
    for rc in all_remote_cats:
        print(f"  - ID {rc['id']}: {rc['name']} (slug: {rc['slug']}, count: {rc['count']})")
        
    # 2. Fetch posts in remote category
    posts = fetch_json(f"{WP_URL}/wp-json/wp/v2/posts?categories={cat_id}&per_page=50")
    print(f"\nFetched {len(posts)} posts in '{cat['name']}':")
    
    # Emoji regex pattern
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\u2b50-\u2b55\u200d\ufe0f\ufffd]",
        flags=re.UNICODE
    )
    
    emoji_posts = []
    corrupted_posts = []
    
    for p in posts:
        pid = p["id"]
        title = p["title"]["rendered"]
        excerpt = p.get("excerpt", {}).get("rendered", "")
        content = p.get("content", {}).get("rendered", "")
        
        has_title_emoji = bool(emoji_pattern.search(title))
        has_content_emoji = bool(emoji_pattern.search(content))
        has_corrupt = "" in title or "&#65533;" in title or "" in content
        
        flags = []
        if has_title_emoji: flags.append("EMOJI_IN_TITLE")
        if has_corrupt: flags.append("CORRUPTED_CHAR")
        if has_content_emoji: flags.append("EMOJI_IN_CONTENT")
        
        flag_str = ", ".join(flags) if flags else "CLEAN"
        print(f"[{flag_str}] ID: {pid} | Title: {title}")
        
        if has_title_emoji or has_corrupt:
            emoji_posts.append((pid, title, flag_str))

    print("\n" + "=" * 70)
    print(f"Summary: {len(emoji_posts)} posts require immediate QC fixes.")
    print("=" * 70)

if __name__ == "__main__":
    main()
