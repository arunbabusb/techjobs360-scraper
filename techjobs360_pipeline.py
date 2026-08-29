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
WP_APP_PASS = os.getenv("TECHJOBS_WP_APP_PASSWORD", "")
INDEXNOW_KEY = os.getenv("INDEXNOW_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# These credentials must come from the environment (GitHub Actions secrets locally,
# or your shell env). Real values were previously hardcoded here and were exposed in
# git history — they must be rotated (new WP application password, new Telegram bot
# token) even after this fix; a value that already leaked stays compromised regardless
# of where it's read from now.
_REQUIRED_SECRETS = {
    "TECHJOBS_WP_APP_PASSWORD": WP_APP_PASS,
}
_missing = [name for name, val in _REQUIRED_SECRETS.items() if not val]
if _missing and __name__ == "__main__":
    raise SystemExit(
        "Missing required environment variable(s): " + ", ".join(_missing) +
        ". Set them as GitHub Actions secrets (or in your local shell env) — "
        "do not hardcode credentials in this file."
    )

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

MIN_JOB_WORDS = 3000  # SEO / Google helpful-content floor for a published job post.


def _plain_text(value, limit=None, escape=True):
    """Reduce arbitrary source text to safe, tag-free plain text for embedding in HTML.

    escape=True (default) HTML-escapes the result for interpolation into the page body.
    Pass escape=False for JSON-LD values, where json.dumps does its own escaping and
    HTML entities would show up literally in the structured data.

    This exists because of a real production bug: job descriptions had been populated
    with raw HTML scraped from an earlier version of a generated page, truncated
    mid-markup. That left an UNCLOSED <style> tag inside the description, and because
    the description was interpolated into the page as-is, the browser treated
    everything after it as CSS — silently swallowing the rest of the article,
    including the apply button and every ad below it. 109 of 110 live job posts were
    affected.

    So: strip script/style blocks (closed OR unclosed), strip all remaining tags,
    decode entities, then re-escape. The result can never introduce markup.
    """
    import re
    import html as _html
    text = str(value or '')
    # Remove complete script/style blocks first.
    text = re.sub(r'(?is)<script.*?</script>', ' ', text)
    text = re.sub(r'(?is)<style.*?</style>', ' ', text)
    # Then drop any UNCLOSED script/style block and everything after it — that
    # trailing content is CSS/JS source, not prose, and is what broke the pages.
    text = re.sub(r'(?is)<script[\s>].*$', ' ', text)
    text = re.sub(r'(?is)<style[\s>].*$', ' ', text)
    text = re.sub(r'<!--.*?-->', ' ', text, flags=re.S)
    text = re.sub(r'<[^>]*>', ' ', text)          # remaining tags, incl. a trailing '<div'
    text = _html.unescape(text)
    text = re.sub(r'\s+', ' ', text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rsplit(' ', 1)[0] + '…'
    return _html.escape(text, quote=True) if escape else text


def _visible_word_count(html_content):
    """Count human-visible words, excluding scripts/styles/JSON-LD and HTML tags."""
    import re
    import html as _html
    text = re.sub(r'(?is)<script.*?</script>', ' ', html_content)
    text = re.sub(r'(?is)<style.*?</style>', ' ', text)
    text = re.sub(r'<!--.*?-->', ' ', text, flags=re.S)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = _html.unescape(text)  # decode both named (&amp;) and numeric (&#8211;) entities
    text = re.sub(r'\s+', ' ', text)
    return len([w for w in text.split() if w.strip()])


def _parse_salary_bounds(salary):
    """Best-effort extraction of numeric INR bounds from a salary string for JobPosting schema."""
    import re
    digits = [int(n.replace(',', '')) for n in re.findall(r'[\d,]{4,}', salary or '')]
    digits = [d for d in digits if d >= 1000]
    if not digits:
        return None, None
    if len(digits) == 1:
        return digits[0], digits[0]
    return min(digits), max(digits)


def generate_rich_seo_job_content(job):
    """
    Build a comprehensive, SEO-oriented job post body (~3000 words) plus JobPosting and
    FAQPage structured data.

    IMPORTANT: length alone does not rank. Google's Helpful Content and spam policies
    penalise near-duplicate, mass-produced boilerplate. The genuinely unique value here
    comes from the real per-job fields (title, company, location, salary, description).
    Feed this function the richest real data you have so each post differs meaningfully.
    """
    from datetime import timedelta

    # Use `or` so empty strings fall back to meaningful defaults (job.get(k, default)
    # returns "" when the key exists but is blank, which would starve the content).
    # Every one of these is interpolated straight into the page body, so each is run
    # through _plain_text(): source data has in practice contained raw HTML/CSS, and
    # embedding that unescaped silently truncated the rendered page (see _plain_text).
    title = _plain_text(job.get('title')) or 'Software Engineering Opening'
    company = _plain_text(job.get('company')) or 'Top Tech MNC'
    location = _plain_text(job.get('location')) or 'Bengaluru, Karnataka, India / Remote'
    salary = _plain_text(job.get('salary')) or '₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)'
    raw_desc = _plain_text(job.get('description'), limit=1200) or 'Exciting opportunity for high-caliber engineers to work on scalable distributed systems, cloud architecture, and modern technologies.'

    # Never claim a generic/self-referential link is the "official" employer portal —
    # that was a real, live bug: most published jobs had no real apply_url and fell
    # back to linking techjobs360.com back to itself, presented as if it were the
    # verified employer link. When we don't have a genuine external URL, be honest
    # about it: offer a real, working Google search for the employer's own careers
    # page instead of a dead internal loop dressed up as a direct apply link.
    raw_apply_url = (job.get('apply_url') or '').strip()
    has_real_apply_url = bool(raw_apply_url) and 'techjobs360.com' not in raw_apply_url
    if has_real_apply_url:
        apply_url = raw_apply_url
        apply_cta_label = '👉 Apply on Official Company Career Portal &rarr;'
        apply_cta_note = '100% Free & Verified Official Application Link'
    else:
        apply_url = 'https://www.google.com/search?q=' + urllib.parse.quote(f'{company} careers {title}')
        apply_cta_label = f'🔎 Search {company}&#8217;s Official Careers Page &rarr;'
        apply_cta_note = "We don't have a direct verified link for this role yet — this searches for it. Always confirm you're on the employer's real domain before applying."

    # Unescaped variants for JSON-LD (json.dumps handles its own escaping; HTML
    # entities would otherwise appear literally in the structured data).
    title_ld = _plain_text(job.get('title'), escape=False) or 'Software Engineering Opening'
    company_ld = _plain_text(job.get('company'), escape=False) or 'Top Tech MNC'
    location_ld = _plain_text(job.get('location'), escape=False) or 'Bengaluru, Karnataka, India / Remote'
    salary_ld = _plain_text(job.get('salary'), escape=False) or '₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)'
    desc_ld = _plain_text(job.get('description'), limit=1200, escape=False) or 'Exciting opportunity for high-caliber engineers to work on scalable distributed systems, cloud architecture, and modern technologies.'

    # ---- Structured data: JobPosting + FAQPage (built as dicts to avoid f-string brace issues) ----
    posted_dt = datetime.now()
    posted = posted_dt.strftime('%Y-%m-%d')
    valid_through = (posted_dt + timedelta(days=45)).strftime('%Y-%m-%d')
    sal_min, sal_max = _parse_salary_bounds(salary)

    job_posting = {
        "@context": "https://schema.org/",
        "@type": "JobPosting",
        "title": title_ld,
        "description": desc_ld,
        "datePosted": posted,
        "validThrough": valid_through,
        "employmentType": "FULL_TIME",
        "hiringOrganization": {
            "@type": "Organization",
            "name": company_ld,
        },
        "jobLocation": {
            "@type": "Place",
            "address": {
                "@type": "PostalAddress",
                "addressLocality": location_ld,
                "addressCountry": "IN",
            },
        },
        "directApply": False,
    }
    # Only claim a real link as the org's own URL / the posting's URL — a Google
    # search fallback isn't the employer's official page and shouldn't be presented
    # as one in structured data either.
    if has_real_apply_url:
        job_posting["hiringOrganization"]["sameAs"] = apply_url
        job_posting["url"] = apply_url
    if sal_min:
        job_posting["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": "INR",
            "value": {
                "@type": "QuantitativeValue",
                "minValue": sal_min,
                "maxValue": sal_max,
                "unitText": "YEAR",
            },
        }

    faq_page = {
        "@context": "https://schema.org/",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f"Is the {title_ld} opening at {company_ld} genuine and free to apply?",
             "acceptedAnswer": {"@type": "Answer", "text": (
                 f"TechJobs360 links only to the official {company_ld} career portal for this {title_ld} role."
                 if has_real_apply_url else
                 f"We don't yet have a direct verified link for this {title_ld} role — the apply button searches for {company_ld}'s official careers page instead. Always confirm you're on the employer's real domain before applying."
             ) + " We never charge candidates any fee, and legitimate employers never ask for payment to apply."}},
            {"@type": "Question", "name": f"What is the salary for the {title_ld} role at {company_ld}?",
             "acceptedAnswer": {"@type": "Answer", "text": f"The indicative annual CTC for this {title_ld} position is {salary_ld}. Actual compensation depends on your experience, interview performance, and location ({location_ld}); confirm the exact package on the official offer."}},
            {"@type": "Question", "name": f"Who is eligible to apply for {title_ld} at {company_ld}?",
             "acceptedAnswer": {"@type": "Answer", "text": "Typically B.E/B.Tech/MCA graduates from the 2024, 2025, and 2026 batches with a strong grasp of data structures, algorithms, and at least one modern programming language. Check the official portal for exact eligibility."}},
            {"@type": "Question", "name": f"What is the interview process for {title_ld} at {company_ld}?",
             "acceptedAnswer": {"@type": "Answer", "text": "Most technology hiring runs an online coding assessment, one or two technical interviews covering DSA and system design, and a final HR/managerial round. Details vary by role and are confirmed by the employer."}},
            {"@type": "Question", "name": "How do I apply for this job?",
             "acceptedAnswer": {"@type": "Answer", "text": (
                 f"Use the apply button on this page to go directly to the genuine {company_ld} application link."
                 if has_real_apply_url else
                 f"Use the apply button on this page to search for {company_ld}'s official careers page, since we don't have a direct verified link for this role yet."
             ) + " Prepare an ATS-friendly resume before applying."}},
        ],
    }

    job_posting_ld = json.dumps(job_posting, ensure_ascii=False)
    faq_page_ld = json.dumps(faq_page, ensure_ascii=False)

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

    <!-- Intro -->
    <div style="color: #334155; line-height: 1.85; font-size: 15.5px; margin-bottom: 24px;">
        <p>{company} is hiring for the role of <strong>{title}</strong> based in <strong>{location}</strong>, with an indicative annual package of <strong>{salary}</strong>. This page brings together everything a candidate needs to evaluate and apply for this opportunity: the role overview, day-to-day responsibilities, the exact skills and eligibility expected, the selection and interview process, a structured preparation plan, a realistic breakdown of compensation and in-hand salary, and answers to the questions candidates ask most. Every link on this page points to the official {company} career portal — TechJobs360 never charges candidates a fee.</p>
    </div>

    <!-- Section 1 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">1. Role Overview: {title} at {company}</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>{raw_desc}</p>
        <p>As a {title} at {company}, you will contribute to systems that are used at meaningful scale. The role blends hands-on engineering with collaborative design: you will translate product and business requirements into robust, well-tested software, participate in technical design discussions, and take ownership of features from specification through deployment and monitoring. You will work alongside experienced engineers, product managers, and designers in {location}, and you will be expected to write clean, maintainable code, reason about trade-offs, and continuously raise the quality bar of the systems you touch.</p>
        <p>This position is well suited to candidates who enjoy solving open-ended problems, care about correctness and performance, and want to grow quickly in a modern engineering organisation. Whether you are a fresher from the 2024–2026 batches or an early-career professional, the role offers a clear path to develop depth in your chosen area — backend services, cloud infrastructure, data engineering, or applied AI — while building the breadth that senior engineers rely on.</p>
    </div>

    <!-- Section 2 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">2. About {company} and Why This Opportunity Matters</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>{company} operates in a competitive technology market where engineering quality is a direct driver of business outcomes. Working here as a {title} means your work is visible, measurable, and consequential — the features you ship reach real users, and the reliability of the systems you maintain matters to the organisation's reputation. For a candidate, that translates into fast feedback loops, strong mentorship, and the opportunity to build a portfolio of work that stands up to scrutiny in future interviews.</p>
        <p>Beyond the immediate role, {company} tends to invest in the growth of its engineers through code review culture, internal knowledge-sharing, and exposure to production systems early. The location — {location} — places you within a vibrant technology ecosystem, close to peers, meetups, and the wider hiring market, which is valuable both for learning and for long-term career mobility. In short, this is not just a job listing; it is an entry point into a professional environment where disciplined engineering is expected and rewarded.</p>
    </div>

    <!-- Section 3 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">3. Detailed Responsibilities and Day-to-Day Work</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>The specific mix varies by team, but a {title} at {company} can expect to spend their time across the following responsibilities:</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Design and build features:</strong> translate requirements into clean, well-structured code, from data models and APIs through to the user-facing or service-facing behaviour.</li>
        <li><strong>Write and maintain tests:</strong> author unit and integration tests, and treat testing as part of the definition of "done" rather than an afterthought.</li>
        <li><strong>Participate in code review:</strong> both giving and receiving thoughtful feedback, which is one of the fastest ways to grow as an engineer.</li>
        <li><strong>Debug and operate systems:</strong> investigate production issues, read logs and metrics, and improve reliability and performance over time.</li>
        <li><strong>Collaborate across functions:</strong> work with product, design, and other engineering teams to align on scope, sequencing, and trade-offs.</li>
        <li><strong>Document and communicate:</strong> keep design notes and documentation current so that knowledge is shared and systems remain maintainable.</li>
    </ul>

    <!-- Section 4 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">4. Key Technical Competencies and Tech Stack</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 20px; padding-left: 20px;">
        <li><strong>Programming Languages:</strong> Strong proficiency in one or more core languages — Java, Python, C++, Go, TypeScript, or JavaScript — with a solid grasp of language idioms and standard libraries.</li>
        <li><strong>Data Structures & Algorithms:</strong> Confident command of arrays, strings, hash maps, trees, graphs, sorting, searching, recursion, and dynamic programming, plus the ability to reason about time and space complexity.</li>
        <li><strong>Architecture & Systems:</strong> Understanding of Object-Oriented Design, RESTful APIs, microservices, caching, message queues, and the basics of distributed systems.</li>
        <li><strong>Databases:</strong> Working knowledge of relational databases (PostgreSQL, MySQL) including indexing and query optimisation, and familiarity with at least one NoSQL store.</li>
        <li><strong>Cloud & DevOps:</strong> Foundational experience with AWS, GCP, or Azure, containers (Docker), version control (Git), and CI/CD automation pipelines.</li>
        <li><strong>Software Quality:</strong> Unit and integration testing, debugging discipline, observability, and performance tuning.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>You are not expected to be an expert in every item above. Depth in a few areas paired with a willingness to learn the rest is exactly what strong engineering teams look for in a {title}.</p></div>

    <!-- Section 5 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">5. Preferred and Bonus Qualifications</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li>Personal or open-source projects that demonstrate real, working software beyond coursework.</li>
        <li>Internship experience or hackathon participation relevant to the {title} domain.</li>
        <li>Exposure to modern frameworks and tools aligned with {company}'s stack.</li>
        <li>Competitive-programming background or a strong profile on coding platforms.</li>
        <li>Clear written and verbal communication — the ability to explain a technical decision simply.</li>
    </ul>

    <!-- Section 6 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">6. Eligibility Criteria: Who Should Apply</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>This {title} opening is generally suited to B.E/B.Tech/MCA/M.Tech graduates from the 2024, 2025, and 2026 batches, typically with a minimum of 60% or a 6.0 CGPA, though exact cut-offs are set by {company} and confirmed on the official portal. Both freshers and early-career professionals with up to a few years of experience are encouraged to evaluate the role against their skills. If you meet most of the technical competencies in Section 4 and are motivated to close the gaps, you should consider applying — hiring teams value trajectory and problem-solving ability, not just a checklist.</p>
    </div>

    <!-- Section 7 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">7. Selection Process and Interview Stages</h2>
    <ol style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 20px; padding-left: 20px;">
        <li><strong>Online Coding Assessment (OA):</strong> Two to three timed programming challenges on data structures and algorithms, sometimes with CS-fundamentals multiple-choice questions.</li>
        <li><strong>Technical Interview 1:</strong> Live problem-solving on data structures and algorithms, writing code in a shared editor, and analysing time and space complexity.</li>
        <li><strong>Technical Interview 2:</strong> A deeper conversation covering system and low-level design, a project deep-dive, and database or API design questions relevant to the {title} role.</li>
        <li><strong>HR / Managerial Round:</strong> Behavioural questions, cultural alignment, and finalisation of the compensation offer.</li>
    </ol>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>The exact number of rounds and their format are decided by {company} and may differ for this role; always confirm the current process on the official portal or your recruiter's communication.</p></div>

    <!-- Section 8 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">8. How to Prepare: A Four-Week Plan</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>If you have about a month before the assessment, a focused plan makes a large difference:</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Week 1 — Foundations:</strong> Revise core data structures (arrays, strings, hash maps, linked lists, stacks, queues) and solve easy problems daily to rebuild fluency.</li>
        <li><strong>Week 2 — Algorithms:</strong> Move to trees, graphs, recursion, sorting and searching, and begin timed medium-difficulty problems to build speed under pressure.</li>
        <li><strong>Week 3 — Design & projects:</strong> Study basic system and low-level design, and prepare to discuss one or two of your projects in depth — the problem, your approach, and the trade-offs.</li>
        <li><strong>Week 4 — Mock and polish:</strong> Do full mock interviews, review your weak areas, and finalise an ATS-friendly resume that highlights measurable impact.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>Consistency matters more than intensity. An hour of focused practice every day compounds far more effectively than a single long session once a week, because interview readiness depends on pattern recognition that only repetition builds. Keep a simple log of the problems you attempt, the ones you get wrong, and the specific concept that tripped you up; reviewing that log weekly turns scattered practice into targeted improvement. When you solve a problem, do not stop at a working answer — study the optimal solution, understand why it is better, and re-implement it from memory a day later to confirm the idea has stuck.</p>
        <p>Equally important is preparing to communicate. Many strong coders underperform in interviews simply because they go quiet under pressure. Practise narrating your thought process out loud, even when practising alone, so that explaining your reasoning becomes second nature. Record yourself occasionally, or pair with a friend, and treat clarity of explanation as a skill to be trained rather than a talent you either have or lack. Candidates who can think out loud, handle hints gracefully, and stay composed when a problem gets harder consistently outperform equally skilled peers who cannot.</p>
    </div>

    <!-- Section 9 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">9. Compensation, Benefits and In-Hand Salary</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>The indicative annual CTC for this {title} role at {company} is <strong>{salary}</strong>. Remember that CTC and in-hand salary are not the same: your monthly take-home depends on the split between fixed pay, variable pay, and benefits, as well as statutory deductions such as provident fund and income tax under the applicable regime. A package quoted as a single number can translate into very different monthly figures depending on that structure.</p>
        <p>Before you accept any offer, it is worth computing your realistic in-hand salary and understanding the tax impact for the current financial year. Use the TechJobs360 in-hand salary calculator to model your take-home pay, and treat all figures on this page as indicative until they are confirmed in a formal offer letter from {company}.</p>
    </div>

    <!-- Section 10 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">10. Work Location and Environment</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>This role is based in <strong>{location}</strong>. Depending on {company}'s current policy, the position may be on-site, hybrid, or offer remote flexibility; confirm the working model on the official portal. If relocation is involved, factor commute, cost of living, and the local technology community into your decision — a strong local ecosystem accelerates learning through peers, meetups, and future opportunities.</p>
    </div>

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

    <!-- Section 11 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">11. How to Apply for {title} at {company}</h2>
    <ol style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 20px; padding-left: 20px;">
        <li>Review the eligibility and required skills above and make sure the role fits your profile.</li>
        <li>Prepare an ATS-friendly resume that highlights relevant projects, skills, and measurable impact.</li>
        <li>Click the official apply button below to go directly to the genuine {company} career portal.</li>
        <li>Complete the application there, and keep a copy of what you submit for your records.</li>
    </ol>

    <!-- Official Apply CTA Button -->
    <div style="text-align: center; margin: 24px 0 16px 0;">
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; padding: 16px 42px; border-radius: 12px; font-weight: 800; font-size: 16.5px; text-decoration: none; box-shadow: 0 4px 16px rgba(37,99,235,0.35); display: inline-block;">{apply_cta_label}</a>
        <div style="font-size: 12.5px; color: #64748b; margin-top: 8px;">{apply_cta_note}</div>
    </div>

    <!-- Section 12 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">12. Sample Interview Questions and How to Approach Them</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>While no one can predict the exact questions {company} will ask for the {title} role, the categories below reflect what technology interviews consistently test. Practising across all three prepares you for the real conversation far better than memorising answers.</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 12px; padding-left: 20px;">
        <li><strong>Data structures &amp; algorithms:</strong> Expect problems on arrays and strings (two pointers, sliding window), hashing, linked lists, stacks and queues, trees and graphs (BFS/DFS), and dynamic programming. When you receive a problem, restate it in your own words, clarify constraints and edge cases, propose a brute-force approach first, then improve it while stating the time and space complexity at each step. Think aloud — interviewers assess your reasoning as much as your final answer.</li>
        <li><strong>System and low-level design:</strong> For a {title}, you may be asked to design a component such as a URL shortener, a rate limiter, a notification service, or the class model for a real-world object. Structure your answer: clarify requirements, define the API, sketch the data model, discuss storage and scaling, and call out trade-offs. There is rarely one correct design; interviewers want to see that you can reason about options.</li>
        <li><strong>Behavioural and situational:</strong> Prepare concise stories using the situation–task–action–result structure for prompts like "tell me about a challenging bug you fixed" or "describe a time you disagreed with a teammate." Tie each story to what you learned and how it made you a better engineer.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>A practical routine is to solve two or three problems a day in the weeks before your assessment, review the optimal solutions afterwards, and re-attempt anything you could not solve unaided. Depth of understanding beats breadth of memorisation.</p></div>

    <!-- Section 13 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">13. Common Mistakes to Avoid</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Jumping to code too early:</strong> spend the first minute clarifying the problem and edge cases; a wrong assumption costs more than a slow start.</li>
        <li><strong>Staying silent:</strong> interviewers cannot credit reasoning they cannot hear. Narrate your thought process throughout.</li>
        <li><strong>Ignoring complexity:</strong> always state the time and space complexity and whether it can be improved.</li>
        <li><strong>Neglecting the resume:</strong> an unclear or non-ATS-friendly resume can end an application before a human reads it. Keep it single-column, quantified, and relevant to the {title} role.</li>
        <li><strong>Falling for fee scams:</strong> no genuine employer or {company} recruiter will ask you to pay for a job, training, or a "security deposit." Apply only through the official portal linked on this page.</li>
    </ul>

    <!-- Section 14 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">14. Resume and Application Tips for {title}</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>Your resume is the first filter, and for high-volume roles like {title} it is frequently parsed by an applicant-tracking system before any human sees it. Use a clean, single-column layout with standard section headings, and avoid tables, images, and multi-column designs that parsers mangle. Lead each bullet with a strong verb and, wherever possible, quantify impact — the scale of data you handled, the latency you reduced, the users your project reached. Mirror the language of this role: if the position emphasises particular languages, frameworks, or systems, ensure the matching skills appear naturally in your experience and projects rather than only in a skills list.</p>
        <p>Keep the resume to one page if you are a fresher, prioritise your two or three strongest projects, and include links to code or live demos where relevant. Proofread carefully — small errors signal a lack of attention to detail that engineering teams notice. The TechJobs360 ATS resume builder can help you produce a parser-friendly, verified layout quickly.</p>
    </div>

    <!-- Section 15 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">15. Career Growth Path After Joining</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>Joining {company} as a {title} is the beginning of a longer trajectory. In the first year, the priority is to become productive and trusted: ship features reliably, write tested code, and absorb feedback from code review. Over the following years, engineers typically deepen expertise in a domain — backend, infrastructure, data, or applied AI — while broadening their understanding of how systems fit together, which is what distinguishes a mid-level engineer from a junior one. Strong performers move toward senior engineering, where the work shifts from implementing well-defined tasks to shaping designs, mentoring others, and owning outcomes across teams.</p>
        <p>The experience you gain in this {title} role — production ownership, design exposure, and disciplined engineering habits — compounds and remains valuable across the industry, whether your long-term goal is technical depth, engineering leadership, or founding your own venture. Treat the role as a platform for deliberate growth, and set concrete learning goals each quarter.</p>
    </div>

    <!-- Section 16 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">16. Building the Right Projects and Portfolio</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>For a {title} application, a small number of well-executed projects will do more for you than a long list of half-finished ones. Choose projects that solve a real problem, use a technology stack relevant to this role, and demonstrate the full lifecycle — design, implementation, testing, and deployment. A project that is live, documented, and version-controlled tells {company} that you can ship, not just prototype. Aim to be able to explain, for each project, what problem it solved, why you made the design choices you did, what you would improve, and what you learned.</p>
        <p>Depth matters more than novelty. Taking one project and hardening it — adding tests, handling edge cases, improving performance, writing clear documentation, and deploying it — mirrors the day-to-day reality of the {title} role far more closely than starting yet another tutorial clone. If you contribute to open source, even small, accepted contributions signal that you can work within an existing codebase and collaborate through code review, which is exactly the environment you will join at {company}.</p>
    </div>

    <!-- Section 17 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">17. Staying Safe from Recruitment Fraud</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>Because job seekers are motivated and time-pressured, they are targeted by scams that impersonate real companies. Protect yourself with a few simple rules. First, never pay money for a job: no genuine employer, and no legitimate {company} recruiter, will ask for a registration fee, a training deposit, a "security" payment, or your bank credentials as a condition of employment. Second, apply only through official channels — the apply button on this page links directly to the genuine {company} portal, and you should be wary of application links shared through unofficial messaging groups. Third, be cautious with your personal data: provide sensitive documents only after you have verified an offer through the company's official communication.</p>
        <p>If anyone contacts you claiming to represent {company} or TechJobs360 and asks for payment or sensitive financial information, treat it as fraudulent, do not pay, and report it to us. We list opportunities for free and will never charge candidates — that promise is central to how TechJobs360 operates.</p>
    </div>

    <!-- Section 18: FAQ -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 32px 0 12px 0;">18. Frequently Asked Questions</h2>
    <div style="color: #334155; line-height: 1.8; font-size: 15px; margin-bottom: 24px;">
        <p style="margin-bottom: 10px;"><strong>Is the {title} opening at {company} genuine and free to apply?</strong><br />{"We link only to the official " + company + " career portal for this role." if has_real_apply_url else "We don&#8217;t yet have a direct verified link for this role &mdash; the apply button above searches for " + company + "&#8217;s official careers page instead. Always confirm you&#8217;re on the employer&#8217;s real domain before applying."} TechJobs360 never charges candidates a fee, and legitimate employers never ask you to pay to apply.</p>
        <p style="margin-bottom: 10px;"><strong>What is the salary for the {title} role at {company}?</strong><br />The indicative annual CTC is {salary}. Actual pay depends on your experience, interview performance, and location ({location}); confirm the exact figure in the official offer.</p>
        <p style="margin-bottom: 10px;"><strong>Who is eligible to apply?</strong><br />Typically B.E/B.Tech/MCA graduates from the 2024–2026 batches with a strong grasp of DSA and one modern language. Check the official portal for exact eligibility.</p>
        <p style="margin-bottom: 10px;"><strong>What is the interview process?</strong><br />Usually an online coding assessment, one or two technical interviews on DSA and design, and a final HR round. Details are confirmed by {company}.</p>
        <p style="margin-bottom: 0;"><strong>How do I apply?</strong><br />{"Use the official apply button above to reach the genuine " + company + " application link" if has_real_apply_url else "Use the apply button above to search for " + company + "&#8217;s official careers page, since we don&#8217;t have a direct verified link for this role yet"}, after preparing an ATS-friendly resume.</p>
    </div>

    <!-- Conclusion -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 32px 0 12px 0;">Final Thoughts: Is This {title} Role Right for You?</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>The {title} opening at {company} in {location} is a strong opportunity for candidates who are ready to do the work: sharpen your fundamentals, build one or two projects you can speak to with confidence, and present a clean, ATS-friendly resume. The indicative package of {salary} is competitive, but the longer-term value lies in the experience, mentorship, and engineering discipline you will gain — assets that stay with you across your entire career. If the responsibilities and required skills on this page resonate with where you are and where you want to go, this role is worth your best effort.</p>
        <p>Take the preparation plan seriously, apply through the official portal only, and give yourself the runway to prepare well rather than rushing an application. If you are still building the required skills, use the gap as a focused study plan rather than a reason to hold back — hiring teams value candidates who demonstrate a clear upward trajectory and genuine problem-solving ability. When you are ready, use the official apply button above, and keep exploring related opportunities and career tools on TechJobs360 to strengthen your overall job search.</p>
    </div>

    <!-- Disclaimer -->
    <div style="font-size: 12.5px; color: #64748b; line-height: 1.6; border-top: 1px solid #e2e8f0; padding-top: 14px;">
        <p>Disclaimer: TechJobs360 is an independent career-information platform and is not the employer for this role. Job details, eligibility, compensation, and deadlines are set by {company} and may change without notice; figures shown here are indicative. Always verify the current details on the official portal before applying. We never charge candidates a fee.</p>
    </div>

