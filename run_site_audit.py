import os
import json
import base64
import urllib.request
import time
import re

env = {}
with open(".env", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USER = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_PWD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USER}:{WP_PWD}".encode()).decode()

headers = {
    "Authorization": f"Basic {creds}",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TechJobsAudit/1.0"
}

print("================================================================")
print("1. SYSTEM, THEME & PLUGIN INVENTORY")
print("================================================================")
# Themes
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/themes?status=active", headers=headers)
    with urllib.request.urlopen(req) as resp:
        themes = json.loads(resp.read().decode())
        for t in themes:
            print(f"Theme: {t.get('name')} v{t.get('version')} (Stylesheet: {t.get('stylesheet')})")
except Exception as e:
    print("Theme error:", e)

# Active Snippets
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=headers)
    with urllib.request.urlopen(req) as resp:
        snippets = json.loads(resp.read().decode())
        print(f"Total Snippets: {len(snippets)}")
        for s in snippets:
            if s.get("active"):
                print(f"  - Active [{s.get('id')}]: {s.get('name')}")
except Exception as e:
    print("Snippet error:", e)

# Active Plugins (via wp/v2/plugins if permitted)
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/plugins", headers=headers)
    with urllib.request.urlopen(req) as resp:
        plugins = json.loads(resp.read().decode())
        print(f"Total Plugins: {len(plugins)}")
        for p in plugins:
            if p.get("status") == "active":
                print(f"  - Plugin: {p.get('name')} v{p.get('version')}")
except Exception as e:
    print("Plugins API info:", e)

print("\n================================================================")
print("2. CONTENT COUNTS & RECENT INVENTORY")
print("================================================================")
for endpoint, name in [
    ("posts?per_page=1", "Total Posts"),
    ("pages?per_page=1", "Total Pages"),
    ("categories?per_page=100", "Categories"),
    ("tags?per_page=1", "Total Tags")
]:
    try:
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/{endpoint}", headers=headers)
        with urllib.request.urlopen(req) as resp:
            total = resp.headers.get("X-WP-Total")
            if "categories" in endpoint:
                cats = json.loads(resp.read().decode())
                print(f"{name}: {len(cats)} categories found")
                for c in cats[:10]:
                    print(f"   * {c.get('name')} (slug: {c.get('slug')}, count: {c.get('count')})")
            else:
                print(f"{name}: {total}")
    except Exception as e:
        print(f"{name} error:", e)

print("\n================================================================")
print("3. PERFORMANCE & ASSET AUDIT ON KEY URLS")
print("================================================================")
urls_to_test = [
    ("Homepage", f"{WP_URL}/"),
    ("Jobs Hub", f"{WP_URL}/jobs/"),
    ("Salary Calculator", f"{WP_URL}/in-hand-salary-calculator/"),
    ("Salary Tools Hub", f"{WP_URL}/salary-tools/"),
    ("CV Builder", f"{WP_URL}/cv-builder/"),
    ("Sample Job Post", None) # Will fetch latest post
]

# Fetch latest post URL
try:
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page=1", headers=headers)
    with urllib.request.urlopen(req) as resp:
        posts = json.loads(resp.read().decode())
        if posts:
            urls_to_test[5] = (f"Job Post: {posts[0]['slug']}", posts[0]['link'])
except Exception as e:
    print("Post fetch error:", e)

for label, url in urls_to_test:
    if not url: continue
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            duration = round((time.time() - t0) * 1000, 1)
            html = raw.decode('utf-8', errors='ignore')
            size_kb = round(len(raw) / 1024, 1)
            
            # Check Title
            title_match = re.search(r'<title>(.*?)</title>', html, re.I)
            title = title_match.group(1).strip() if title_match else "None"
            
            # Check Meta Description
            meta_desc = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', html, re.I)
            desc_len = len(meta_desc.group(1)) if meta_desc else 0
            
            # Check Canonical
            canonical = re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\'](.*?)["\']', html, re.I)
            
            # Check Ads
            adsense_tags = len(re.findall(r'adsbygoogle', html))
            
            # Check Schemas
            schemas = re.findall(r'<script type=["\']application/ld\+json["\']>(.*?)</script>', html, re.S)
            schema_types = []
            for s in schemas:
                m = re.findall(r'"@type":\s*"([^"]+)"', s)
                schema_types.extend(m)
            
            # Check Images
            img_count = len(re.findall(r'<img\s', html, re.I))
            img_no_alt = len(re.findall(r'<img(?![^>]*\balt=)[^>]*>', html, re.I))
            
            print(f"\n--- [{label}] ---")
            print(f"URL: {url}")
            print(f"Response: {resp.status} | TTFB: {duration} ms | HTML Size: {size_kb} KB")
            print(f"Title: {title[:75]}... ({len(title)} chars)")
            print(f"Meta Desc Length: {desc_len} chars | Canonical: {bool(canonical)}")
            print(f"AdSense Slots: {adsense_tags} | Schemas: {schema_types}")
            print(f"Total Images: {img_count} | Images missing alt: {img_no_alt}")
    except Exception as e:
        print(f"Error testing {url}: {e}")

print("\n================================================================")
print("4. ROBOTS.TXT & SITEMAP INSPECTION")
print("================================================================")
for path in ["/robots.txt", "/sitemap_index.xml", "/wp-sitemap.xml"]:
    try:
        req = urllib.request.Request(f"{WP_URL}{path}", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode('utf-8', errors='ignore')
            print(f"{path}: Status {resp.status}, Size {len(content)} bytes")
            if path == "/robots.txt":
                print("Content:\n" + content.strip()[:300])
    except Exception as e:
        print(f"{path} failed: {e}")
