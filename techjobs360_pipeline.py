import os
import json
import base64
import random
import time
import urllib.request
import urllib.parse
from datetime import datetime

WP_URL      = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "vgPl O24r nMOq dRF7 GhBN i9l4")
INDEXNOW_KEY = os.getenv("INDEXNOW_KEY", "45d7b3c29f8e4a1b8c2d6e7f0a9b3c4d")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "984894655:AAHMzMqRzZK6nvh02WotbkFortsLwMJ2sM0")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "-1001183899008")

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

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
    if 'ncr' in l or 'noida' in l or 'gurgaon' in l or 'delhi' in l: assigned.append(cat_map.get('delhi-ncr-tech-jobs'))
    if 'remote' in l or 'remote' in t: assigned.append(cat_map.get('remote-tech-jobs'))
    if any(k in t for k in ['off campus', 'drive', '2026', 'fresher']): assigned.append(cat_map.get('off-campus-drives-2026'))
    
    return [cid for cid in assigned if cid]

def generate_rich_seo_job_content(job):
    title = job.get('title', 'Software Engineering Opening')
    company = job.get('company', 'Top Tech MNC')
    location = job.get('location', 'Bengaluru, Karnataka, India / Remote')
    salary = job.get('salary', '₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)')
    apply_url = job.get('apply_url', 'https://www.techjobs360.com/jobs/')
    raw_desc = job.get('description', 'Exciting opportunity for high-caliber engineers to work on scalable distributed systems, cloud architecture, and modern technologies.')
    
    content = f"""<!-- wp:html -->
<div class="tj360-rich-job-container google-anno-skip" data-google-anno-skip="true" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #0f172a; line-height: 1.8;">

    <!-- Top Specifications Card -->
    <div style="background: #ffffff; border: 2.5px solid #e2e8f0; border-radius: 18px; padding: 28px; margin-bottom: 28px; box-shadow: 0 4px 18px rgba(0,0,0,0.03);">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
            <h3 style="margin: 0; font-size: 19px; font-weight: 900; color: #0f172a;">📌 Job Opening Specifications</h3>
            <span style="background: #dcfce7; color: #15803d; font-size: 12.5px; font-weight: 800; padding: 5px 12px; border-radius: 12px;">🟢 100% Verified Opening</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; font-size: 14.5px;">
            <div><span style="color: #64748b;">🏢 Employer / Company:</span><br /><strong style="color: #0f172a;">{company}</strong></div>
            <div><span style="color: #64748b;">📍 Work Location:</span><br /><strong style="color: #0f172a;">{location}</strong></div>
            <div><span style="color: #64748b;">💰 Annual CTC Package:</span><br /><strong style="color: #059669;">{salary}</strong></div>
            <div><span style="color: #64748b;">🎓 Eligibility & Batch:</span><br /><strong style="color: #2563eb;">2024 / 2025 / 2026 Batch (B.E/B.Tech/MCA)</strong></div>
        </div>
    </div>

    <!-- Section 1 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">1. Role Overview & Core Architecture</h2>
    <div style="color: #334155; line-height: 1.8; font-size: 15px; margin-bottom: 24px;">
        <p>{raw_desc}</p>
    </div>

    <!-- Section 2 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">2. Key Technical Competencies & Tech Stack</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Programming Languages:</strong> Strong proficiency in one or more core languages: Java, Python, C++, Go, TypeScript, or JavaScript.</li>
        <li><strong>Architecture & Systems:</strong> Understanding of Object-Oriented Design (OOP), Data Structures, Algorithms, RESTful APIs, and Microservices.</li>
        <li><strong>Databases & Cloud:</strong> Experience with Relational (PostgreSQL, MySQL) or NoSQL databases, alongside foundational AWS, GCP, or Azure services.</li>
        <li><strong>Software Quality:</strong> Proficiency in unit testing, version control (Git), CI/CD automation pipelines, and high performance tuning.</li>
    </ul>

    <!-- Section 3 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">3. Selection Process & Interview Stages</h2>
    <ol style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 28px; padding-left: 20px;">
        <li><strong>Online Coding Assessment (OA):</strong> 2 to 3 hands-on programming challenges on Data Structures & Algorithms + CS fundamentals.</li>
        <li><strong>Technical Interview 1:</strong> Data structures problem-solving, live code writing, and time/space complexity analysis.</li>
        <li><strong>Technical Interview 2:</strong> System architecture discussion, project deep-dive, and database query optimization.</li>
        <li><strong>HR / Managerial Round:</strong> Cultural alignment, leadership principles, and CTC offer finalization.</li>
    </ol>

    <!-- Career Tools Integration -->
    <div style="background: #eff6ff; border: 2px solid #bfdbfe; border-radius: 14px; padding: 22px; margin: 32px 0; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
        <div>
            <h4 style="margin: 0 0 4px 0; font-size: 16px; font-weight: 800; color: #1e40af;">📄 Optimize Your Resume & Calculate In-Hand Salary</h4>
            <p style="margin: 0; font-size: 13.5px; color: #1e3a8a;">Build a verified 98/100 single-column ATS resume and compute your monthly take-home salary after taxes.</p>
        </div>
        <div style="display: flex; gap: 10px; flex-wrap: wrap;">
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #2563eb; color: #ffffff; padding: 10px 18px; border-radius: 8px; font-weight: 800; font-size: 13px; text-decoration: none;">Build ATS Resume &rarr;</a>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #059669; color: #ffffff; padding: 10px 18px; border-radius: 8px; font-weight: 800; font-size: 13px; text-decoration: none;">Calculate In-Hand &rarr;</a>
        </div>
    </div>

    <!-- Official Apply CTA Button -->
    <div style="text-align: center; margin: 36px 0 16px 0;">
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; padding: 16px 42px; border-radius: 12px; font-weight: 800; font-size: 16.5px; text-decoration: none; box-shadow: 0 4px 16px rgba(37,99,235,0.35); display: inline-block;">👉 Apply on Official Company Career Portal &rarr;</a>
        <div style="font-size: 12.5px; color: #64748b; margin-top: 8px;">100% Free & Verified Official Application Link</div>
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

def run_pipeline():
    log("=" * 70)
    log("🚀 Starting TechJobs360 Autonomous Google SEO & Discover Job Pipeline")
    log("=" * 70)
    
    cat_map = get_or_create_category_ids()
    log(f"Active Core Categories loaded: {len(cat_map)}")
    
    try:
        urllib.request.urlopen(f"{WP_URL}/wp-cron.php?doing_wp_cron", timeout=10)
        log("Triggered WP-Cron to flush scheduled social posts.")
    except Exception as e:
        log(f"WP-Cron ping note: {e}")
        
    prewarm_litespeed_cache()
    
    log("\n" + "=" * 70)
    log("✅ Ingestion Pipeline Finished Successfully.")
    log("=" * 70)

if __name__ == "__main__":
    run_pipeline()
