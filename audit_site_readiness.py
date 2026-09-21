import requests
import json

env = {}
with open('.env') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip('"\'')

wp_url = env.get('TECHJOBS_WP_URL', env.get('WP_URL'))
wp_user = env.get('TECHJOBS_WP_USERNAME', env.get('WP_USERNAME'))
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', env.get('WP_APP_PASSWORD'))

auth = (wp_user, wp_pass)

print("=== 1. MENUS AUDIT ===")
r_menus = requests.get(f'{wp_url}/wp-json/wp/v2/menus', auth=auth)
if r_menus.status_code == 200:
    for m in r_menus.json():
        print(f"Menu: {m.get('name')} (ID: {m.get('id')})")
        r_items = requests.get(f"{wp_url}/wp-json/wp/v2/menu-items?menus={m.get('id')}&per_page=50", auth=auth)
        if r_items.status_code == 200:
            for it in r_items.json():
                print(f"  - {it.get('title', {}).get('rendered')} -> {it.get('url')}")
else:
    print("Could not query menus directly, status:", r_menus.status_code)

print("\n=== 2. RECENT POSTS & DISCOVER MEDIA AUDIT ===")
r_posts = requests.get(f'{wp_url}/wp-json/wp/v2/posts?per_page=5', auth=auth)
if r_posts.status_code == 200:
    posts = r_posts.json()
    print(f"Fetched {len(posts)} recent posts:")
    for p in posts:
        feat_id = p.get('featured_media')
        print(f"Post {p.get('id')}: '{p.get('title', {}).get('rendered')}' | Feat Media ID: {feat_id} | Date: {p.get('date')}")

print("\n=== 3. SITEMAP & ROBOTS.TXT AUDIT ===")
r_sitemap = requests.get(f'{wp_url}/wp-sitemap.xml', timeout=10)
print(f"wp-sitemap.xml status: {r_sitemap.status_code}")
r_robots = requests.get(f'{wp_url}/robots.txt', timeout=10)
print(f"robots.txt status: {r_robots.status_code}")
if r_robots.status_code == 200:
    print("robots.txt content:")
    print(r_robots.text[:300])

print("\n=== 4. TOTAL PUBLISHED JOBS & POSTS COUNT ===")
r_counts = requests.get(f'{wp_url}/wp-json/wp/v2/posts?per_page=1', auth=auth)
total_posts = r_counts.headers.get('X-WP-Total', 'unknown')
print(f"Total published posts in WordPress: {total_posts}")

print("\n=== 5. WEBPUSHR KEYS IN ENV ===")
wp_key = env.get('WEBPUSHR_KEY', '')
wp_token = env.get('WEBPUSHR_AUTH_TOKEN', '')
print(f"Webpushr Key present: {bool(wp_key)} (length: {len(wp_key)})")
print(f"Webpushr Auth Token present: {bool(wp_token)} (length: {len(wp_token)})")
