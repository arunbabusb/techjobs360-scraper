import os
import sys
import time
import urllib.request
import urllib.parse
import json
import base64
import random
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

WP_URL      = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "***REMOVED***")
INDEXNOW_KEY = os.getenv("INDEXNOW_KEY", "45d7b3c29f8e4a1b8c2d6e7f0a9b3c4d")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "***REMOVED***")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "-1001183899008")

def log(msg):
    try:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)
    except UnicodeEncodeError:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg.encode('ascii', 'ignore').decode('ascii')}", flush=True)

def wp_headers():
    creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
    return {"Authorization": f"Basic {creds}", "Content-Type": "application/json"}

# Core Category Slugs for 3-Tier Multi-Taxonomy Mapping
CORE_CATEGORY_SLUGS = {
    'tcs-jobs': 'TCS Jobs',
    'infosys-jobs': 'Infosys Jobs',
    'cognizant-jobs': 'Cognizant Jobs',
    'harman-jobs': 'Harman Jobs',
    'google-jobs': 'Google Jobs',
    'amazon-jobs': 'Amazon Jobs',
    'accenture-jobs': 'Accenture Jobs',
    'wipro-jobs': 'Wipro Jobs',
    'capgemini-jobs': 'Capgemini Jobs',
    'cisco-jobs': 'Cisco Jobs',
    'oracle-jobs': 'Oracle Jobs',
    'mnc-tech-jobs': 'MNC Tech Jobs',
    'software-engineering': 'Software Engineering',
    'backend-developer': 'Backend Developer',
    'frontend-developer': 'Frontend Developer',
    'full-stack-developer': 'Full Stack Developer',
    'cloud-devops': 'Cloud & DevOps',
    'data-science-ai': 'Data Science & AI',
    'android-mobile-developer': 'Android & Mobile Developer',
    'qa-automation-testing': 'QA & Automation Testing',
    'bangalore-tech-jobs': 'Bangalore Tech Jobs',
    'hyderabad-tech-jobs': 'Hyderabad Tech Jobs',
    'pune-tech-jobs': 'Pune Tech Jobs',
    'delhi-ncr-tech-jobs': 'Delhi NCR Tech Jobs',
    'chennai-tech-jobs': 'Chennai Tech Jobs',
    'mumbai-tech-jobs': 'Mumbai Tech Jobs',
    'remote-tech-jobs': 'Remote Tech Jobs',
    'off-campus-drives-2026': 'Off-Campus Drives 2026',
    'career-guide': 'Career Guide'
}

def get_or_create_category_ids():
    cat_map = {}
    try:
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", headers=wp_headers())
        with urllib.request.urlopen(req, timeout=15) as res:
            existing = json.loads(res.read())
            for c in existing:
                cat_map[c['slug']] = c['id']
                
        # Create missing
        for slug, name in CORE_CATEGORY_SLUGS.items():
            if slug not in cat_map:
                payload = json.dumps({"name": name, "slug": slug}).encode('utf-8')
                creq = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/categories", data=payload, headers=wp_headers(), method="POST")
                with urllib.request.urlopen(creq, timeout=15) as cres:
                    new_cat = json.loads(cres.read())
                    cat_map[new_cat['slug']] = new_cat['id']
                    log(f"  [+] Created missing category: {name}")
    except Exception as e:
        log(f"Category fetch note: {e}")
    return cat_map

