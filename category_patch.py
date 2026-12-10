"""Temporary read-only probe of the empty and old category pages."""
import collections, html, re, time
import requests
from job_quality import UA, WP, api

def get(path, **p):
    r = api("GET", path, params=p)
    return r.json(), r.headers.get("X-WP-Total")

cats = {c["slug"]: c for c in get("/wp/v2/job-categories", per_page=100)[0]}
for s in ["engineering-management", "hard-tech-engineering", "chemical-process-process-manufacturing",
          "hvac-building-services", "internships", "power-systems-utilities", "electronics-hardware",
          "product-management-product-design-2"]:
    c = cats[s]
    pub, n = get("/wp/v2/job-listings", **{"job-categories": c["id"], "per_page": 3, "orderby": "date"})
    print(f"CAT|{s}|id={c['id']}|parent={c['parent']}|termcount={c['count']}|published={n}|",
          [(x["date"][:10], html.unescape(x["title"]["rendered"])[:60]) for x in pub])
pc = {c["slug"]: c for c in get("/wp/v2/categories", per_page=100)[0]}
for s in ["engineering-management", "hard-tech-engineering"]:
    if s in pc:
        print("POSTCAT|", s, pc[s]["count"])

# which employers do the newest listings come from?
names = ["tata consultancy", "tcs", "infosys", "wipro", "google", "oracle", "capgemini", "harman", "amazon", "accenture"]
seen = collections.defaultdict(list)
total = 0
for page in range(1, 31):
    rows, _ = get("/wp/v2/job-listings", per_page=100, page=page, orderby="date", _fields="date,title,meta")
    if not isinstance(rows, list) or not rows:
        break
    for x in rows:
        total += 1
        co = str((x.get("meta") or {}).get("_company_name", "")).lower()
        for nm in names:
            if re.search(r"\b" + nm + r"\b", co):
                seen[nm].append(x["date"][:10])
    last = rows[-1]["date"][:10]
    time.sleep(2)
print("SCANNED", total, "newest listings, back to", last)
for nm in names:
    print("CO|", nm, len(seen[nm]), "newest", seen[nm][:1])
