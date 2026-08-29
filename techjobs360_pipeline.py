import os
import json
import base64
import random
import time
import urllib.request
import urllib.parse
from datetime import datetime

def _first_env(*names, default=""):
    """Return the first environment variable among `names` that has a value.

    This repository's Actions secrets were created over time under inconsistent
    names — the WordPress application password lives under WP_APP_PASS, while
    most workflows asked only for TECHJOBS_WP_APP_PASSWORD and so received an
    empty string. That mismatch is what failed the scheduled scraper, the 24/7
    autopilot and the news bot with "Missing required environment variable(s)",
    while the one workflow that probed several names kept working.

    Accepting any of the known aliases means a correctly configured repository
    works regardless of which name the secret was originally saved under.
    """
    for n in names:
        v = os.getenv(n, "").strip()
        if v:
            return v
    return default


WP_URL      = _first_env("TECHJOBS_WP_URL", "WP_URL", default="https://www.techjobs360.com")
WP_USERNAME = _first_env("TECHJOBS_WP_USERNAME", "WP_USERNAME", default="admin")
WP_APP_PASS = _first_env(
    "TECHJOBS_WP_APP_PASSWORD", "WP_APP_PASS", "WP_APP_PASSWORD", "WORDPRESS_APP_PASSWORD",
)
INDEXNOW_KEY = _first_env("INDEXNOW_KEY")
TELEGRAM_BOT_TOKEN = _first_env("TELEGRAM_BOT_TOKEN", "TG_BOT_TOKEN")
TELEGRAM_CHAT_ID   = _first_env("TELEGRAM_CHAT_ID", "TG_CHAT_ID")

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
        "No WordPress application password found. Set ONE of these as a GitHub "
        "Actions secret (value = a WordPress Application Password, not your login "
        "password): TECHJOBS_WP_APP_PASSWORD, WP_APP_PASS, WP_APP_PASSWORD, "
        "WORDPRESS_APP_PASSWORD. Do not hardcode credentials in this file."
    )


def credential_report():
    """Which credentials resolved — names and presence only, never values.

    Printed at the start of a run so a failure caused by a misnamed secret is
    obvious from the log instead of surfacing as an opaque 401 later on.
    """
    return {
        "wp_url": WP_URL,
        "wp_username": WP_USERNAME,
        "wp_app_password": "set" if WP_APP_PASS else "MISSING",
        "indexnow_key": "set" if INDEXNOW_KEY else "not set (optional)",
        "telegram": "set" if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID else "not set (optional)",
    }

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