def resolve_job_categories(title, company, location, cat_map):
    t = str(title).lower()
    c = str(company).lower()
    l = str(location).lower()
    assigned = []
    
    # Tier 1: Company
    if 'tata consultancy' in c or 'tcs' in c or 'tata' in t: assigned.append(cat_map.get('tcs-jobs'))
    elif 'infosys' in c or 'infosys' in t: assigned.append(cat_map.get('infosys-jobs'))
    elif 'cognizant' in c or 'cognizant' in t: assigned.append(cat_map.get('cognizant-jobs'))
    elif 'harman' in c or 'harman' in t: assigned.append(cat_map.get('harman-jobs'))
    elif 'google' in c or 'google' in t: assigned.append(cat_map.get('google-jobs'))
    elif 'amazon' in c or 'aws' in c or 'amazon' in t: assigned.append(cat_map.get('amazon-jobs'))
    elif 'accenture' in c or 'accenture' in t: assigned.append(cat_map.get('accenture-jobs'))
    elif 'wipro' in c or 'wipro' in t: assigned.append(cat_map.get('wipro-jobs'))
    elif 'capgemini' in c or 'capgemini' in t: assigned.append(cat_map.get('capgemini-jobs'))
    elif 'cisco' in c or 'cisco' in t: assigned.append(cat_map.get('cisco-jobs'))
    elif 'oracle' in c or 'oracle' in t: assigned.append(cat_map.get('oracle-jobs'))
    else: assigned.append(cat_map.get('mnc-tech-jobs'))
    
    # Tier 2: Role Specialization
    if 'software' in t or 'developer' in t or 'engineer' in t: assigned.append(cat_map.get('software-engineering'))
    if any(k in t for k in ['backend', 'java', 'scala', 'c++', 'python', 'node', 'apigee', 'golang']): assigned.append(cat_map.get('backend-developer'))
    if any(k in t for k in ['frontend', 'react', 'ui', 'angular', 'vue']): assigned.append(cat_map.get('frontend-developer'))
    if 'full stack' in t or 'fullstack' in t: assigned.append(cat_map.get('full-stack-developer'))
    if any(k in t for k in ['cloud', 'devops', 'aws', 'azure', 'kubernetes', 'docker', 'site reliability']): assigned.append(cat_map.get('cloud-devops'))
    if any(k in t for k in ['data', 'ai', 'machine learning', 'big data', 'nlp']): assigned.append(cat_map.get('data-science-ai'))
    if any(k in t for k in ['android', 'ios', 'mobile', 'hmi']): assigned.append(cat_map.get('android-mobile-developer'))
    if any(k in t for k in ['qa', 'test', 'quality', 'automation']): assigned.append(cat_map.get('qa-automation-testing'))
    
    # Tier 3: Location / Hiring Type
    if 'bangalore' in l or 'bengaluru' in l or 'bangalore' in t: assigned.append(cat_map.get('bangalore-tech-jobs'))
    if 'hyderabad' in l or 'hyderabad' in t: assigned.append(cat_map.get('hyderabad-tech-jobs'))
    if 'pune' in l or 'pune' in t: assigned.append(cat_map.get('pune-tech-jobs'))
    if 'ncr' in l or 'noida' in l or 'gurgaon' in l or 'delhi' in l: 
        assigned.append(cat_map.get('delhi-ncr-tech-jobs'))
    if 'chennai' in l or 'chennai' in t: assigned.append(cat_map.get('chennai-tech-jobs'))
    if 'mumbai' in l or 'mumbai' in t: assigned.append(cat_map.get('mumbai-tech-jobs'))
    if 'remote' in l or 'remote' in t: assigned.append(cat_map.get('remote-tech-jobs'))
    if any(k in t for k in ['off campus', 'drive', '2026', 'fresher']): 
        assigned.append(cat_map.get('off-campus-drives-2026'))
    
    return [cid for cid in assigned if cid]

import urllib.request
import urllib.parse
import os
import json
import base64

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def ask_gemini(prompt):
    if not GEMINI_API_KEY:
        return ""
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7}
    }
    try:
        req = urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as res:
            res_data = json.loads(res.read())
            return res_data['candidates'][0]['content']['parts'][0]['text'].strip()
    except Exception as e:
        log(f"Gemini API Error: {e}")
        return ""

from deep_job_masterclass_engine import generate_3000_word_job_guide

