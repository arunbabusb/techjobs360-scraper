"""Print how the home page's "Latest Articles" section is built, and what fills it."""
import base64, collections, html, json, os, re, urllib.request

WP = os.environ["WP_URL"].rstrip("/")
AUTH = "Basic " + base64.b64encode(f"{os.environ['WP_USERNAME']}:{os.environ['WP_APP_PASSWORD']}".encode()).decode()

def get(url, auth=True):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **({"Authorization": AUTH} if auth else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace"), dict(r.headers)

page, _ = get(WP + "/", auth=False)
i = page.find("Latest Articles")
print("HOME HTML around 'Latest Articles':")
print(re.sub(r"\s+", " ", page[max(0, i - 1500): i + 2500]))
settings = json.loads(get(WP + "/wp-json/wp/v2/settings")[0])
front = settings.get("page_on_front")
print("\nshow_on_front:", settings.get("show_on_front"), "page_on_front:", front)
if front:
    p = json.loads(get(f"{WP}/wp-json/wp/v2/pages/{front}?context=edit&_fields=id,title,template,content,meta")[0])
    raw = p["content"]["raw"]
    j = raw.find("Latest Articles")
    print("template:", p.get("template"), "raw length:", len(raw))
    print("RAW around 'Latest Articles':", raw[max(0, j - 800): j + 1500] if j >= 0 else raw[:1500])
cats = json.loads(get(WP + "/wp-json/wp/v2/categories?per_page=100&_fields=id,name,slug,count")[0])
print("\nCATEGORIES:", ", ".join(f"{c['id']}:{html.unescape(c['name'])}({c['count']})" for c in sorted(cats, key=lambda c: -c['count'])))
posts = json.loads(get(WP + "/wp-json/wp/v2/posts?per_page=40&_fields=id,title,categories,author,date")[0])
print("\nLATEST 40 POSTS:")
for p in posts:
    print(p["id"], p["date"][:10], p["categories"], html.unescape(p["title"]["rendered"])[:80])

print("\nLOGO MEDIA:")
for key in ("workday", "cadence", "appliedmaterials", "medtronic", "thomsonreuters", "analogdevices", "intel"):
    rows = json.loads(get(f"{WP}/wp-json/wp/v2/media?slug=tj360-logo-{key}&_fields=id,slug,source_url")[0])
    print(key, [r["source_url"].rsplit("/", 1)[-1] for r in rows] or "none")
try:
    sn = json.loads(get(f"{WP}/wp-json/code-snippets/v1/snippets")[0])
    print("\nSNIPPETS:", "; ".join(f"#{x['id']} {x['name']} {'ON' if x.get('active') else 'off'}" for x in sn))
except Exception as e:
    print("snippets:", e)