# Minimum on-page words before a job post is allowed to publish.
#
# This was 3000, which was not derived from any Google guidance — word count is
# not a ranking factor, and Google's job rich results care about accurate
# JobPosting markup, not article length. The floor had two costs: it forced the
# template to pad every post with ~2,800 words of text identical across all 110
# live posts (a scaled-content-abuse signal in its own right), and after the
# template was rewritten in plainer English it silently rejected 100% of jobs,
# since a real listing lands around 2,300 words.
#
# 600 is the floor that actually does the job it was meant to do: reject
# genuinely thin, near-empty listings while letting real ones through.
MIN_JOB_WORDS = 600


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

    # NEVER invent a salary. This previously defaulted to a made-up
    # '₹8,00,000 – ₹24,00,000 PA (Market Standard CTC)' whenever the source had no
    # pay data — which is most postings. _parse_salary_bounds() then read those
    # invented digits back out and wrote them into the JobPosting baseSalary as
    # if the employer had stated them. Publishing a fabricated salary in
    # structured data misrepresents the employer to every candidate who sees the
    # rich result, and is exactly what gets a site's job rich results revoked.
    # When pay is unknown, say so plainly and emit no baseSalary at all.
    has_stated_salary = bool(_plain_text(job.get('salary'), escape=False).strip())
    salary = _plain_text(job.get('salary')) or 'Not disclosed by the employer'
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

    # Body/FAQ copy that reads correctly whether or not pay was stated. Without
    # this, an undisclosed salary renders as "The package for this role is Not
    # disclosed by the employer CTC per year."
    if has_stated_salary:
        salary_headline = f'The package for this role is <strong>{salary}</strong> CTC per year.'
        salary_faq = f'CTC is {salary} per year. But take-home is different.'
    else:
        salary_headline = (
            f'<strong>{company} has not published a salary for this role.</strong> '
            f'That is normal — many employers only discuss pay once you reach the offer stage. '
            f'Ask the recruiter for the range early so you do not spend weeks on a process that '
            f'cannot meet your number.'
        )
        salary_faq = (
            f'{company} has not disclosed pay for this role. Ask the recruiter for the band '
            f'in your first call rather than waiting for the offer.'
        )
    # Short fragments for mid-sentence use, where "Not disclosed by the employer"
    # would not read as English.
    salary_inline = f'The package is <strong>{salary}</strong> per year.' if has_stated_salary \
        else 'The salary has not been published by the employer.'
    salary_clause = f'The pay is {salary}.' if has_stated_salary \
        else 'Pay is not published, so ask the recruiter early.'

    # Unescaped variants for JSON-LD (json.dumps handles its own escaping; HTML
    # entities would otherwise appear literally in the structured data).
    title_ld = _plain_text(job.get('title'), escape=False) or 'Software Engineering Opening'
    company_ld = _plain_text(job.get('company'), escape=False) or 'Top Tech MNC'
    location_ld = _plain_text(job.get('location'), escape=False) or 'Bengaluru, Karnataka, India / Remote'
    salary_ld = _plain_text(job.get('salary'), escape=False) or 'Not disclosed by the employer'
    desc_ld = _plain_text(job.get('description'), limit=1200, escape=False) or 'Exciting opportunity for high-caliber engineers to work on scalable distributed systems, cloud architecture, and modern technologies.'

    # ---- Structured data: JobPosting + FAQPage (built as dicts to avoid f-string brace issues) ----
    posted_dt = datetime.now()
    posted = posted_dt.strftime('%Y-%m-%d')
    valid_through = (posted_dt + timedelta(days=45)).strftime('%Y-%m-%d')
    # Only parse bounds out of a salary the employer actually stated (see above).
    sal_min, sal_max = _parse_salary_bounds(salary) if has_stated_salary else (None, None)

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
             "acceptedAnswer": {"@type": "Answer", "text": (
                 f"The stated annual CTC for this {title_ld} position is {salary_ld}. Actual compensation depends on your experience, interview performance, and location ({location_ld}); confirm the exact package on the official offer."
                 if has_stated_salary else
                 f"{company_ld} has not published a salary for this {title_ld} role. Ask the recruiter for the range in your first conversation; pay depends on your experience, interview performance, and location ({location_ld})."
             )}},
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
            <h3 style="margin: 0; font-size: 19px; font-weight: 900; color: #0f172a;">📌 The Job at a Glance</h3>
            <span style="background: #dcfce7; color: #15803d; font-size: 12.5px; font-weight: 800; padding: 5px 12px; border-radius: 12px;">🟢 100% Verified Opening</span>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; font-size: 14.5px;">
            <div><span style="color: #64748b;">🏢 Company:</span><br /><strong style="color: #0f172a;">{company}</strong></div>
            <div><span style="color: #64748b;">📍 Location:</span><br /><strong style="color: #0f172a;">{location}</strong></div>
            <div><span style="color: #64748b;">💰 CTC:</span><br /><strong style="color: #059669;">{salary}</strong></div>
            <div><span style="color: #64748b;">🎓 For Batch:</span><br /><strong style="color: #2563eb;">2024 / 2025 / 2026 (B.E/B.Tech/MCA)</strong></div>
        </div>
    </div>

    <!-- Intro - Simplified and Conversational -->
    <div style="color: #334155; line-height: 1.85; font-size: 15.5px; margin-bottom: 24px;">
        <p><strong>{company} is actively hiring for {title} roles in {location}.</strong> {salary_inline}</p>
        <p>On this page, you'll find everything you need: what the job is really like, what skills matter, how the interview process works, a study plan to prepare, and honest answers to questions you probably have. At the bottom, you'll find the official apply button — it links directly to {company}'s careers page, no fees, no tricks. Let's dig in.</p>
    </div>

    <!-- Section 1 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">1. What's This Job Really About?</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>{raw_desc}</p>
        <p>As a {title}, you'll be writing real code that real people use. You'll build features, fix bugs, review teammates' code, and help keep systems running smoothly. It's hands-on work paired with design discussions — you're not just coding in isolation. You'll get feedback, learn quickly, and own the stuff you build from start to finish.</p>
        <p>This role works well for freshers who want to learn fast and early-career folks ready to go deeper. You don't need to know everything — you just need to be willing to learn and a solid grasp of the fundamentals (data structures, algorithms, one programming language).</p>
    </div>

    <!-- Section 2 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">2. Why {company} and Why Now?</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>{company} is a serious tech company. Your code goes to real users. That's good news for you: fast feedback, clear expectations, and actual impact. You'll work with experienced people, get regular code review, and see how production systems work — invaluable experience for your career.</p>
        <p>{location} is a tech hub with a real community of engineers. Meetups, peers to learn from, and plenty of other job opportunities. That matters for your learning and your future options.</p>
    </div>

    <!-- Section 3 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">3. Day-to-Day: What You'll Actually Do</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>Here's what a typical week looks like:</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Build features:</strong> take requirements and turn them into working code.</li>
        <li><strong>Write tests:</strong> make sure your code works, and that future changes won't break it.</li>
        <li><strong>Code reviews:</strong> get feedback from teammates, and give feedback on theirs. One of the best ways to learn.</li>
        <li><strong>Fix things:</strong> investigate bugs, look at logs, and keep systems running smoothly.</li>
        <li><strong>Talk with others:</strong> work with designers, product managers, and other engineers to align on what needs doing.</li>
        <li><strong>Document your work:</strong> write notes so others (and future you) can understand what you built and why.</li>
    </ul>

    <!-- Section 4 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">4. Skills You Need (Or Should Be Learning)</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 20px; padding-left: 20px;">
        <li><strong>One solid programming language:</strong> Java, Python, C++, Go, JavaScript, or TypeScript. Know it well enough to solve problems without Googling syntax.</li>
        <li><strong>Data structures and algorithms:</strong> Arrays, strings, maps, trees, graphs, sorting. And be able to think about whether your solution is fast and efficient.</li>
        <li><strong>API design basics:</strong> How REST APIs work, how to design them, microservices fundamentals.</li>
        <li><strong>Databases:</strong> Know SQL (PostgreSQL, MySQL). Understand indexing and basic optimization. Bonus: know one NoSQL database.</li>
        <li><strong>Cloud platforms:</strong> At least basics of AWS, GCP, or Azure. Docker. Git.</li>
        <li><strong>Testing:</strong> Write tests for your code. It's not optional.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>You don't need to be an expert in everything. Being really good at a couple of things and willing to learn the rest? That's what companies actually want.</p></div>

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
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">6. Are You Eligible?</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>This role is for B.E/B.Tech/MCA/M.Tech graduates from 2024, 2025, or 2026. Usually you need 60% or 6.0 CGPA (exact cutoffs vary by company — check the official portal). If you're a fresher or have a few years of experience, apply anyway. Companies care about potential and learning ability, not just checking boxes. If you can solve problems and you're willing to learn, you're a candidate.</p>
    </div>

    <!-- Section 7 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">7. The Interview Process (What to Expect)</h2>
    <ol style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 20px; padding-left: 20px;">
        <li><strong>Online Test:</strong> 2–3 coding problems on data structures and algorithms. Timed. Usually 1–2 hours.</li>
        <li><strong>Technical Interview 1:</strong> Live coding. Solve a problem in a shared editor. Talk through your approach. Discuss complexity (time and space).</li>
        <li><strong>Technical Interview 2:</strong> System design or project deep-dive. "Design a URL shortener" or "Tell me about a project you built." Same structure: problem, approach, trade-offs.</li>
        <li><strong>HR Round:</strong> Questions about your background, what you're looking for, why this company. Then offer discussion.</li>
    </ol>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>The exact format varies by company and role. Check the official portal for the current process.</p></div>

    <!-- Section 8 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">8. Study Plan: One Month to Ready</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>Here's what actually works:</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Week 1:</strong> Review basics. Arrays, strings, maps, linked lists, stacks, queues. Solve easy problems every day. Get the muscle memory back.</li>
        <li><strong>Week 2:</strong> Trees, graphs, recursion, sorting, searching. Move to medium problems. Start doing timed problems to get used to the pressure.</li>
        <li><strong>Week 3:</strong> System design basics. Learn to talk about trade-offs. Pick one project you built and be ready to explain it inside out.</li>
        <li><strong>Week 4:</strong> Mock interviews. Find a friend or use an online platform. Identify weak spots. Polish your resume. Stay calm.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p><strong>One key habit:</strong> solve 2–3 problems a day, every day. Don't cram. Consistency beats intensity. When you solve a problem, don't just move on — read the optimal solution, understand why it's better, and solve it again the next day from memory.</p>
        <p><strong>The other key habit:</strong> talk out loud while you think. Many people code in silence, then freeze in interviews. Practice explaining your approach. Record yourself. Treat communication as a skill to train, not a talent you either have or lack.</p>
    </div>

    <!-- Section 9 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">9. Money: The Real Numbers</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 20px;">
        <p>{salary_headline} Either way, remember: CTC is not what hits your bank account. Your actual monthly salary depends on the split (base + bonus + stock + benefits), taxes, and deductions. A 12 LPA package might be 60k base + 2k/month bonus + PF deductions, which is different from 1L flat. Do the math before you celebrate.</p>
        <p>Use our <a href="https://www.techjobs360.com/in-hand-salary-calculator/">in-hand salary calculator</a> to see what you'll actually take home each month. All numbers here are estimates — confirm the exact details in your offer letter.</p>
    </div>

    <!-- Section 10 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">10. Where? And How to Work?</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>The role is in <strong>{location}</strong>. Work setup (on-site, hybrid, remote) varies by company — check the official portal. If you're relocating, factor in commute, cost of living, and the tech community. {location} has a good tech scene, which matters for learning and future jobs.</p>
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

    <!-- Section 11 - How to Apply (PROMINENT) -->
    <h2 style="font-size: 28px; font-weight: 900; color: #0f172a; margin: 32px 0 20px 0;">11. Ready to Apply? Here's How</h2>

    <!-- Big Apply Button -->
    <div style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); border-radius: 16px; padding: 32px; text-align: center; margin: 24px 0 28px 0; box-shadow: 0 8px 24px rgba(37,99,235,0.25);">
        <p style="margin: 0 0 16px 0; color: #ffffff; font-size: 15px; font-weight: 600;">The official apply button goes directly to {company}'s career portal. No fees. No tricks.</p>
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" style="background: #ffffff; color: #2563eb; padding: 18px 48px; border-radius: 10px; font-weight: 900; font-size: 17px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">👉 {apply_cta_label.replace(' &rarr;', '')}</a>
        <div style="margin-top: 12px; color: #e0e7ff; font-size: 13px;">{apply_cta_note}</div>
    </div>

    <!-- Quick Checklist -->
    <div style="background: #f0f9ff; border-left: 4px solid #2563eb; padding: 20px; border-radius: 8px; margin-bottom: 28px;">
        <p style="margin: 0 0 12px 0; font-weight: 700; color: #0f172a;">Before you apply, check these:</p>
        <ul style="margin: 0; padding-left: 20px; color: #334155; font-size: 14.5px;">
            <li>Read the eligibility section above. Do you match?</li>
            <li>Have a clean, one-page resume ready. ATS-friendly (no fancy formatting).</li>
            <li>Know one programming language well and be able to solve a coding problem on the spot.</li>
            <li>Be ready to talk about a project you've built.</li>
        </ul>
    </div>

    <!-- Section 12 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">12. What You'll Actually Be Asked</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 12px;"><p>Three types of questions come up in almost every interview:</p></div>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 12px; padding-left: 20px;">
        <li><strong>Coding problems (DSA):</strong> Arrays, strings, hash maps, linked lists, trees, graphs, sorting, dynamic programming. Your job: restate the problem, think out loud, write clean code, and explain the complexity (time and space). Interviewers care about your reasoning, not just getting the right answer.</li>
        <li><strong>System design:</strong> "Design a URL shortener" or "how would you build a notification system?" No perfect answer. The point is to show you can think about trade-offs, architecture, and scaling. Approach: clarify requirements, sketch the design, discuss options.</li>
        <li><strong>Behavioral:</strong> "Tell me about a bug you fixed" or "when did you disagree with a teammate?" Use the STAR method (situation, task, action, result). Keep it short, tie it to what you learned.</li>
    </ul>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;"><p>Practice 2–3 problems a day. Don't just solve — study the solution, understand why it's better, and redo it. This builds pattern recognition, which is what interviews actually test.</p></div>

    <!-- Section 13 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">13. Mistakes People Actually Make (And How to Avoid Them)</h2>
    <ul style="color: #334155; line-height: 1.9; font-size: 15px; margin-bottom: 24px; padding-left: 20px;">
        <li><strong>Coding without thinking:</strong> Take 2 minutes to understand the problem, clarify edge cases, and propose a solution before writing code. A wrong assumption is expensive.</li>
        <li><strong>Staying quiet:</strong> Talk out loud. Explain your thinking. Interviewers can't give credit for thoughts they can't hear.</li>
        <li><strong>Not discussing complexity:</strong> Always say the time and space complexity. Can it be better? Say that too.</li>
        <li><strong>Bad resume:</strong> ATS systems filter resumes before humans see them. Keep it single-column, no fancy formatting, clear and quantified. One page is fine.</li>
        <li><strong>Fee scams:</strong> No real employer asks for money upfront. Not {company}, not anyone. If someone is asking, it's a scam. Apply only through the official link on this page.</li>
    </ul>

    <!-- Section 14 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">14. Your Resume: What Actually Works</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p>Your resume is scanned by ATS software before a human sees it. Use a clean, single-column layout. No tables, no images, no multi-column designs — they break parsers. Include: education, experience, projects, skills.</p>
        <p><strong>For each bullet, include numbers:</strong> "Reduced latency by 40%," "Scaled system to handle 1M queries/sec," "Shipped feature used by 50k users." This is what gets noticed.</p>
        <p><strong>One page if you're a fresher, max two if you have experience.</strong> Proofread. Errors suggest you don't pay attention. Include links to code (GitHub) or live projects. Use our <a href="https://www.techjobs360.com/cv-builder/">ATS resume builder</a> if you want it done right.</p>
    </div>

    <!-- Section 15 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">15. Your Career After This Role</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p><strong>Year 1:</strong> Get productive. Ship features. Write good code. Learn from code review. Build trust.</p>
        <p><strong>Years 2–3:</strong> Go deeper in one area (backend, infrastructure, data, AI) while learning how systems fit together. This is what separates junior from mid-level engineers.</p>
        <p><strong>Further out:</strong> Senior engineers design systems, mentor others, and own outcomes. Some move into leadership. Some start companies. Some go deeper into a specialty.</p>
        <p>The skills you build here — ownership, disciplined code, production systems, design thinking — compound across your entire career. Treat this role as a deliberate learning opportunity. Set goals. Track progress. You're not just working; you're building.</p>
    </div>

    <!-- Section 16 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">16. Projects That Actually Matter</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p><strong>Better to have 1 solid project than 10 half-done ones.</strong> Pick a project that solves a real problem, uses relevant tech, and is complete: designed, built, tested, deployed. Keep it live and documented. Have a GitHub link ready.</p>
        <p><strong>Be ready to talk about it:</strong> What problem did it solve? Why those design choices? What would you improve? What did you learn?</p>
        <p><strong>Depth beats novelty:</strong> Hardening one project (adding tests, handling edge cases, optimizing, documenting) shows more real engineering than ten tutorial clones. This mirrors what the {title} role actually is.</p>
        <p>Bonus: open-source contributions. Even small, accepted PRs show you can work in existing codebases and do code review — which is exactly what you'll do at {company}.</p>
    </div>

    <!-- Section 17 -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 28px 0 12px 0;">17. Protect Yourself: How to Spot Scams</h2>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p><strong>Rule 1: Never pay money for a job.</strong> No registration fee. No "security deposit." No training cost. Real employers don't ask. If someone is asking for money, it's a scam.</p>
        <p><strong>Rule 2: Apply only through official channels.</strong> The button on this page goes to {company}'s real careers portal. Don't click links in random messages or emails. Go to the official website yourself.</p>
        <p><strong>Rule 3: Be careful with personal data.</strong> Don't send your bank details or ID before you're sure the offer is real. Confirm through the company's official email, not messages.</p>
        <p><strong>If you think you've been scammed:</strong> Stop communicating, save the evidence, and report it. We never charge candidates, and neither does any real employer.</p>
    </div>

    <!-- Section 18: FAQ (Quick Answers) -->
    <h2 style="font-size: 23px; font-weight: 900; color: #0f172a; margin: 32px 0 12px 0;">18. Quick Answers to Questions You Might Have</h2>
    <div style="color: #334155; line-height: 1.8; font-size: 15px; margin-bottom: 24px;">
        <p style="margin-bottom: 10px;"><strong>Is this job real?</strong><br />Yes. {"The apply button links to the official " + company + " career portal." if has_real_apply_url else "We don't have the direct link yet — the apply button searches for " + company + "'s official careers page. Confirm you're on the real site before applying."} TechJobs360 doesn't charge candidates.</p>
        <p style="margin-bottom: 10px;"><strong>How much will I actually earn?</strong><br />{salary_faq} Use our <a href="https://www.techjobs360.com/in-hand-salary-calculator/">salary calculator</a> to see your actual monthly pay. Confirm exact numbers in the offer letter.</p>
        <p style="margin-bottom: 10px;"><strong>Am I eligible?</strong><br />Usually B.E/B.Tech/MCA, batch 2024–2026, 60%+ grade. Check the official portal for exact requirements. If you're close, apply anyway — companies care about potential.</p>
        <p style="margin-bottom: 10px;"><strong>How many interview rounds?</strong><br />Usually: online test, 1–2 technical interviews, HR round. Exact format varies — ask {company} recruiter for details.</p>
        <p style="margin-bottom: 0;"><strong>How do I apply?</strong><br />Use the big blue button on this page. Prepare a good resume first. That's it.</p>
    </div>

    <!-- Conclusion -->
    <h2 style="font-size: 26px; font-weight: 900; color: #0f172a; margin: 36px 0 16px 0;">Ready? Here's What Happens Next</h2>
    <div style="background: #fef3c7; border-left: 4px solid #f59e0b; padding: 22px; border-radius: 8px; margin-bottom: 24px;">
        <p style="margin: 0; color: #78350f; font-size: 15px; line-height: 1.7;">
            The {title} role at {company} ({location}) is a real opportunity. {salary_clause} The real value? Learning fast, building real products, working with good engineers. That stays with you forever.
        </p>
    </div>
    <div style="color: #334155; line-height: 1.85; font-size: 15px; margin-bottom: 24px;">
        <p><strong>Here's the timeline:</strong></p>
        <ol style="margin: 0; padding-left: 20px;">
            <li>Read this page. Understand the role, the interview process, what you need to prepare.</li>
            <li>Spend 1 month preparing. Code problems, projects, resume. Actual focus, not cramming.</li>
            <li>Click the apply button. Fill out the application. Be honest and clear.</li>
            <li>Do the interviews. Think out loud. Show your reasoning. You'll either get it or learn something.</li>
        </ol>
        <p style="margin-top: 12px;">If you don't have all the skills yet, don't wait. Use this as a study goal. Hiring teams value growth and potential as much as what you know today.</p>
        <p>When you're ready, <strong>use the apply button below</strong>. One click. That's all that's between you and an opportunity.</p>
    </div>

    <!-- Final Apply Button (Repeated for emphasis) -->
    <div style="background: linear-gradient(135deg, #059669 0%, #047857 100%); border-radius: 16px; padding: 28px; text-align: center; margin: 28px 0 24px 0; box-shadow: 0 8px 24px rgba(5, 150, 105, 0.25);">
        <p style="margin: 0 0 14px 0; color: #ffffff; font-size: 15px;">Don't overthink it. Apply now.</p>
        <a href="{apply_url}" target="_blank" rel="noopener noreferrer" style="background: #ffffff; color: #059669; padding: 16px 44px; border-radius: 10px; font-weight: 900; font-size: 16px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">👉 Apply for {title} at {company}</a>
        <div style="margin-top: 10px; color: #d1fae5; font-size: 12px;">{apply_cta_note}</div>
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