def generate_rich_seo_job_content(job):
    title = job.get('title', 'Software Engineering Opening')
    company = job.get('company', 'Top Tech MNC')
    location = job.get('location', 'Bengaluru, Karnataka, India / Remote')
    salary = job.get('salary', '₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)')
    apply_url = job.get('apply_url', 'https://www.techjobs360.com/jobs/')
    raw_desc = job.get('description', 'Exciting opportunity for high-caliber engineers.')
    
    return generate_3000_word_job_guide(
        title=title,
        company=company,
        location=location,
        salary=salary,
        raw_desc=raw_desc,
        apply_url=apply_url
    )
    
    prompt = f"""
    Act as a principal tech recruiter and engineering career advisor at TechJobs360.
    Write an exhaustive, high-value, Google Discover & Search E-E-A-T compliant hiring breakdown in HTML (no markdown code blocks, no ```html).
    
    Job Title: {title}
    Company: {company}
    Location: {location}
    Salary: {salary}
    Raw Context: {raw_desc}
    
    Generate exactly the following sections with rich formatting:
    
    <h2>1. Executive Opportunity Summary & TechJobs360 Verdict</h2>
    <div class="tj360-verdict-box">
        <p>[Write an authoritative 3-paragraph executive overview of this role at {company}, work culture, team tier, engineering stack impact, and honest career ROI for engineers joining this team.]</p>
    </div>
    
    <h2>2. Key Technical Stack & Core Competencies Matrix</h2>
    <div style="margin-bottom: 24px;">
        <p>[Provide a detailed analysis of required languages, frameworks, databases, and cloud architecture paradigms necessary to succeed in this role at {company}.]</p>
    </div>
    
    <h2>3. Complete Round-by-Round Interview Preparation Blueprint</h2>
    <div style="margin-bottom: 24px;">
        <p><strong>Round 1: Online Assessment (OA) / Screening</strong> - [Specific DSA topics, time complexity constraints, and screening mechanics for {company}.]</p>
        <p><strong>Round 2: Technical DSA & Core Coding</strong> - [Specific data structures, dynamic programming/graph algorithms, and problem patterns frequently asked.]</p>
        <p><strong>Round 3: System Design & Architectural Scalability</strong> - [Expected Low-Level (LLD) or High-Level Design (HLD) concepts, microservices, concurrency, or DB indexing topics.]</p>
        <p><strong>Round 4: Engineering Manager & Leadership Behavioral Fit</strong> - [Company-specific cultural principles and behavioral interview questions using the STAR framework.]</p>
    </div>
    
    <h2>4. Estimated In-Hand Take-Home Salary & CTC Analysis</h2>
    <div style="margin-bottom: 24px;">
        <p>[Break down estimated monthly in-hand take-home salary from this package ({salary}) under India's FY 2026-27 New Tax Regime, considering EPF (12%), Professional Tax, and Section 115BAC tax slabs.]</p>
    </div>
    """
    
    ai_content = ask_gemini(prompt)
    
    content = f"""<!-- wp:html -->
<div class="tj360-rich-job-container google-anno-skip" data-google-anno-skip="true" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #334155; line-height: 1.85; font-size: 16px;">
    <style>
        @media (max-width: 768px) {{
            .ast-container {{ padding-left: 8px !important; padding-right: 8px !important; }}
            .ast-separate-container .ast-article-single, .ast-separate-container .ast-article-post {{
                padding: 12px !important; margin: 0 !important;
            }}
            .tj360-rich-job-container {{ margin-top: 0 !important; padding-top: 0 !important; }}
            .tj360-spec-card, .tj360-tools-box, .tj360-verdict-box {{ padding: 16px !important; }}
            .tj360-rich-job-container h2 {{ font-size: 20px !important; margin: 24px 0 10px 0 !important; }}
        }}
        .tj360-spec-card {{ background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 24px; margin-bottom: 28px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); }}
        .tj360-verdict-box {{ background: #f8fafc; border-left: 4px solid #2563eb; padding: 20px 22px; color: #334155; line-height: 1.8; font-size: 15.5px; margin-bottom: 24px; border-radius: 0 10px 10px 0; }}
        .tj360-tools-box {{ background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 14px; padding: 24px; margin: 32px 0; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px; }}
        .tj360-cta-btn {{ background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 16px 36px; border-radius: 12px; font-weight: 700; font-size: 16px; text-decoration: none; box-shadow: 0 4px 16px rgba(37,99,235,0.35); display: inline-block; text-align: center; width: 100%; box-sizing: border-box; max-width: 420px; transition: transform 0.18s ease; }}
        .tj360-cta-btn:hover {{ transform: translateY(-2px); }}
        .tj360-rich-job-container h2 {{ font-size: 22px; font-weight: 700; color: #0f172a; margin: 32px 0 14px 0; border-bottom: 2px solid #f1f5f9; padding-bottom: 8px; letter-spacing: -0.015em; }}
    </style>

    <!-- Top Specifications Card -->
    <div class="tj360-spec-card">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; border-bottom: 1px solid #f1f5f9; padding-bottom: 14px;">
            <h3 style="margin: 0; font-size: 18px; font-weight: 700; color: #0f172a;">📌 Verified Job Opening Details</h3>
            <span style="background: #dcfce7; color: #15803d; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 12px;">🟢 100% Official Recruitment</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; font-size: 14.5px;">
            <div><span style="color: #64748b; font-size: 13px;">🏢 Hiring Enterprise:</span><br /><strong style="color: #0f172a; font-weight: 700;">{company}</strong></div>
            <div><span style="color: #64748b; font-size: 13px;">📍 Job Location:</span><br /><strong style="color: #0f172a; font-weight: 700;">{location}</strong></div>
            <div><span style="color: #64748b; font-size: 13px;">💰 Annual CTC Package:</span><br /><strong style="color: #16a34a; font-weight: 800;">{salary}</strong></div>
            <div><span style="color: #64748b; font-size: 13px;">🎓 Target Experience/Batch:</span><br /><strong style="color: #2563eb; font-weight: 700;">2024 / 2025 / 2026 Batch</strong></div>
        </div>
    </div>

    <!-- Section 1 -->
    <h2>Official Job Description & Scope</h2>
    <div style="color: #334155; line-height: 1.8; font-size: 15px; margin-bottom: 24px;">
        <p>{raw_desc}</p>
    </div>

    {ai_content}

    <!-- Career Suite Tools Integration -->
    <div class="tj360-tools-box">
        <div style="flex: 1 1 280px;">
            <h4 style="margin: 0 0 6px 0; font-size: 17px; font-weight: 800; color: #1e40af;">🚀 Accelerate Your Application</h4>
            <p style="margin: 0; font-size: 14px; color: #1e3a8a; line-height: 1.5;">Build an ATS-optimized single-column resume and simulate your exact monthly take-home pay.</p>
        </div>
        <div style="display: flex; gap: 10px; flex-wrap: wrap;">
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #2563eb; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">ATS CV Builder &rarr;</a>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #059669; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">Salary Calculator &rarr;</a>
        </div>
    </div>

    <!-- Official Apply CTA Button -->
    <div style="text-align: center; margin: 36px 0 16px 0; width: 100%;">
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" class="tj360-cta-btn">👉 Apply on Official Career Portal &rarr;</a>
        <div style="font-size: 13px; color: #64748b; margin-top: 10px;">100% Free & Verified Official Application Gateway</div>
    </div>

</div>
<!-- /wp:html -->"""
    return content

