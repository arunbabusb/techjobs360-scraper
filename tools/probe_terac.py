"""Read-only look at terac.com's public opportunities page: robots.txt, how the
list is delivered (Next.js data, JSON API, plain HTML) and one opportunity page.
Publishes nothing."""
import json, re, urllib.request, urllib.error
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128 Safari/537.36",
      "Accept": "text/html,application/json"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:300].decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)
s, robots = get("https://terac.com/robots.txt")
print("ROBOTS", s, robots[:800].replace("\n", " | "))
s, sm = get("https://terac.com/sitemap.xml")
print("SITEMAP", s, len(sm), sorted(set(re.findall(r"<loc>([^<]*opportunit[^<]*)</loc>", sm)))[:8])
s, body = get("https://terac.com/opportunities")
print("LIST", s, len(body))
nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body, re.S)
print("NEXT_DATA", bool(nd), "RSC", "self.__next_f" in body)
ids = re.findall(r'/opportunities/([A-Za-z0-9_-]{12,24})', body)
print("IDS", len(set(ids)), list(dict.fromkeys(ids))[:5])
print("API-LIKE", sorted(set(re.findall(r'(https?://[^"\'\s]*api[^"\'\s]{0,80})', body)))[:10])
print("LD+JSON", len(re.findall(r'application/ld\+json', body)))
for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', body, re.S):
    print("  LD", m.group(1)[:600]); break
# a slice of the RSC payload around the first id, to see field names
if ids:
    i = body.find(ids[0])
    print("AROUND FIRST ID", body[max(0, i - 1500):i + 1500].replace("\\\"", '"')[:3000])
    s, page = get("https://terac.com/opportunities/" + ids[0])
    print("ONE", s, len(page))
    for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        print("  ONE LD", m.group(1)[:2000])
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t); t = re.sub(r"\s+", " ", t)
    print("  ONE TEXT", t[:2500])
    print("  ONE LINKS", sorted(set(re.findall(r'href="([^"]*(?:refer|apply|interview|signup|login)[^"]*)"', page)))[:10])
