import os
import json
import base64
import urllib.request
import re
from generate_benchmarked_card import generate_card

# 1. Read .env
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

headers_auth = {"Authorization": f"Basic {creds}", "User-Agent": "Mozilla/5.0"}

# Company domain and brand color mapping
COMPANY_CONFIG = {
    "rubrik": {
        "name": "Rubrik",
        "domain": "rubrik.com",
        "color1": (0, 163, 137),
        "color2": (0, 212, 178)
    },
    "pure storage": {
        "name": "Pure Storage",
        "domain": "purestorage.com",
        "color1": (255, 91, 36),
        "color2": (234, 88, 12)
    },
    "datadog": {
        "name": "Datadog",
        "domain": "datadoghq.com",
        "color1": (99, 44, 166),
        "color2": (126, 58, 242)
    },
    "stripe": {
        "name": "Stripe",
        "domain": "stripe.com",
        "color1": (99, 91, 255),
        "color2": (79, 70, 229)
    },
    "okta": {
        "name": "Okta",
        "domain": "okta.com",
        "color1": (0, 41, 122),
        "color2": (0, 125, 193)
    },
    "coinbase": {
        "name": "Coinbase",
        "domain": "coinbase.com",
        "color1": (0, 82, 255),
        "color2": (37, 99, 235)
    },
    "inmobi": {
        "name": "InMobi",
        "domain": "inmobi.com",
        "color1": (235, 30, 85),
        "color2": (200, 20, 70)
    },
    "groww": {
        "name": "Groww",
        "domain": "groww.in",
        "color1": (0, 208, 156),
        "color2": (0, 170, 120)
    },
    "google": {
        "name": "Google",
        "domain": "google.com",
        "color1": (66, 133, 244),
        "color2": (234, 67, 53)
    },
    "amazon": {
        "name": "Amazon",
        "domain": "amazon.com",
        "color1": (255, 153, 0),
        "color2": (35, 47, 62)
    },
    "microsoft": {
        "name": "Microsoft",
        "domain": "microsoft.com",
        "color1": (0, 164, 239),
        "color2": (127, 186, 0)
    },
    "tcs": {
        "name": "TCS",
        "domain": "tcs.com",
        "color1": (0, 31, 63),
        "color2": (37, 99, 235)
    },
    "infosys": {
        "name": "Infosys",
        "domain": "infosys.com",
        "color1": (0, 124, 195),
        "color2": (0, 90, 150)
    },
    "wipro": {
        "name": "Wipro",
        "domain": "wipro.com",
        "color1": (235, 94, 40),
        "color2": (88, 47, 137)
    }
}

def identify_company(title):
    t_lower = title.lower()
    for key, cfg in COMPANY_CONFIG.items():
        if key in t_lower:
            return cfg
    # Fallback to extracting from " at Company"
    if " at " in title:
        comp_name = title.split(" at ")[-1].strip()
        # Clean company name
        comp_name = re.sub(r"[^\w\s]", "", comp_name)
        return {
            "name": comp_name,
            "domain": f"{comp_name.lower().replace(' ', '')}.com",
            "color1": (37, 99, 235),
            "color2": (30, 64, 175)
        }
    return {
        "name": "TechJobs360 Partner",
        "domain": "techjobs360.com",
        "color1": (37, 99, 235),
        "color2": (30, 64, 175)
    }

def upload_image_to_wp(image_path, filename):
    with open(image_path, "rb") as f:
        img_bytes = f.read()

    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": "image/jpeg",
        "User-Agent": "Mozilla/5.0"
    }

    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_bytes, headers=headers, method="POST")
    with urllib.request.urlopen(req) as resp:
        res_data = json.loads(resp.read().decode("utf-8"))
        return res_data.get("id"), res_data.get("source_url")

def update_post_featured_image(post_id, media_id):
    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
        data=json.dumps({"featured_media": media_id}).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res.get("id")

def process_recent_posts(limit=15):
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?per_page={limit}", headers=headers_auth)
    with urllib.request.urlopen(req) as resp:
        posts = json.loads(resp.read().decode("utf-8"))

    media_cache = {}

    for post in posts:
        pid = post["id"]
        title = post["title"]["rendered"]
        # Unescape HTML entities from title
        import html
        clean_title = html.unescape(title)
        
        cfg = identify_company(clean_title)
        comp_name = cfg["name"]
        
        # Extract role
        role = clean_title.split(" at ")[0] if " at " in clean_title else clean_title
        
        cache_key = f"{comp_name}_{role[:20]}".lower().replace(" ", "_")
        if cache_key in media_cache:
            media_id = media_cache[cache_key]
            update_post_featured_image(pid, media_id)
            print(f"Post {pid} ({comp_name}) -> Reused Media ID {media_id}")
            continue

        local_img = f"card_post_{pid}.jpg"
        generate_card(
            company_name=comp_name,
            domain=cfg["domain"],
            role_title=role,
            brand_color_primary=cfg["color1"],
            brand_color_secondary=cfg["color2"],
            output_path=local_img
        )

        slug = re.sub(r"[^a-zA-Z0-9]+", "-", f"{comp_name}-{role}").strip("-").lower()[:50]
        filename = f"benchmarked-{slug}.jpg"

        try:
            media_id, source_url = upload_image_to_wp(local_img, filename)
            update_post_featured_image(pid, media_id)
            media_cache[cache_key] = media_id
            print(f"SUCCESS: Post {pid} [{comp_name} - {role[:30]}] -> Media ID {media_id} -> {source_url}")
        except Exception as e:
            print(f"ERROR uploading for post {pid}: {e}")
        finally:
            if os.path.exists(local_img):
                os.remove(local_img)

if __name__ == "__main__":
    process_recent_posts(limit=15)