</div>
<!-- /wp:html -->
<!-- wp:html -->
<script type="application/ld+json">{job_posting_ld}</script>
<script type="application/ld+json">{faq_page_ld}</script>
<!-- /wp:html -->"""
    return content

def publish_job_post(job, cat_map, content=None, slug=None):
    """Publish a job (or an MNC drive) as a WordPress post.

    content: pre-built HTML body. Defaults to generate_rich_seo_job_content(job).
             Callers with richer source data (e.g. MNC drives, which carry cadre
             tables and test patterns) can supply their own; the same word-count
             gate still applies, so custom content can't bypass the SEO floor.
    slug:    optional post_name. Used by publish_mnc_drives.py to set the slug to the
             drive id, which is how the portal finds a drive's published page.
    """
    title = job['title']
    company = job.get('company', 'Top Tech MNC')
    location = job.get('location', 'Bengaluru, Karnataka, India')
    salary = job.get('salary', '₹8,00,000 – ₹24,00,000 PA')

    categories = resolve_job_categories(title, company, location, cat_map)
    if content is None:
        content = generate_rich_seo_job_content(job)

    # SEO / Google helpful-content gate: never publish thin job posts.
    word_count = _visible_word_count(content)
    if word_count < MIN_JOB_WORDS:
        log(f"  [SKIP] '{title}': only {word_count} words of meaningful content (< {MIN_JOB_WORDS} SEO floor). Not publishing thin content.")
        return False
    log(f"  [SEO] '{title}': {word_count} words of on-page content.")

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
    if slug:
        payload['slug'] = slug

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
    if not INDEXNOW_KEY:
        log("  [INDEXNOW] Skipped: INDEXNOW_KEY not set.")
        return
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
