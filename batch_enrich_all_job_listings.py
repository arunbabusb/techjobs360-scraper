import os
import sys
import requests
import json
import time
import urllib.request
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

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
        with urllib.request.urlopen(req, timeout=35) as res:
            res_data = json.loads(res.read())
            return res_data['candidates'][0]['content']['parts'][0]['text'].strip()
    except Exception as e:
        log(f"Gemini API Note: {e}")
        return ""

def build_complete_job_description_html(title, company, location, apply_url, raw_snippet):
    prompt = f"""
    Act as a Lead Technical Recruiter and Staff Engineering Advisor at TechJobs360.
    Generate a complete, exhaustive, highly detailed technical job description and hiring masterclass for this job opening.
    
    Job Title: {title}
    Company: {company}
    Location: {location}
    Existing Context: {raw_snippet}
    
    Format requirements: Return ONLY clean HTML without markdown fences (no ```html).
    Generate these exact structured sections:
    
    <h2>1. Executive Role Overview & Mission</h2>
    <div style="margin-bottom: 24px;">
        <p>[Write 2 in-depth paragraphs on the strategic mission of {title} at {company}, the team structure, high-scale engineering challenges, and business impact.]</p>
    </div>
    
    <h2>2. Key Responsibilities & Day-to-Day Deliverables</h2>
    <div style="margin-bottom: 24px;">
        <ul style="line-height: 1.8;">
            <li><strong>Distributed Architecture & Development:</strong> [Specific responsibilities for {title}]</li>
            <li><strong>Code Quality & CI/CD:</strong> [Testing, code reviews, automated pipelines]</li>
            <li><strong>Performance & Scalability:</strong> [Low latency, database optimization, caching]</li>
            <li><strong>Cross-Functional Collaboration:</strong> [Working with Product, QA, DevOps]</li>
        </ul>
    </div>
    
    <h2>3. Required Technical Qualifications & Tech Stack Matrix</h2>
    <div style="margin-bottom: 24px;">
        <ul style="line-height: 1.8;">
            <li><strong>Core Languages & Frameworks:</strong> [Specific primary languages and frameworks for this role, e.g. Java/Spring, Python/FastAPI, C++, React/TypeScript, etc.]</li>
            <li><strong>Databases & Caching:</strong> [SQL (PostgreSQL/MySQL), NoSQL (MongoDB/Cassandra), Redis]</li>
            <li><strong>Cloud & Infrastructure:</strong> [AWS/Azure/GCP, Docker, Kubernetes, Terraform]</li>
            <li><strong>Experience Level:</strong> [0-2 years for Jr/I, 3-6 years for Mid/II/III, 7+ years for Lead/Principal]</li>
        </ul>
    </div>
    
    <h2>4. Complete 4-Stage Interview Preparation Blueprint for {company}</h2>
    <div style="margin-bottom: 24px;">
        <p><strong>Round 1: Screening & Online Assessment (OA)</strong> — [Expected questions, platforms, and screening filters for {company}.]</p>
        <p><strong>Round 2: Technical Problem Solving & DSA</strong> — [Specific algorithmic patterns, graph/tree traversals, or dynamic programming.]</p>
        <p><strong>Round 3: Low-Level (LLD) & High-Level (HLD) System Design</strong> — [Expected architectural design problems, concurrency, caching, and API design.]</p>
        <p><strong>Round 4: Leadership & Behavioral Fit (STAR Framework)</strong> — [Company culture questions and leadership principles.]</p>
    </div>
    
    <h2>5. Compensation, Benefits & In-Hand Take-Home Breakdown</h2>
    <div style="margin-bottom: 24px;">
        <p>[Estimate standard market compensation for {title} at {company} in {location} (e.g. ₹8L – ₹28L PA), and provide monthly in-hand take-home estimates under India's FY 2026-27 New Tax Regime (Section 115BAC) with ₹75,000 standard deduction and 12% EPF.]</p>
    </div>
    """
    
    ai_content = ask_gemini(prompt)
    
    # Fallback if API rate limits
    if not ai_content or len(ai_content) < 400:
        ai_content = f"""
        <h2>1. Executive Role Overview & Mission</h2>
        <p>The <strong>{title}</strong> position at <strong>{company}</strong> offers an exceptional opportunity to build mission-critical enterprise systems in {location}. Engineers collaborate across cross-functional teams to design, develop, and scale production software.</p>
        
        <h2>2. Key Responsibilities</h2>
        <ul>
            <li>Architect, build, and maintain robust, high-throughput microservices and APIs.</li>
            <li>Collaborate with product managers, QA engineers, and DevOps specialists to deploy resilient systems.</li>
            <li>Optimize system latency, database queries, and distributed caching layers.</li>
        </ul>
        
        <h2>3. Required Technical Qualifications</h2>
        <ul>
            <li>Strong foundation in Data Structures, Algorithms, and Object-Oriented Software Engineering.</li>
            <li>Hands-on experience with modern backend or frontend tech stacks, cloud services, and CI/CD automation.</li>
            <li>Bachelor's or Master's degree in Computer Science, Engineering, or equivalent practical experience.</li>
        </ul>
        
        <h2>4. Interview Preparation Blueprint</h2>
        <p>Preparation should focus on core algorithmic problem solving, low-level design patterns, system scalability, and behavioral leadership scenarios.</p>
        """

    full_html = f"""<div class="tj360-job-detail" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #334155; line-height: 1.85; font-size: 16px;">

    <!-- Top Specifications Card -->
    <div class="tj360-quick-facts" style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 22px; margin-bottom: 24px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px;">
        <span class="tj360-fact"><strong>🏢 Company:</strong> {company}</span>
        <span class="tj360-fact"><strong>📍 Location:</strong> {location}</span>
        <span class="tj360-fact"><strong>🌍 Region:</strong> India / Global</span>
        <span class="tj360-fact"><strong>💰 CTC Package:</strong> Market Standard CTC</span>
    </div>

    <!-- Official Apply Button Box -->
    <div class="tj360-apply-box" style="text-align: center; margin: 24px 0 32px 0;">
        <a href="{apply_url}" class="tj360-apply-btn" target="_blank" rel="noopener nofollow" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 15px 36px; border-radius: 12px; font-weight: 700; font-size: 16px; text-decoration: none; display: inline-block; box-shadow: 0 4px 16px rgba(37,99,235,0.3); transition: transform 0.18s ease;">🚀 Apply on Official Portal &rarr;</a>
    </div>

    <!-- Main Rich Description Content -->
    <div class="tj360-description">
        {ai_content}
    </div>

    <!-- Career Suite Utilities -->
    <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 14px; padding: 24px; margin: 36px 0; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
        <div style="flex: 1 1 280px;">
            <h4 style="margin: 0 0 6px 0; font-size: 17px; font-weight: 800; color: #1e40af;">📄 Prepare for {company}</h4>
            <p style="margin: 0; font-size: 14px; color: #1e3a8a; line-height: 1.5;">Build a 100% ATS-passing single-column resume and simulate your net in-hand monthly salary.</p>
        </div>
        <div style="display: flex; gap: 10px; flex-wrap: wrap;">
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #2563eb; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">ATS CV Builder &rarr;</a>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #059669; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">In-Hand Calculator &rarr;</a>
        </div>
    </div>

    <!-- Bottom Apply Box -->
    <div style="text-align: center; margin: 32px 0 16px 0;">
        <a href="{apply_url}" class="tj360-apply-btn" target="_blank" rel="noopener nofollow" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 15px 36px; border-radius: 12px; font-weight: 700; font-size: 16px; text-decoration: none; display: inline-block; box-shadow: 0 4px 16px rgba(37,99,235,0.3);">🚀 Complete Application &rarr;</a>
        <div style="font-size: 12.5px; color: #64748b; margin-top: 8px;">100% Free & Verified Official Application Gateway</div>
    </div>
</div>"""
    return full_html

