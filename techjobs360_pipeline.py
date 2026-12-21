import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
import json
import base64
import random
from datetime import datetime
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_file):
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip("\"'"))

WP_URL      = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").strip()
WP_USERNAME = (os.getenv("TECHJOBS_WP_USERNAME") or "admin").strip()
# No fallback: a password written here is readable by anyone with the repo.
WP_APP_PASS = (os.getenv("TECHJOBS_WP_APP_PASSWORD") or "").strip()
INDEXNOW_KEY = (os.getenv("INDEXNOW_KEY") or "45d7b3c29f8e4a1b8c2d6e7f0a9b3c4d").strip()

def log(msg):
    try:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)
    except UnicodeEncodeError:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg.encode('ascii', 'ignore').decode('ascii')}", flush=True)

def wp_headers():
    creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
    return {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    }

# Core Category Slugs for 3-Tier Multi-Taxonomy Mapping (Benchmarked)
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
    'product-tech-operations': 'Product & Tech Operations',
    'bangalore-tech-jobs': 'Bangalore Tech Jobs',
    'hyderabad-tech-jobs': 'Hyderabad Tech Jobs',
    'pune-tech-jobs': 'Pune Tech Jobs',
    'delhi-ncr-tech-jobs': 'Delhi NCR Tech Jobs',
    'mumbai-tech-jobs': 'Mumbai Tech Jobs',
    'remote-tech-jobs': 'Remote Tech Jobs',
    'off-campus-drives-2026': 'Off-Campus Drives 2026',
    'career-guide': 'Career Guide'
}

CORE_CATEGORY_MAP = {
    "accenture-jobs": 629,
    "amazon-jobs": 628,
    "android-mobile-developer": 741,
    "backend-developer": 657,
    "bangalore-tech-jobs": 668,
    "capgemini-jobs": 640,
    "career-guide": 245,
    "cisco-jobs": 624,
    "cloud-devops": 739,
    "cognizant-jobs": 626,
    "data-science-ai": 740,
    "delhi-ncr-tech-jobs": 743,
    "frontend-developer": 656,
    "full-stack-developer": 655,
    "google-jobs": 642,
    "harman-jobs": 736,
    "hyderabad-tech-jobs": 669,
    "infosys-jobs": 632,
    "mnc-tech-jobs": 737,
    "mumbai-tech-jobs": 772,
    "off-campus-drives-2026": 744,
    "oracle-jobs": 644,
    "product-tech-operations": 786,
    "pune-tech-jobs": 742,
    "qa-automation-testing": 660,
    "remote-tech-jobs": 663,
    "software-engineering": 738,
    "tcs-jobs": 631,
    "wipro-jobs": 630
}

def get_or_create_category_ids():
    return CORE_CATEGORY_MAP.copy()

def resolve_job_categories(title, company, location, cat_map):
    t = str(title).lower()
    c = str(company).lower()
    l = str(location).lower()
    
    # 1. Primary Role Track (Strictly Single - Benchmarked)
    role_cat = None
    
    ops_keywords = [
        'customer success', 'operations manager', 'government relations', 'thought leadership',
        'account executive', 'product manager', 'product platform', 'business analyst',
        'program manager', 'sales manager', 'delivery centre', 'solution sales', 'technical writer'
    ]
    if any(k in t for k in ops_keywords):
        role_cat = cat_map.get('product-tech-operations')
    elif any(k in t for k in ['sdet', 'qa', 'test', 'quality assurance', 'automation engineer in test']):
        role_cat = cat_map.get('qa-automation-testing')
    elif any(k in t for k in ['devops', 'sre', 'site reliability', 'cloud engineer', 'cloud architect', 'kubernetes', 'infrastructure']):
        role_cat = cat_map.get('cloud-devops')
    elif any(k in t for k in ['data scientist', 'data engineer', 'machine learning', 'ai engineer', 'analytics', 'big data', 'nlp']):
        role_cat = cat_map.get('data-science-ai')
    elif any(k in t for k in ['android', 'ios', 'mobile developer', 'flutter', 'react native']):
        role_cat = cat_map.get('android-mobile-developer')
    elif 'full stack' in t or 'fullstack' in t:
        role_cat = cat_map.get('full-stack-developer')
    elif any(k in t for k in ['frontend', 'front end', 'react developer', 'angular developer', 'vue developer', 'ui developer']):
        role_cat = cat_map.get('frontend-developer')
    elif any(k in t for k in ['backend', 'back end', 'golang', 'java developer', 'python developer', 'node developer']):
        role_cat = cat_map.get('backend-developer')
    else:
        role_cat = cat_map.get('software-engineering')

    # 2. Location & Remote Work-Mode Tracks
    loc_cats = []
    is_remote = any(k in l or k in t for k in ['remote', 'work from home', 'wfh', 'telecommute', 'anywhere in india', 'homeoffice', 'virtual'])
    if is_remote and cat_map.get('remote-tech-jobs'):
        loc_cats.append(cat_map.get('remote-tech-jobs'))

    if 'bangalore' in l or 'bengaluru' in l or 'bangalore' in t or 'bengaluru' in t:
        loc_cats.append(cat_map.get('bangalore-tech-jobs'))
    elif 'hyderabad' in l or 'hyderabad' in t:
        loc_cats.append(cat_map.get('hyderabad-tech-jobs'))
    elif 'pune' in l or 'pune' in t:
        loc_cats.append(cat_map.get('pune-tech-jobs'))
    elif 'ncr' in l or 'noida' in l or 'gurgaon' in l or 'delhi' in l or 'noida' in t:
        loc_cats.append(cat_map.get('delhi-ncr-tech-jobs'))
    elif 'mumbai' in l or 'mumbai' in t:
        loc_cats.append(cat_map.get('mumbai-tech-jobs'))
    elif not is_remote:
        if any(k in t for k in ['off campus', 'drive', '2026', 'fresher']):
            loc_cats.append(cat_map.get('off-campus-drives-2026'))
        else:
            loc_cats.append(cat_map.get('mnc-tech-jobs'))

    # 3. Optional Company Specific Hub
    company_cat = None
    if 'tata consultancy' in c or 'tcs' in c: company_cat = cat_map.get('tcs-jobs')
    elif 'infosys' in c: company_cat = cat_map.get('infosys-jobs')
    elif 'cognizant' in c: company_cat = cat_map.get('cognizant-jobs')
    elif 'harman' in c: company_cat = cat_map.get('harman-jobs')
    elif 'google' in c: company_cat = cat_map.get('google-jobs')
    elif 'amazon' in c or 'aws' in c: company_cat = cat_map.get('amazon-jobs')
    elif 'accenture' in c: company_cat = cat_map.get('accenture-jobs')
    elif 'wipro' in c: company_cat = cat_map.get('wipro-jobs')
    elif 'capgemini' in c: company_cat = cat_map.get('capgemini-jobs')
    elif 'cisco' in c: company_cat = cat_map.get('cisco-jobs')
    elif 'oracle' in c: company_cat = cat_map.get('oracle-jobs')

    assigned = [role_cat] + loc_cats
    if company_cat:
        assigned.append(company_cat)

    return list(set(cid for cid in assigned if cid))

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

