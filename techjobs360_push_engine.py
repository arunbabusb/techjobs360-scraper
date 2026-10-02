"""
TechJobs360.com — Automated High-CTR Webpushr Push Engine
=========================================================
Schedules and broadcasts automated push notifications to all site subscribers
during peak Indian tech hiring traffic windows:
  1. Morning Peak: 10:30 AM – 11:30 AM IST (Workday & alert check)
  2. Evening Peak: 7:30 PM – 8:30 PM IST (Commute & post-dinner mobile prime time)

Target Destination:
  Defaults strictly to the homepage (https://www.techjobs360.com/) where visitors
  instantly view today's newest job cards and active drives.

Usage:
  python techjobs360_push_engine.py --check       # Checks current IST window and sends if due
  python techjobs360_push_engine.py --send-now    # Force sends broadcast immediately
  python techjobs360_push_engine.py --status      # Shows current schedule state & subscriber count
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

# IST Timezone: UTC + 5:30
IST = timezone(timedelta(hours=5, minutes=30))

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "push_schedule_state.json")

def log(msg):
    now_str = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    try:
        print(f"[{now_str}] {msg}", flush=True)
    except UnicodeEncodeError:
        print(f"[{now_str}] {msg.encode('ascii', 'ignore').decode('ascii')}", flush=True)

def load_env():
    env = {}
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip("\"'")
    return env

ENV = load_env()
WEBPUSHR_KEY = (os.getenv("WEBPUSHR_KEY") or ENV.get("WEBPUSHR_KEY", "")).strip()
WEBPUSHR_AUTH_TOKEN = (os.getenv("WEBPUSHR_AUTH_TOKEN") or ENV.get("WEBPUSHR_AUTH_TOKEN", "")).strip()
WP_URL = (os.getenv("TECHJOBS_WP_URL") or ENV.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")).rstrip("/")
TECHJOBS_ICON = "https://www.techjobs360.com/wp-content/uploads/2026/08/cropped-techjobs360-logo-1.png"

# Default target destination is homepage
HOMEPAGE_URL = "https://www.techjobs360.com/"
CV_BUILDER_URL = "https://www.techjobs360.com/cv-builder/"

# High traffic windows in IST
WINDOWS = {
    "morning": {"start_hour": 10, "start_min": 30, "end_hour": 11, "end_min": 30, "label": "Morning Job Rush (10:30 AM - 11:30 AM IST)"},
    "evening": {"start_hour": 19, "start_min": 30, "end_hour": 20, "end_min": 30, "label": "Evening Prime Mobile (7:30 PM - 8:30 PM IST)"}
}

def get_ist_now():
    return datetime.now(IST)

def get_current_window():
    now = get_ist_now()
    now_mins = now.hour * 60 + now.minute
    for slot, cfg in WINDOWS.items():
        start_mins = cfg["start_hour"] * 60 + cfg["start_min"]
        end_mins = cfg["end_hour"] * 60 + cfg["end_min"]
        if start_mins <= now_mins <= end_mins:
            return slot
    return None

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_state(state):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        log(f"Warning saving state: {e}")

def fetch_recent_jobs(limit=5):
    """Fetches latest published jobs from TechJobs360 with embedded featured media."""
    try:
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page={limit}&_embed=1"
        req = urllib.request.Request(url, headers={"User-Agent": "TechJobs360PushEngine/1.0"})
        with urllib.request.urlopen(req, timeout=20) as res:
            posts = json.loads(res.read().decode("utf-8", "ignore"))
            jobs = []
            for p in posts:
                raw_title = p.get("title", {}).get("rendered", "")
                clean_title = raw_title.replace("&#8211;", "-").replace("&amp;", "&").replace("&#038;", "&")
                
                # Extract featured media
                image_url = ""
                embedded = p.get("_embedded", {})
                featured_media = embedded.get("wp:featuredmedia", [])
                if featured_media and isinstance(featured_media, list):
                    image_url = featured_media[0].get("source_url", "")
                
                link = p.get("link", HOMEPAGE_URL)
                
                # Extract company name if title contains " at "
                company = ""
                if " at " in clean_title:
                    company = clean_title.split(" at ")[-1].strip()
                elif " - " in clean_title:
                    company = clean_title.split(" - ")[0].strip()
                
                jobs.append({
                    "id": p.get("id"),
                    "title": clean_title,
                    "company": company,
                    "link": link,
                    "image": image_url
                })
            return jobs
    except Exception as e:
        log(f"Error fetching recent jobs: {e}")
        return []

def build_push_payload(jobs, slot_name="now"):
    """
    Builds a high-CTR, recruiter-compliant push notification.
    Default destination is STRICTLY the homepage (https://www.techjobs360.com/).
    """
    raw_companies = [j["company"] for j in jobs if j.get("company")]
    companies = []
    for c in raw_companies:
        if c not in companies:
            companies.append(c)
            
    top_image = next((j["image"] for j in jobs if j.get("image")), TECHJOBS_ICON)
    
    if len(companies) >= 2:
        top_companies_str = f"{companies[0]}, {companies[1]}"
        if len(companies) > 2:
            top_companies_str += f" & {companies[2]}"
    elif len(companies) == 1:
        top_companies_str = companies[0]
    else:
        top_companies_str = "Top MNCs"

    if slot_name == "morning":
        title = f"☀️ Morning Job Alert: {top_companies_str}"
        message = f"Fresh tech & IT openings just went live. Freshers & experienced eligible. Check today's jobs on TechJobs360!"
    elif slot_name == "evening":
        title = f"🔥 Evening Tech Digest: {top_companies_str}"
        message = f"High CTC developer & engineer roles hiring now across India. Apply directly on TechJobs360 before deadlines close!"
    else:
        title = f"🚀 New Tech Openings: {top_companies_str}"
        message = f"Latest MNC job drives posted today. Check eligibility, CTC & apply on TechJobs360!"

    # Ensure character limits for Webpushr (Title <= 60, Message <= 120)
    if len(title) > 60:
        title = title[:57] + "..."
    if len(message) > 120:
        message = message[:117] + "..."

    payload = {
        "title": title,
        "message": message,
        # Default destination is strictly homepage for techjobs360.com
        "target_url": HOMEPAGE_URL,
        "icon": TECHJOBS_ICON,
        "image": top_image if top_image else TECHJOBS_ICON,
        "action_buttons": [
            {"title": "Explore Jobs", "url": HOMEPAGE_URL},
            {"title": "ATS CV Builder", "url": CV_BUILDER_URL}
        ]
    }
    return payload

def send_webpushr_notification(payload):
    """Sends notification to Webpushr REST API endpoint."""
    if not WEBPUSHR_KEY or not WEBPUSHR_AUTH_TOKEN:
        log("❌ WEBPUSHR_KEY or WEBPUSHR_AUTH_TOKEN missing in .env!")
        return {"status": "error", "message": "Missing credentials"}

    headers = {
        "webpushrKey": WEBPUSHR_KEY,
        "webpushrAuthToken": WEBPUSHR_AUTH_TOKEN,
        "webpushrRequest": "1",
        "Content-Type": "application/json"
    }

    url = "https://api.webpushr.com/v1/notification/send/all"
    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            res_body = res.read().decode("utf-8")
            result = json.loads(res_body)
            log(f"✅ Webpushr API Response: {res_body}")
            return result
    except urllib.error.HTTPError as he:
        err_msg = he.read().decode("utf-8", "ignore")
        log(f"❌ Webpushr HTTP Error {he.code}: {err_msg}")
        return {"status": "error", "code": he.code, "message": err_msg}
    except Exception as e:
        log(f"❌ Webpushr Exception: {e}")
        return {"status": "error", "message": str(e)}

def check_and_send_scheduled_push(force=False):
    """
    Evaluates current time slot and sends scheduled push notification.
    If force=True, bypasses time slot check and state check.
    """
    now = get_ist_now()
    today_str = now.strftime("%Y-%m-%d")
    state = load_state()

    if today_str not in state:
        state[today_str] = {"morning": {"sent": False}, "evening": {"sent": False}}

    current_slot = get_current_window()

    if not force:
        if not current_slot:
            log(f"ℹ️ Outside scheduled broadcast windows. (Current IST: {now.strftime('%H:%M:%S')}). Active windows: 10:30-11:30 AM & 7:30-8:30 PM IST.")
            return False

        slot_state = state[today_str].get(current_slot, {})
        if slot_state.get("sent"):
            log(f"ℹ️ {current_slot.capitalize()} push already sent for today ({today_str}) at {slot_state.get('timestamp')}.")
            return False

    effective_slot = current_slot or "manual_broadcast"
    log(f"📢 Preparing Webpushr broadcast for slot: {effective_slot} (Target: {HOMEPAGE_URL})")

    jobs = fetch_recent_jobs(limit=5)
    if not jobs:
        log("⚠️ No recent jobs retrieved from TechJobs360, will use brand default payload.")

    payload = build_push_payload(jobs, effective_slot)
    log(f"Push Title: {payload['title']}")
    log(f"Push Message: {payload['message']}")
    log(f"Push Target: {payload['target_url']}")

    resp = send_webpushr_notification(payload)
    if resp.get("status") == "success":
        campaign_id = resp.get("ID", "unknown")
        if current_slot:
            state[today_str][current_slot] = {
                "sent": True,
                "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
                "campaign_id": campaign_id,
                "title": payload["title"],
                "target_url": payload["target_url"]
            }
            save_state(state)
        log(f"🎉 Push broadcast succeeded! Campaign ID: {campaign_id}")
        return True
    else:
        log(f"⚠️ Push broadcast failed: {resp}")
        return False

def show_status():
    now = get_ist_now()
    today_str = now.strftime("%Y-%m-%d")
    state = load_state()
    today_state = state.get(today_str, {"morning": {"sent": False}, "evening": {"sent": False}})

    print("=" * 60)
    print(f"TechJobs360 Webpushr Automation Status ({now.strftime('%Y-%m-%d %H:%M:%S IST')})")
    print("=" * 60)
    print(f"Default Target URL : {HOMEPAGE_URL}")
    print(f"Morning Window     : 10:30 AM – 11:30 AM IST (Sent: {today_state.get('morning', {}).get('sent', False)})")
    if today_state.get("morning", {}).get("sent"):
        print(f"  └─ Sent at: {today_state['morning'].get('timestamp')} (Campaign: {today_state['morning'].get('campaign_id')})")
    print(f"Evening Window     : 7:30 PM – 8:30 PM IST  (Sent: {today_state.get('evening', {}).get('sent', False)})")
    if today_state.get("evening", {}).get("sent"):
        print(f"  └─ Sent at: {today_state['evening'].get('timestamp')} (Campaign: {today_state['evening'].get('campaign_id')})")
    print(f"Current Window     : {get_current_window() or 'None (idle)'}")
    print("=" * 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TechJobs360 Webpushr Automated Push Engine")
    parser.add_argument("--check", action="store_true", help="Check schedule and send if in active slot")
    parser.add_argument("--send-now", action="store_true", help="Force send broadcast immediately")
    parser.add_argument("--status", action="store_true", help="Show current schedule state")
    args = parser.parse_args()

    if getattr(args, "send_now", False):
        check_and_send_scheduled_push(force=True)
    elif args.status:
        show_status()
    else:
        check_and_send_scheduled_push(force=False)
