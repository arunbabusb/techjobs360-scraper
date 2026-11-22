"""Read-only: newest posts overall and in Career Guide (245), with status, categories, photo."""
import base64, json, os, urllib.request
WP = os.getenv("TECHJOBS_WP_URL").rstrip("/")
H = {"Authorization": "Basic " + base64.b64encode(f"{os.getenv('TECHJOBS_WP_USERNAME')}:{os.getenv('TECHJOBS_WP_APP_PASSWORD')}".encode()).decode(), "User-Agent": "Mozilla/5.0"}
def get(q): return json.loads(urllib.request.urlopen(urllib.request.Request(WP + "/wp-json/wp/v2/" + q, headers=H), timeout=90).read())
cats = {c["id"]: c["slug"] for c in get("categories?per_page=100&_fields=id,slug,count")}
for label, q in (("ALL", "posts?per_page=8&status=publish,draft,future&_fields=id,date,status,categories,featured_media,title"),
                 ("CG245", "posts?per_page=8&categories=245&status=publish,draft,future&_fields=id,date,status,categories,featured_media,title")):
    for p in get(q):
        print(label, p["id"], p["date"][:10], p["status"], "photo" if p["featured_media"] else "nophoto", [cats.get(c, c) for c in p["categories"]], p["title"]["rendered"][:60])
print("CAT245", cats.get(245), "career-guide id:", [k for k, v in cats.items() if v == "career-guide"])