import html
import re

def sanitize_job_input(text):
    if not text:
        return ""
    cleaned = str(text)
    for _ in range(3):
        if "&lt;" in cleaned or "&gt;" in cleaned or "&amp;" in cleaned:
            cleaned = html.unescape(cleaned)
        else:
            break
    cleaned = re.sub(r'data-path-to-node="[^"]*"', '', cleaned)
    cleaned = re.sub(r'data-index-in-node="[^"]*"', '', cleaned)
    cleaned = re.sub(r'data-turn-source-index="[^"]*"', '', cleaned)
    cleaned = re.sub(r'id="model-response-[^"]*"', '', cleaned)
    cleaned = re.sub(r'class="[^"]*luminous[^"]*"', '', cleaned)
    cleaned = re.sub(r'class="[^"]*citation[^"]*"', '', cleaned)
    cleaned = re.sub(r'<sup class="superscript"[^>]*>.*?</sup>', '', cleaned)
    cleaned = re.sub(r'<div class="source-inline-chip-container[^"]*">.*?</div>', '', cleaned)
    cleaned = re.sub(r'#LI-[A-Za-z0-9_-]+', '', cleaned)
    cleaned = re.sub(r'#LI_[A-Za-z0-9_-]+', '', cleaned)
    cleaned = re.sub(r'#P\d+_\d+', '', cleaned)
    cleaned = re.sub(r'<p style="color:\s*white;?">.*?</p>', '', cleaned, flags=re.IGNORECASE)
    # Strip micro font sizes, awkward italics, and inline fonts
    cleaned = re.sub(r'font-size:\s*[0-9]+(?:\.[0-9]+)?(?:pt|px);?', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'font-style:\s*italic;?', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'font-family:\s*[^;"]+;?', '', cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace('&nbsp;', ' ').replace('\xa0', ' ')
    cleaned = re.sub(r'<p>\s*</p>', '', cleaned)
    cleaned = re.sub(r'<div>\s*</div>', '', cleaned)
    cleaned = re.sub(r'<br\s*/?>\s*<br\s*/?>', '<br>', cleaned)
    cleaned = cleaned.replace('style=""', '').replace('style=" "', '')
    return cleaned.strip()

from deep_job_masterclass_engine import generate_3000_word_job_guide

# Shown when the source gives no salary. The pipeline used to print an invented
# "₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)" for every such job, and fixed
# made-up ranges per company for the direct ATS boards. A salary on a job page
# must come from the employer: anything else misleads applicants and is the kind
# of misrepresentation Google's job posting policy excludes.
NOT_DISCLOSED = "Not disclosed by employer"


def generate_rich_seo_job_content(job):
    title = sanitize_job_input(job.get('title', 'Software Engineering Opening'))
    company = sanitize_job_input(job.get('company', 'Top Tech MNC'))
    location = sanitize_job_input(job.get('location', 'Bengaluru, Karnataka, India / Remote'))
    salary = sanitize_job_input(job.get('salary') or NOT_DISCLOSED)
    apply_url = job.get('apply_url', 'https://www.techjobs360.com/jobs/')
    raw_desc = sanitize_job_input(job.get('description', 'Exciting opportunity for high-caliber engineers.'))
    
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
<div class="tj360-rich-job-container" style="color: #334155; line-height: 1.75; font-size: 16px;">
    <style>
        @media (max-width: 768px) {{
            .ast-container {{ padding-left: 8px !important; padding-right: 8px !important; }}
            .ast-separate-container .ast-article-single, .ast-separate-container .ast-article-post {{
                padding: 12px !important; margin: 0 !important;
            }}
            .tj360-rich-job-container {{ margin-top: 0 !important; padding-top: 0 !important; }}
            .tj360-spec-card, .tj360-tools-box, .tj360-verdict-box {{ padding: 16px !important; }}
            .tj360-rich-job-container h2 {{ font-size: 19px !important; margin: 22px 0 10px 0 !important; }}
        }}
        .tj360-spec-card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 22px; margin-bottom: 26px; box-shadow: 0 1px 4px rgba(0,0,0,0.03); }}
        .tj360-verdict-box {{ background: #f8fafc; border-left: 3px solid #2563eb; padding: 18px 20px; color: #334155; line-height: 1.75; font-size: 15px; margin-bottom: 22px; border-radius: 0 8px 8px 0; }}
        .tj360-tools-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin: 30px 0; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px; }}
        .tj360-cta-btn {{ background: #0f172a; color: #ffffff !important; padding: 14px 32px; border-radius: 8px; font-weight: 600; font-size: 15.5px; text-decoration: none; display: inline-block; text-align: center; width: 100%; box-sizing: border-box; max-width: 380px; transition: background 0.15s ease; }}
        .tj360-cta-btn:hover {{ background: #2563eb; color: #ffffff !important; }}
        .tj360-rich-job-container h2 {{ font-size: 20px; font-weight: 700; color: #0f172a; margin: 28px 0 12px 0; border-bottom: 1px solid #f1f5f9; padding-bottom: 8px; letter-spacing: -0.015em; }}
    </style>

    <!-- Top Specifications Card -->
    <div class="tj360-spec-card google-anno-skip" data-google-anno-skip="true">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; border-bottom: 1px solid #f1f5f9; padding-bottom: 12px;">
            <h3 style="margin: 0; font-size: 17px; font-weight: 700; color: #0f172a;">Role Overview &amp; Key Details</h3>
            <span style="background: #f0fdf4; color: #166534; font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 6px; border: 1px solid #bbf7d0;">Verified Opening</span>
        </div>
        <div class="tj360-spec-grid google-anno-skip" data-google-anno-skip="true" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; font-size: 14px;">
            <div><span style="color: #64748b; font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.4px; font-weight: 600;">Company</span><br /><strong style="color: #0f172a; font-weight: 700; font-size: 15px;">{company}</strong></div>
            <div><span style="color: #64748b; font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.4px; font-weight: 600;">Location</span><br /><strong style="color: #0f172a; font-weight: 700; font-size: 15px;">{location}</strong></div>
            <div><span style="color: #64748b; font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.4px; font-weight: 600;">Salary / CTC</span><br /><strong style="color: #059669; font-weight: 700; font-size: 15px;">{salary}</strong></div>
            <div><span style="color: #64748b; font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.4px; font-weight: 600;">Target Experience</span><br /><strong style="color: #0f172a; font-weight: 700; font-size: 15px;">2024 / 2025 / 2026 Batch</strong></div>
        </div>
    </div>

    <!-- Section 1 -->
    <h2>Official Job Description &amp; Scope</h2>
    <div style="color: #334155; line-height: 1.75; font-size: 15.5px; margin-bottom: 24px;">
        <p>{raw_desc}</p>
    </div>

    {ai_content}

    <!-- Career Suite Tools Integration -->
    <div class="tj360-tools-box google-anno-skip" data-google-anno-skip="true">
        <div style="flex: 1 1 280px;">
            <h4 style="margin: 0 0 4px 0; font-size: 15px; font-weight: 700; color: #0f172a;">Application Tools</h4>
            <p style="margin: 0; font-size: 13.5px; color: #64748b; line-height: 1.5;">Check estimated take-home pay or create a tailored ATS resume for this role.</p>
        </div>
        <div style="display: flex; gap: 8px; flex-wrap: wrap;">
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #ffffff; border: 1px solid #cbd5e1; color: #0f172a; padding: 8px 14px; border-radius: 6px; font-weight: 600; font-size: 13px; text-decoration: none;">Resume Builder &rarr;</a>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #ffffff; border: 1px solid #cbd5e1; color: #0f172a; padding: 8px 14px; border-radius: 6px; font-weight: 600; font-size: 13px; text-decoration: none;">Salary Calculator &rarr;</a>
        </div>
    </div>

    <!-- Official Apply CTA Button -->
    <div class="tj-apply google-anno-skip" data-google-anno-skip="true" style="text-align: center; margin: 32px 0 16px 0; width: 100%;">
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" class="tj360-cta-btn">Apply on Company Website &rarr;</a>
        <div style="font-size: 12.5px; color: #64748b; margin-top: 8px;">Applications are processed directly through the official employer portal.</div>
    </div>

</div>
<!-- /wp:html -->"""
    return content

def attach_featured_card(post_id, company, title):
    """The company's 1200x675 card media ID; attached to post_id when one is given."""
    try:
        from generate_discover_brand_logo import generate_discover_brand_card, resolve_brand
        brand_info = resolve_brand(company)
        comp_clean = brand_info["name"]
        slug = re.sub(r'[^a-zA-Z0-9]+', '-', comp_clean).strip('-').lower()
        
        filename = f"discover-hero-{slug}.jpg"
        
        # Check if 1200x675 media already exists for this company
        search_url = f"{WP_URL}/wp-json/wp/v2/media?search={slug}&per_page=5"
        req_search = urllib.request.Request(search_url, headers=wp_headers())
        media_id = None
        try:
            with urllib.request.urlopen(req_search, timeout=10) as s_res:
                items = json.loads(s_res.read().decode())
                for item in items:
                    src = item.get("source_url", "")
                    details = item.get("media_details", {})
                    if filename in src and details.get("width") == 1200:
                        media_id = item["id"]
                        log(f"  [DISCOVER CARD] Reusing brand asset Media ID {media_id} for {company}")
                        break
        except Exception:
            pass
            
        if not media_id:
            local_path = f"discover_{slug}_{post_id}.jpg"
            generate_discover_brand_card(comp_clean, output_path=local_path)
            
            with open(local_path, "rb") as f:
                img_data = f.read()
                
            headers = {
                "Authorization": wp_headers()["Authorization"],
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Type": "image/jpeg",
                "User-Agent": "Mozilla/5.0"
            }
            m_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_data, headers=headers, method="POST")
            with urllib.request.urlopen(m_req, timeout=15) as m_resp:
                media_data = json.loads(m_resp.read().decode())
                media_id = media_data.get("id")
                
            if os.path.exists(local_path):
                os.remove(local_path)
                
        if media_id and post_id:
            u_req = urllib.request.Request(
                f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
                data=json.dumps({"featured_media": media_id}).encode('utf-8'),
                headers=wp_headers(),
                method="POST"
            )
            with urllib.request.urlopen(u_req, timeout=25) as u_resp:
                log(f"  [DISCOVER CARD] Attached 1200x675 Media ID {media_id} to Post {post_id}")
        return media_id
    except Exception as e:
        log(f"  [CARD NOTE] {e}")
        return None

# Core engineering roles (civil, electrical, mechanical, process...) live under
# the "Core Engineering" job category (id 403) and its discipline children, so
# /jobs/ keeps software roles and core roles apart. Arun chose on 2026-10-18 to
# keep these roles in their own section rather than filter them out.
CORE_ENGINEERING_CATEGORIES = [
    # (title pattern, job-categories term id)
    (r"\b(civil|structural|geotechnical|construction (engineer|manager)|site engineer|surveyor|facade)\b", 810),  # Civil & Structural
    (r"\b(electrical|electricals|substation|power systems?|transmission line|instrumentation|hardware (design )?engineer)\b", 779),             # Electrical & Electronics
    (r"\b(chemical|process (design |safety )?engineer|piping|manufacturing|production engineer|plant engineer|"
     r"maintenance|welding|metallurg\w*|rotating equipment|static equipment|boiler|qa/qc|qc engineer|quality control)\b", 812),  # Process & Manufacturing
    (r"\b(oil (and|&) gas|refinery|renewable|solar|wind|turbine|hydrogen)\b", 791),                                 # Energy & Renewables
    (r"\b(mechanical|hvac|mep|tool design|stress engineer|cad engineer|design engineer|automotive|aerospace|simulation engineer|fea|cae)\b", 263), # Mechanical Engineering
    (r"\b(project engineer|planning engineer|commissioning|procurement engineer|estimation engineer|cost engineer|"
     r"hse|ehs|safety engineer|layout engineer)\b", 403),                                                            # Core Engineering (general)
]
_SOFTWARE_TITLE = re.compile(
    r"\b(software|developer|data|cloud|devops|front ?end|back ?end|full ?stack|sdet|automation test|test automation|"
    r"qa automation|sap|salesforce|java|python|\.net|react|android|ios|machine learning|ml engineer|cyber|"
    r"network engineer|firmware|embedded|it support|servicenow|database|sre|kubernetes)\b")


def core_engineering_category(title_lower):
    """Return the core-engineering job category id for a title, or None for software/IT roles."""
    if _SOFTWARE_TITLE.search(title_lower):
        return None
    for pattern, term_id in CORE_ENGINEERING_CATEGORIES:
        if re.search(pattern, title_lower):
            return term_id
    return None


def publish_wp_job_manager_listing(job, post_url, media_id, content):
    """Publish the role directly to WP Job Manager (used by JobScout theme homepage & /jobs/)."""
    try:
        title = html.unescape(sanitize_job_input(job['title'])).replace('&#8211;', '–').replace('&#038;', '&').strip()
        company = html.unescape(sanitize_job_input(job.get('company', 'Top Tech MNC'))).strip()
        location = html.unescape(sanitize_job_input(job.get('location', 'Bengaluru, Karnataka, India'))).strip()
        apply_url = job.get('apply_url') or post_url
        
        full_title = f"{title} at {company}" if " at " not in title else title
        
        # Taxonomy mapping. Match on the title only, with word boundaries:
        # the old substring test on title + location sent every Chennai job
        # ("chenn-ai") and every maintenance role ("mainten-ai-nce") to Data
        # Science & AI, and every quality engineer to QA & Testing.
        t_low = full_title.lower()
        has = lambda pattern: re.search(pattern, t_low) is not None
        cat_id = core_engineering_category(t_low)
        if has(r"\b(engineering manager|manager,? engineering|head of engineering|director,? engineering|"
               r"director of engineering|vp,? (of )?engineering|engineering director|engineering lead manager)\b"):
            cat_id = 397  # Engineering Management (no new jobs since Nov; 11 Dec 2026)
        elif cat_id:
            pass
        elif has(r"\b(ai|ml|machine learning|data scien\w*|data engineer\w*|deep learning|genai)\b"):
            cat_id = 84
        elif has(r"\b(cloud|devops|sre|site reliability|infrastructure|kubernetes)\b"):
            cat_id = 85
        elif has(r"\b(full ?stack)\b"):
            cat_id = 87
        elif has(r"\b(back ?end|java|golang|python|node(\.js)?)\b"):
            cat_id = 80
        elif has(r"\b(front ?end|react|angular|ui/ux|web developer)\b"):
            cat_id = 83
        elif has(r"\b(qa|qe|sdet|testing|tester|test automation|quality assurance)\b"):
            cat_id = 71
        elif has(r"\b(product manager|product management)\b"):
            cat_id = 809
        else:
            cat_id = 62  # Software Engineering
            
        type_id = 2 # Full Time
        if "remote" in t_low:
            type_id = 51
        elif "intern" in t_low:
            type_id = 6
        elif any(k in t_low for k in ["fresher", "graduate", "trainee"]):
            type_id = 784
            
        is_remote = 1 if "remote" in t_low else 0
        
        jl_payload = {
            "title": full_title,
            "content": content,
            "status": "publish",
            "featured_media": media_id or 0,
            "job-categories": [cat_id],
            "job-types": [type_id],
            "meta": {
                "_company_name": company,
                "_job_location": location,
                "_application": apply_url,
                "_remote_position": is_remote,
                "_filled": 0,
                "_featured": 0
            }
        }
        
        req = urllib.request.Request(
            f"{WP_URL}/?rest_route=/wp/v2/job-listings",
            data=json.dumps(jl_payload).encode('utf-8'),
            headers=wp_headers(),
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=30) as res:
            res_data = json.loads(res.read())
            log(f"  [JOB LISTING] Published ID {res_data.get('id')} to WP Job Manager (Theme Homepage & /jobs/)")
            return res_data.get('link')
    except Exception as e:
        log(f"  [JOB LISTING NOTE] {e}")
    return None

def publish_job_post(job, cat_map):
    title = html.unescape(sanitize_job_input(job['title'])).replace('&#8211;', '–').replace('&#038;', '&').strip()
    title = re.sub(r',([^\s])', r', \1', title)
    company = html.unescape(sanitize_job_input(job.get('company', 'Top Tech MNC'))).strip()
    location = html.unescape(sanitize_job_input(job.get('location', 'Bengaluru, Karnataka, India'))).strip()
    salary = job.get('salary') or NOT_DISCLOSED
    
    if not job.get('apply_url'):
        log(f"  [SKIP] No apply URL: {title} at {company}")
        return False
    content = generate_rich_seo_job_content(job)
    
    # Jobs go to WP Job Manager only. Until 22 Nov 2026 each job was also
    # published as a blog post, which filled the home page's "Latest Articles"
    # with job titles; Arun: "don't make job articles from jobs". Articles are
    # career guides (career_articles.py); jobs live on /jobs/.
    media_id = attach_featured_card(None, company, title)
    listing_url = publish_wp_job_manager_listing(job, None, media_id, content)
    if not listing_url:
        return False
    log(f"  [OK] Published job listing -> {listing_url}")
    EXISTING_POST_TITLES.add(_clean_title(title))
    EXISTING_APPLY_URLS.add(_clean_url(job['apply_url']))
    submit_to_indexnow(listing_url)
    return True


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

def apify_key():
    return (os.getenv("APIFY_API_KEY") or "").strip()


def fetch_apify_jobs():
    APIFY_KEY = apify_key()
    if not APIFY_KEY:
        log("No APIFY_API_KEY found, skipping scraper.")
        return []
    
    log("Dynamically discovering latest successful Apify scraper runs...")
    headers = {"Authorization": f"Bearer {APIFY_KEY}"}
    
    all_candidates = []
    seen_identifiers = set()
    
    # 1. First attempt: Find datasets from recent successful runs
    try:
        runs_url = "https://api.apify.com/v2/actor-runs?status=SUCCEEDED&desc=true&limit=6"
        req = urllib.request.Request(runs_url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as res:
            runs_data = json.loads(res.read()).get("data", {}).get("items", [])
            for run in runs_data:
                ds_id = run.get("defaultDatasetId")
                if ds_id:
                    # Read the whole dataset: the daily LinkedIn run returns ~150 jobs and
                    # limit=50 only ever saw the first third (mostly yesterday's repeats).
                    items_url = f"https://api.apify.com/v2/datasets/{ds_id}/items?format=json&clean=true&limit=250"
                    req_items = urllib.request.Request(items_url, headers=headers)
                    try:
                        with urllib.request.urlopen(req_items, timeout=25) as ds_res:
                            items = json.loads(ds_res.read())
                            if items and isinstance(items, list):
                                for it in items:
                                    # Other actors run on this account too; skip rows that aren't jobs.
                                    if not isinstance(it, dict) or not it.get("title") or not (it.get("companyName") or it.get("company") or it.get("organization")):
                                        continue
                                    ident = (it.get("url") or it.get("applyUrl") or it.get("title") or "")
                                    if ident and ident not in seen_identifiers:
                                        seen_identifiers.add(ident)
                                        all_candidates.append(it)
                                log(f"Fetched {len(items)} items from Apify Run {run.get('id')} (Dataset: {ds_id}). Cumulative candidates: {len(all_candidates)}")
                    except Exception as e:
                        log(f"Dataset fetch note for {ds_id}: {e}")
                if len(all_candidates) >= 300:
                    break
        if all_candidates:
            return all_candidates
    except Exception as e:
        log(f"Dynamic run discovery note: {e}")
        if "401" in str(e):
            print("::warning::Apify rejected APIFY_API_KEY (401). Update the GitHub secret, then run site_ops apify-sync.")

    # 2. Fallback to known active dataset IDs
    fallback_datasets = ["PGcHmqAtJWc79u8b2", "a48OqpJAoeNEcroCJ", "AAjmJn90NXG5PoYaj", "GGRvqDpvXgjeWXzd7"]
    for ds_id in fallback_datasets:
        try:
            url = f"https://api.apify.com/v2/datasets/{ds_id}/items?format=json&clean=true&limit=50"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as res:
                items = json.loads(res.read())
                if items:
                    for it in items:
                        ident = (it.get("url") or it.get("applyUrl") or it.get("title") or "")
                        if ident and ident not in seen_identifiers:
                            seen_identifiers.add(ident)
                            all_candidates.append(it)
                    log(f"Fetched {len(items)} raw jobs from Apify fallback dataset {ds_id}.")
                    if len(all_candidates) >= 40:
                        return all_candidates
        except Exception as e:
            log(f"Apify Fallback Note: {e}")

    return all_candidates

def fetch_direct_scraped_jobs(limit=30):
    boards = [
        {"id": "databricks", "name": "Databricks"},
        {"id": "rubrik", "name": "Rubrik"},
        {"id": "affirm", "name": "Affirm"},
        {"id": "mongodb", "name": "MongoDB"},
        {"id": "coinbase", "name": "Coinbase"},
        {"id": "cloudflare", "name": "Cloudflare"},
        {"id": "gitlab", "name": "GitLab"},
        {"id": "stripe", "name": "Stripe"}
    ]
    
    scraped_jobs = []
    headers = {"User-Agent": "Mozilla/5.0"}
    log("Direct ATS Scraper: querying top engineering Greenhouse job boards...")
    
    for b in boards:
        if len(scraped_jobs) >= limit:
            break
        board_count = 0
        try:
            bid = b["id"]
            url = f"https://boards-api.greenhouse.io/v1/boards/{bid}/jobs?content=true"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode())
                jobs = data.get("jobs", [])
                
            for j in jobs:
                if len(scraped_jobs) >= limit or board_count >= 3:
                    break
                loc = (j.get("location", {}) or {}).get("name", "").lower()
                
                # Filter for India / Remote locations
                if any(k in loc for k in ["india", "bengaluru", "bangalore", "pune", "hyderabad", "gurgaon", "delhi", "noida", "mumbai"]):
                    t_lower = j.get("title", "").lower()
                    if any(bad in t_lower for bad in ["credit", "finance", "financial", "accounting", "tax", "legal", "compliance", "recruiter", "recruiting", "talent", "payroll", "operations team lead", "customer care", "receivable", "hr "]):
                        continue

                    is_tech = any(k in t_lower for k in [
                        "engineer", "developer", "software", "architect", "data", "cloud",
                        "devops", "sre", "qa", "sdet", "test", "frontend", "backend", "fullstack",
                        "machine learning", "ai", "platform", "infrastructure", "security",
                        "technical support", "systems", "network", "database", "programmer"
                    ])
                    if not is_tech:
                        continue

                    jid = j["id"]
                    full_t = f"{j['title']} at {b['name']}"
                    app_url = j.get("absolute_url") or f"https://boards.greenhouse.io/{bid}/jobs/{jid}"
                    if job_exists(full_t, app_url):
                        continue

                    content = j.get("content", "")
                    
                    scraped_jobs.append({
                        "title": full_t,
                        "company": b["name"],
                        "location": j.get("location", {}).get("name", "Bengaluru, India"),
                        "description": content,
                        "apply_url": app_url,
                    })
                    board_count += 1
                    log(f"  [DIRECT SCRAPE] Found opening ({b['name']}): {full_t}")
        except Exception as e:
            log(f"Direct scraper board {b['name']} note: {e}")
            
    log(f"Direct ATS Scraper harvested {len(scraped_jobs)} verified high-tech jobs.")
    return scraped_jobs

# Free employer job boards (Greenhouse, Lever, Ashby, SmartRecruiters, ...)
# listed in ats_companies.json. ats_scraper.py already filters them to India or
# remote tech roles and every posting carries the employer's own apply link.
# Until 2026-10-19 it was never called: the pipeline only read 8 hard-coded
# Greenhouse boards, 3 jobs each, so intake fell to ~5 new jobs a day once
# those boards' India roles were all on the site.
#
# The per-run cap keeps intake a steady drip rather than a flood. It was 4 until
# 21 Dec 2026, but every run then had 30-160 India roles waiting that were not on
# the site yet (Arun: add more India jobs), so 12 a run, India-located roles first.
ATS_PER_RUN = int(os.getenv("TJ360_ATS_PER_RUN", "12"))
# Core engineering (mechanical, manufacturing, process, civil, electrical...) has
# its own quota so software roles can never crowd it out.
CORE_PER_RUN = int(os.getenv("TJ360_CORE_PER_RUN", "12"))

# Company boards also list non-engineering roles whose titles mention
# engineering ("Director of Recruiting, Engineering & IT"). Keep them off a
# tech job board.
ATS_NON_TECH = (
    "recruit", "talent", "sales", "marketing", "gtm", "account executive",
    "account manager", "business development", "finance", "financial",
    "accounting", "legal", "counsel", "compliance", "payroll", "people partner",
    "hr ", "human resources", "office manager", "executive assistant",
)


# Only publish openings the employer posted recently. Jobs re-published here as
# "Posted today" when the employer opened them 6+ months ago mislead job
# seekers and give Google for Jobs a wrong datePosted. Undated jobs pass.
MAX_JOB_AGE_DAYS = int(os.getenv("TJ360_MAX_JOB_AGE_DAYS", "45"))


def is_fresh(posted):
    if not posted:
        return True
    try:
        d = datetime.strptime(str(posted)[:10], "%Y-%m-%d")
    except ValueError:
        return True
    return (datetime.utcnow() - d).days <= MAX_JOB_AGE_DAYS


def fetch_ats_registry_jobs():
    try:
        import ats_scraper
    except ImportError as e:
        log(f"ats_scraper unavailable ({e}); using the built-in boards.")
        return None
    try:
        jobs = ats_scraper.scrape_all()
    except Exception as e:
        log(f"Free ATS boards failed ({e}); using the built-in boards.")
        return None
    out = []
    for j in jobs:
        company = (j.get("company") or "").strip()
        title = (j.get("title") or "").strip()
        if not title or not company:
            continue
        if any(bad in title.lower() for bad in ATS_NON_TECH):
            continue
        full_t = title if " at " in title.lower() else f"{title} at {company}"
        if not is_fresh(j.get("posted_date")):
            continue
        if job_exists(full_t, j.get("apply_url")):
            continue
        job = dict(j)
        job["title"] = full_t
        out.append(job)
    # Newest openings first: a fresh posting is worth more to a job seeker.
    # Categories that category_health.py found stale (nothing new for days) go first.
    stale = set()
    try:
        stale = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "category_health.json"))).get("stale_domains", []))
    except Exception:
        pass
    out.sort(key=lambda j: j.get("posted_date") or "", reverse=True)
    out.sort(key=lambda j: j.get("domain") not in stale)
    # Roles located in India go before unscoped remote ones (stable sort keeps the order above).
    india = lambda j: any(t in (j.get("location") or "").lower() for t in ats_scraper.INDIA_LOCATION_TOKENS)
    out.sort(key=lambda j: not india(j))
    if stale:
        log(f"Stale categories given priority this run: {', '.join(sorted(stale))}")
    log(f"Free ATS boards: {len(jobs)} India/remote tech roles, {len(out)} not yet on the site "
        f"({sum(1 for j in out if india(j))} located in India).")
    return out

EXISTING_POST_TITLES = set()
EXISTING_APPLY_URLS = set()
PRELOAD_DONE = False

# How far back the duplicate check looks. Every run publishes up to ~30 jobs and
# the workflows run many times a day, so the window must cover weeks of output,
# not one run. (The old check only loaded the last 30 blog posts, so after a
# single run every earlier job looked new again and was re-published, giving
# 15+ copies of the same opening.)
DEDUP_PAGES = int(os.getenv("TJ360_DEDUP_PAGES", "60"))  # x100 items per type


def _clean_title(t):
    return (html.unescape(t or "").strip().lower()
            .replace('&#8211;', '-').replace('&amp;', '&')
            .replace('&#8217;', "'").replace('–', '-').replace('’', "'"))


def _clean_url(u):
    """Normalise an apply URL so tracking params and trailing slashes don't hide a dupe."""
    if not u:
        return ""
    try:
        p = urllib.parse.urlsplit(u.strip())
        return f"{p.netloc.lower()}{p.path.rstrip('/')}".lower()
    except Exception:
        return u.strip().lower()

def is_tech_role(title):
    t_lower = title.lower()
    if any(bad in t_lower for bad in [
        "credit", "finance", "financial", "accounting", "tax", "legal", "compliance",
        "recruiter", "recruiting", "talent", "payroll", "operations team lead", "customer care",
        "receivable", "hr ", "civil", "structural", "bridge", "mechanical", "electrical", "site engineer",
        "nurse", "sales executive", "telecaller", "content writer", "hotel", "marriott", "hospitality", "chef",
        "property", "real estate", "construction", "plumbing", "maintenance", "airside", "agl"
    ]):
        return False
    return any(k in t_lower for k in [
        "software", "developer", "architect", "data", "cloud", "devops", "sre", "qa", "sdet", "test",
        "frontend", "backend", "fullstack", "full stack", "machine learning", "ai", "platform",
        "infrastructure", "security", "systems", "network", "database", "programmer", "salesforce",
        "sap", "firmware", "embedded", "technical support", "web", "mobile", "android", "ios", "fde"
    ])

def _preload_type(route, with_meta):
    """Load titles (and apply URLs for job listings) of recent items of one type."""
    loaded = 0
    fields = "title,meta" if with_meta else "title"
    for page in range(1, DEDUP_PAGES + 1):
        url = (f"{WP_URL}/?rest_route=/wp/v2/{route}&per_page=100&page={page}"
               f"&status=publish,draft,pending,future&context=edit&_fields={fields}")
        try:
            req = urllib.request.Request(url, headers=wp_headers())
            with urllib.request.urlopen(req, timeout=60) as res:
                items = json.loads(res.read())
        except urllib.error.HTTPError as e:
            if e.code == 400:  # past the last page
                break
            raise
        if not items:
            break
        for p in items:
            title = p.get("title") or {}
            t = title.get("raw") or title.get("rendered") or ""
            if t:
                EXISTING_POST_TITLES.add(_clean_title(t))
            if with_meta:
                meta = p.get("meta") or {}
                app = meta.get("_application") or ""
                if app:
                    EXISTING_APPLY_URLS.add(_clean_url(app))
                # Job-listing titles are stored without the company, while new
                # jobs are checked as "<title> at <company>". Add that form too
                # so the same opening at the same company is still caught.
                company = (meta.get("_company_name") or "").strip()
                if t and company and " at " not in t.lower():
                    EXISTING_POST_TITLES.add(_clean_title(f"{t} at {company}"))
            loaded += 1
        if len(items) < 100:
            break
    return loaded


def preload_existing_titles():
    global PRELOAD_DONE
    if PRELOAD_DONE:
        return
    PRELOAD_DONE = True
    log("Pre-loading existing job titles and apply URLs from WordPress for deduplication...")
    n_jobs = _preload_type("job-listings", with_meta=True)
    n_posts = _preload_type("posts", with_meta=False)
    log(f"Pre-loaded {n_jobs} job listings + {n_posts} posts "
        f"({len(EXISTING_POST_TITLES)} titles, {len(EXISTING_APPLY_URLS)} apply URLs).")
    if n_jobs == 0:
        # Without the existing list every job looks new and the run would flood
        # the site with duplicates. Stop instead.
        raise RuntimeError("Could not load existing job listings for deduplication; aborting run.")

def job_exists(title, apply_url=None):
    if not PRELOAD_DONE:
        preload_existing_titles()
    if apply_url and _clean_url(apply_url) in EXISTING_APPLY_URLS:
        return True
    # Exact match only. The old 28-character prefix/substring rule treated
    # "Senior Mechanical Engineer at Company B" as a copy of any title starting
    # the same way, so once the full listing history was loaded (2026-10-15)
    # it rejected ~1 in 3 genuinely new openings. Same opening = same apply URL
    # or same "<title> at <company>".
    return _clean_title(title) in EXISTING_POST_TITLES

def run_pipeline():
    log("=" * 70)
    log("🚀 Starting TechJobs360 Autonomous Google SEO & Discover Job Pipeline")
    log("=" * 70)
    
    preload_existing_titles()
    cat_map = get_or_create_category_ids()
    log(f"Active Core Categories loaded: {len(cat_map)}")
    
    total_published = 0

    # 1. BATCH 1: Apify Cloud Scraper (Target: 15 verified MNC jobs)
    log("\n--- Batch 1: Ingesting up to 15 jobs from Apify Cloud Scraper ---")
    raw_jobs = fetch_apify_jobs()
    apify_published = 0
    for raw in raw_jobs:
        if apify_published >= 15:
            break
            
        if not is_fresh(raw.get("postedAt") or raw.get("date_posted") or raw.get("datePosted")):
            continue
        title = raw.get("title", "").strip()
        company = (
            raw.get("organization") or 
            raw.get("org_linkedin_name") or 
            raw.get("companyName") or 
            raw.get("company") or 
            ""
        ).strip()
        if not title or not company: continue
        try:
            import ats_scraper as _ats
            _core = _ats.is_core_title(title)
        except Exception:
            _core = False
        if not _core and not is_tech_role(title):
            continue
        
        full_title = f"{title} at {company}" if " at " not in title.lower() else title
        raw_apply = (raw.get("url") or raw.get("applyUrl") or raw.get("link") or "").strip()
        if job_exists(full_title, raw_apply):
            continue
            
        # Extract full, complete description HTML / Text without truncation
        full_description = (
            raw.get("descriptionHtml") or 
            raw.get("description_text") or 
            raw.get("description") or 
            raw.get("descriptionText") or 
            ""
        ).strip()
        
        apply_url = (
            raw.get("url") or 
            raw.get("applyUrl") or 
            raw.get("link") or 
            "https://techjobs360.com/jobs/"
        ).strip()
        
        salary = raw.get("salary") or raw.get("salaryRange") or NOT_DISCLOSED
        
        loc_val = raw.get("locations_derived")
        if isinstance(loc_val, list) and len(loc_val) > 0:
            location = loc_val[0]
        else:
            location = raw.get("location") or raw.get("place") or "Bengaluru, Hyderabad, Pune, India / Remote"
        
        job_dict = {
            'title': full_title,
            'company': company,
            'location': str(location).strip(),
            'description': full_description, # Complete, un-cut job description!
            'apply_url': apply_url,
            'salary': str(salary).strip()
        }
        
        log(f"Processing Apify job: {full_title}")
        success = publish_job_post(job_dict, cat_map)
        if success:
            apify_published += 1
            total_published += 1
        time.sleep(3)

    # 2. BATCH 2: Direct ATS Scraper (Target: 15 verified high-tech MNC jobs)
    log(f"\n--- Batch 2: Ingesting up to {ATS_PER_RUN} jobs from free employer job boards ---")
    direct_jobs = fetch_ats_registry_jobs()
    direct_cap = ATS_PER_RUN
    if not direct_jobs:
        log("No new jobs from the free boards; falling back to the built-in Greenhouse boards.")
        direct_jobs = fetch_direct_scraped_jobs(limit=30)
        direct_cap = 15
    direct_published = 0
    core_published = 0
    for job_dict in direct_jobs:
        is_core = job_dict.get('domain') == 'core-engineering'
        if is_core and core_published >= CORE_PER_RUN:
            continue
        if not is_core and direct_published >= direct_cap:
            continue
        if core_published >= CORE_PER_RUN and direct_published >= direct_cap:
            break
        full_title = job_dict['title']
        if job_exists(full_title, job_dict.get('apply_url')):
            continue
        log(f"Processing Direct Scraped job: {full_title}")
        if not job_dict.get('description') and (job_dict.get('_sr_detail') or job_dict.get('_wd_detail')):
            try:
                import ats_scraper
                job_dict['description'] = ats_scraper.fetch_detail_description(job_dict)
                log(f"  ATS detail body: {len(job_dict['description'])} chars")
            except Exception as e:
                log(f"  ATS detail body not fetched: {e}")
            if not (job_dict.get('description') or '').strip():
                # Workday answers HTTP 429 when asked too often. Publishing anyway
                # left ~200 pages saying only "The employer's posting has the full
                # description" (Arun, 15 Dec 2026). Skip it: the job is still on the
                # board, so the next run picks it up with its description.
                log("  Skipped for now: the employer's description could not be read; will retry next run")
                continue
        success = publish_job_post(job_dict, cat_map)
        if success:
            if is_core:
                core_published += 1
            else:
                direct_published += 1
            total_published += 1
        time.sleep(3)
            
    try:
        urllib.request.urlopen(f"{WP_URL}/wp-cron.php?doing_wp_cron", timeout=10)
        log("Triggered WP-Cron to flush scheduled social posts.")
    except Exception as e:
        log(f"WP-Cron ping note: {e}")
        
    prewarm_litespeed_cache()
    
    log("\n" + "=" * 70)
    log(f"✅ Ingestion Pipeline Finished. Total Published: {total_published} (Apify: {apify_published}, Direct: {direct_published}, Core engineering: {core_published})")
    log("=" * 70)

if __name__ == "__main__":
    run_pipeline()
