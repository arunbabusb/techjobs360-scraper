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

def upload_media(file_path, filename, title):
    with open(file_path, "rb") as f:
        img_bytes = f.read()

    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": "image/jpeg",
        "User-Agent": "Mozilla/5.0"
    }

    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_bytes, headers=headers, method="POST")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
        media_id = data.get("id")
        
        # Update media title and alt text
        meta_payload = json.dumps({
            "title": title,
            "alt_text": title,
            "caption": title
        }).encode("utf-8")
        m_req = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/media/{media_id}",
            data=meta_payload,
            headers={"Authorization": f"Basic {creds}", "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(m_req) as m_resp:
            pass

        return media_id, data.get("source_url")

def set_featured_media(post_id, media_id):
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
        res = json.loads(resp.read().decode())
        return res.get("id")

items = [
    {
        "post_id": 168627,
        "image_path": r"C:\Users\arun\.gemini\antigravity\brain\36c48d98-6838-48cb-a417-28f033ac99d6\bangalore_tech_salary_1789834844528.jpg",
        "filename": "surviving-3-5-lpa-bangalore-tech-reality.jpg",
        "title": "Surviving on a 3.5 LPA Package in Bangalore Tech Hub"
    },
    {
        "post_id": 168519,
        "image_path": r"C:\Users\arun\.gemini\antigravity\brain\36c48d98-6838-48cb-a417-28f033ac99d6\tech_salary_breakdown_1789835012672.jpg",
        "filename": "in-hand-salary-vs-ctc-breakdown-india-2026.jpg",
        "title": "In-Hand Salary vs CTC in India Complete Breakdown FY 2026-27"
    },
    {
        "post_id": 168518,
        "image_path": r"C:\Users\arun\.gemini\antigravity\brain\36c48d98-6838-48cb-a417-28f033ac99d6\tech_resume_editorial_1789835038993.jpg",
        "filename": "ultimate-tech-resume-guide-ats-algorithms-2026.jpg",
        "title": "Ultimate Tech Resume Guide Beat ATS Algorithms"
    }
]

for item in items:
    mid, url = upload_media(item["image_path"], item["filename"], item["title"])
    set_featured_media(item["post_id"], mid)
    print(f"SUCCESS: Post {item['post_id']} updated with Media ID {mid} -> {url}")
