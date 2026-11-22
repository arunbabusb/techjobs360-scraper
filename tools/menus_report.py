"""Read-only: every menu, where the theme shows it, and its items (both sites)."""
import base64, json, os, urllib.request
WP = (os.getenv("WP_URL") or os.getenv("TECHJOBS_WP_URL")).rstrip("/")
U = os.getenv("WP_USERNAME") or os.getenv("TECHJOBS_WP_USERNAME")
P = os.getenv("WP_APP_PASSWORD") or os.getenv("TECHJOBS_WP_APP_PASSWORD")
H = {"Authorization": "Basic " + base64.b64encode(f"{U}:{P}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
def get(path):
    with urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/" + path, headers=H), timeout=60) as r:
        return json.loads(r.read().decode())
print("SITE", WP)
try:
    for k, v in get("wp/v2/menu-locations").items():
        print(f"LOCATION {k}: {v.get('description')!r} -> menu {v.get('menu')}")
except Exception as e:
    print("locations:", e)
for m in get("wp/v2/menus?per_page=50"):
    items = get(f"wp/v2/menu-items?menus={m['id']}&per_page=100&_fields=id,title,url,parent,menu_order")
    print(f"\nMENU {m['id']} {m['name']!r} locations={m.get('locations')} items={len(items)}")
    for i in sorted(items, key=lambda x: x["menu_order"]):
        print(f"   {'  ' if i['parent'] else ''}{i['id']} {i['title']['rendered'][:40]!r} {i['url'].replace(WP, '')}")