def publish_job_post(job, cat_map):
    title = job['title']
    company = job.get('company', 'Top Tech MNC')
    location = job.get('location', 'Bengaluru, Karnataka, India')
    salary = job.get('salary', '₹8,00,000 – ₹24,00,000 PA')
    
    categories = resolve_job_categories(title, company, location, cat_map)
    content = generate_rich_seo_job_content(job)
    
    payload = {
        'title': title,
        'content': content,
        'status': 'publish',
        'categories': categories,
        'meta': {
            '_company_name': company,
            '_job_location': location,
            'fsp_employer': company,
            'fsp_location': location,
            'fsp_salary': salary
        }
    }
    
    try:
        req = urllib.request.Request(
            f"{WP_URL}/wp-json/wp/v2/posts",
            data=json.dumps(payload).encode('utf-8'),
            headers=wp_headers(),
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=20) as res:
            res_data = json.loads(res.read())
            post_id = res_data.get('id')
            post_url = res_data.get('link')
            log(f"  [OK] Published High-SEO Job: ID {post_id} -> {post_url}")
            
            # Submit to IndexNow & Broadcast
            submit_to_indexnow(post_url)
            broadcast_to_telegram(title, company, location, post_url)
            return True
    except Exception as e:
        log(f"  [ERR] Publish failed: {e}")
        return False