def enrich_all_job_listings():
    log("Fetching all job-listings from WordPress...")
    page = 1
    all_jobs = []
    while True:
        res = requests.get(f"{WP_URL}/wp-json/wp/v2/job-listings?per_page=100&page={page}", auth=auth)
        if res.status_code != 200:
            break
        data = res.json()
        if not data:
            break
        all_jobs.extend(data)
        page += 1

    log(f"Total job-listings found: {len(all_jobs)}")

    updated_count = 0
    for job in all_jobs:
        jid = job.get('id')
        title = job.get('title', {}).get('rendered', '').strip()
        slug = job.get('slug', '')
        raw_content = job.get('content', {}).get('rendered', '')
        
        # Extract company & location from existing content or title
        company = "Top Tech MNC"
        if "Company:</strong>" in raw_content:
            company = raw_content.split("Company:</strong>")[1].split("</span>")[0].strip()
        elif " at " in title:
            company = title.split(" at ")[-1].strip()

        location = "Bangalore, Hyderabad, Pune, India / Remote"
        if "Location:</strong>" in raw_content:
            location = raw_content.split("Location:</strong>")[1].split("</span>")[0].strip()

        apply_url = "https://www.techjobs360.com/jobs/"
        if 'href="' in raw_content:
            apply_url = raw_content.split('href="')[1].split('"')[0].strip()

        log(f"Upgrading Job ID {jid}: {title} at {company} ({location})...")

        new_html = build_complete_job_description_html(
            title=title,
            company=company,
            location=location,
            apply_url=apply_url,
            raw_snippet=raw_content[:600]
        )

        res = requests.post(
            f"{WP_URL}/wp-json/tj360/v1/enrich-job",
            headers=headers,
            auth=auth,
            json={"post_id": jid, "content": new_html}
        )

        if res.status_code == 200:
            updated_count += 1
            log(f"  [OK] Job {jid} ({title}) successfully upgraded to complete technical masterclass!")
        else:
            log(f"  [ERR] Job {jid} failed: {res.status_code} {res.text}")

        time.sleep(2.5) # Rate limit Gemini API

    log(f"\n========================================================")
    log(f"Successfully upgraded all {updated_count} job listings!")
    log(f"========================================================")

if __name__ == "__main__":
    enrich_all_job_listings()
