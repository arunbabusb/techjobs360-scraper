import os
import json
import base64
import urllib.request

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
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

print("=== Phase 1: Taxonomy Normalization ===")

# 1. Create 'Product & Tech Operations' category if missing
cat_slug = "product-tech-operations"
cat_name = "Product & Tech Operations"
cat_desc = "Curated tech career opportunities across Product Management, Customer Success, Technical Operations, Business Strategy, and Engineering Leadership at top Indian tech firms and MNCs."

req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories?slug={cat_slug}", headers=headers)
with urllib.request.urlopen(req) as resp:
    existing = json.loads(resp.read().decode())
    if existing:
        prod_cat_id = existing[0]["id"]
        print(f"[EXISTS] Category '{cat_name}' (ID: {prod_cat_id})")
    else:
        payload = json.dumps({
            "name": cat_name,
            "slug": cat_slug,
            "description": cat_desc,
            "parent": 0
        }).encode("utf-8")
        c_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories", data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(c_req) as c_resp:
            new_cat = json.loads(c_resp.read().decode())
            prod_cat_id = new_cat["id"]
            print(f"[CREATED] Category '{cat_name}' (ID: {prod_cat_id})")

# 2. Re-parent 'Career Guide' (ID: 245) to root (parent: 0) and add rich description
career_guide_desc = "Authoritative tech career blueprints, interview preparation guides, in-hand salary calculations, and ATS resume strategies verified by TechJobs360."
payload = json.dumps({
    "parent": 0,
    "description": career_guide_desc
}).encode("utf-8")
req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories/245", data=payload, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req) as resp:
        print("[UPDATED] Career Guide re-parented to root (parent: 0)")
except Exception as e:
    print(f"[NOTE] Career Guide update: {e}")

# 3. Add rich SEO descriptions to core tracks
track_descriptions = {
    738: ("Software Engineering", "Explore verified Software Engineering, Backend, Frontend, and Full-Stack development job drives at top tech enterprises and tier-1 Indian MNCs."),
    739: ("Cloud & DevOps", "Verified hiring drives for Cloud Architects, DevOps Engineers, SREs, Kubernetes and AWS/Azure infrastructure professionals across India."),
    740: ("Data Science & AI", "Leading job openings in Artificial Intelligence, Machine Learning, Data Science, Big Data Engineering, and Analytics across major Indian tech hubs."),
    660: ("QA & Testing", "Curated openings for SDETs, Quality Assurance Engineers, Automation Specialists, and Test Architects with competitive salary packages."),
    741: ("Android & Mobile Developer", "High-growth mobile app development opportunities in Android (Kotlin), iOS (Swift), React Native, and Flutter across top tech organizations."),
    663: ("Remote Tech Jobs", "Fully remote, work-from-anywhere software engineering, cloud, and product opportunities for Indian tech professionals with top compensation."),
    668: ("Bangalore Tech Jobs", "Prime tech drives, campus and off-campus recruitment drives in Bengaluru (Electronic City, Whitefield, Outer Ring Road tech corridors)."),
    669: ("Hyderabad Tech Jobs", "Top IT and engineering opportunities across HITEC City, Gachibowli, and Hyderabad tech parks with tier-1 MNC packages."),
    742: ("Pune Tech Jobs", "Premier engineering and development openings in Pune tech parks (Hinjewadi, Magarpatta, Kharadi) across global IT firms."),
    743: ("Delhi NCR Tech Jobs", "High-paying tech, software development, and enterprise IT careers in Gurgaon, Noida, and New Delhi NCR.")
}

for cid, (cname, cdesc) in track_descriptions.items():
    try:
        p_data = json.dumps({"description": cdesc}).encode("utf-8")
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories/{cid}", data=p_data, headers=headers, method="POST")
        with urllib.request.urlopen(req) as resp:
            print(f"[SEO DESC] Updated Category {cid} ({cname})")
    except Exception as e:
        print(f"[ERR] Category {cid}: {e}")

# 4. Prune empty 0-post categories (Chennai Tech Jobs: 771, Tech News: 746)
for empty_id in [771, 746]:
    try:
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories/{empty_id}?force=true", headers=headers, method="DELETE")
        with urllib.request.urlopen(req) as resp:
            print(f"[DELETED] Empty Category ID {empty_id} pruned")
    except Exception as e:
        print(f"[NOTE] Delete Category {empty_id}: {e}")

print("Phase 1 Complete!")