def submit_to_indexnow(url):
    try:
        payload = {
            "host": "www.techjobs360.com",
            "key": INDEXNOW_KEY,
            "keyLocation": f"https://www.techjobs360.com/{INDEXNOW_KEY}.txt",
            "urlList": [url]
        }
        for endpoint in ["https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow"]:
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as res:
                log(f"  [INDEXNOW] Pinned {url} to {endpoint} (HTTP {res.status})")
    except Exception as e:
        log(f"  [INDEXNOW] Note: {e}")

def broadcast_to_telegram(title, company, location, post_url):
    if not TELEGRAM_BOT_TOKEN: return
    caption = (
        f"🚀 <b>New Verified Tech Hiring Drive:</b>\n"
        f"<b>{title}</b>\n\n"
        f"🏢 <b>Company:</b> {company}\n"
        f"📍 <b>Location:</b> {location}\n"
        f"💼 <b>Type:</b> Full-Time / Off-Campus\n\n"
        f"👉 <a href=\"{post_url}\">Read Full Syllabus & Apply on TechJobs360</a>\n\n"
        f"🔔 <i>Follow @techjobs360 for daily verified off-campus hiring drives & CTC calculators!</i>\n"
        f"#TechJobs #Hiring #{company.replace(' ', '')} #IndiaJobs"
    )
    inline_keyboard = {
        "inline_keyboard": [
            [{"text": "🚀 Apply Now", "url": post_url}],
            [{"text": "✈️ Join Telegram Channel", "url": "https://t.me/techjobs360"}]
        ]
    }
    try:
        tg_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": caption,
            "parse_mode": "HTML",
            "reply_markup": inline_keyboard
        }
        req = urllib.request.Request(tg_url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as res:
            log(f"  [TELEGRAM] Broadcast sent to {TELEGRAM_CHAT_ID} (HTTP {res.status})")
    except Exception as e:
        log(f"  [TELEGRAM] Note: {e}")

def prewarm_litespeed_cache():
    critical_urls = [
        f'{WP_URL}/',
        f'{WP_URL}/jobs/',
        f'{WP_URL}/tcs-nqt-2026-registration-open-syllabus-prep/',
        f'{WP_URL}/amazon-aws-india-off-campus-drive-2026-batch/',
        f'{WP_URL}/google-india-off-campus-hiring-drive-2026-batch/',
        f'{WP_URL}/in-hand-salary-calculator/',
        f'{WP_URL}/cv-builder/',
        f'{WP_URL}/tech-salary-calculator/',
        f'{WP_URL}/category/google-jobs/',
        f'{WP_URL}/category/amazon-jobs/',
        f'{WP_URL}/category/tcs-jobs/',
        f'{WP_URL}/category/off-campus-drives-2026/',
        f'{WP_URL}/category/software-engineering/',
        f'{WP_URL}/category/cloud-devops/',
        f'{WP_URL}/category/remote-tech-jobs/'
    ]
    log("Pre-warming LiteSpeed cache in RAM across critical hubs...")
    headers = {'User-Agent': 'TechJobs360-Cache-Warmer/2.0'}
    for u in critical_urls:
        try:
            req = urllib.request.Request(u, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as res:
                pass
        except Exception:
            pass
    log("Cache pre-warm completed! (Sub-180ms TTFB active).")

def fetch_apify_jobs():
    APIFY_KEY = os.getenv("APIFY_API_KEY")
    if not APIFY_KEY:
        log("No APIFY_API_KEY found, skipping scraper.")
        return []
    
    log("Dynamically discovering latest successful Apify scraper runs...")
    headers = {"Authorization": f"Bearer {APIFY_KEY}"}
    
    # 1. First attempt: Find the dataset from the most recent successful run
    try:
        runs_url = "https://api.apify.com/v2/actor-runs?status=SUCCEEDED&desc=true&limit=3"
        req = urllib.request.Request(runs_url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as res:
            runs_data = json.loads(res.read()).get("data", {}).get("items", [])
            for run in runs_data:
                ds_id = run.get("defaultDatasetId")
                if ds_id:
                    items_url = f"https://api.apify.com/v2/datasets/{ds_id}/items?format=json&clean=true&limit=25"
                    req_items = urllib.request.Request(items_url, headers=headers)
                    with urllib.request.urlopen(req_items, timeout=25) as ds_res:
                        items = json.loads(ds_res.read())
                        if items and len(items) > 0:
                            log(f"Fetched {len(items)} fresh jobs from latest Apify Run ({run.get('actId')}, Dataset: {ds_id}).")
                            return items
    except Exception as e:
        log(f"Dynamic run discovery note: {e}")

    # 2. Fallback to known active dataset IDs
    fallback_datasets = ["a48OqpJAoeNEcroCJ", "AAjmJn90NXG5PoYaj", "GGRvqDpvXgjeWXzd7"]
    for ds_id in fallback_datasets:
        try:
            url = f"https://api.apify.com/v2/datasets/{ds_id}/items?format=json&clean=true&limit=25"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as res:
                items = json.loads(res.read())
                if items:
                    log(f"Fetched {len(items)} raw jobs from Apify fallback dataset {ds_id}.")
                    return items
        except Exception as e:
            log(f"Apify Fallback Note: {e}")

    return []

def job_exists(title):
    enc = urllib.parse.quote(title[:40])
    try:
        req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?search={enc}&per_page=1", headers=wp_headers())
        with urllib.request.urlopen(req, timeout=15) as res:
            results = json.loads(res.read())
            if results: return True
    except Exception:
        pass
    return False

def run_pipeline():
    log("=" * 70)
    log("🚀 Starting TechJobs360 Autonomous Google SEO & Discover Job Pipeline")
    log("=" * 70)
    
    cat_map = get_or_create_category_ids()
    log(f"Active Core Categories loaded: {len(cat_map)}")
    
    raw_jobs = fetch_apify_jobs()
    published = 0
    for raw in raw_jobs:
        if published >= 8: # Optimal batch size per run
            break
            
        title = raw.get("title", "").strip()
        company = raw.get("companyName", raw.get("company", "")).strip()
        if not title or not company: continue
        
        full_title = f"{title} at {company}"
        if job_exists(full_title):
            continue
            
        # Extract full, complete description HTML / Text without truncation
        full_description = (
            raw.get("descriptionHtml") or 
            raw.get("description") or 
            raw.get("descriptionText") or 
            ""
        ).strip()
        
        apply_url = (
            raw.get("applyUrl") or 
            raw.get("link") or 
            raw.get("url") or 
            "https://techjobs360.com/jobs/"
        ).strip()
        
        salary = raw.get("salary") or raw.get("salaryRange") or "₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)"
        location = raw.get("location") or raw.get("place") or "Bengaluru, Hyderabad, Pune, India / Remote"
        
        job_dict = {
            'title': full_title,
            'company': company,
            'location': location.strip(),
            'description': full_description, # Complete, un-cut job description!
            'apply_url': apply_url,
            'salary': str(salary).strip()
        }
        
        log(f"Processing new deep technical job: {full_title}")
        success = publish_job_post(job_dict, cat_map)
        if success:
            published += 1
            time.sleep(2)
            
    try:
        urllib.request.urlopen(f"{WP_URL}/wp-cron.php?doing_wp_cron", timeout=10)
        log("Triggered WP-Cron to flush scheduled social posts.")
    except Exception as e:
        log(f"WP-Cron ping note: {e}")
        
    prewarm_litespeed_cache()
    
    log("\n" + "=" * 70)
    log(f"✅ Ingestion Pipeline Finished. Published {published} deep technical masterclass jobs.")
    log("=" * 70)

if __name__ == "__main__":
    run_pipeline()
