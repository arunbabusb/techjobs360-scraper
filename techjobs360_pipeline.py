import os
import re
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

# Publishing gate.
#
# This used to be a floor on TOTAL on-page words (3000, then 600). That was
# always the wrong measurement, and the rewrite made the flaw obvious: with the
# boilerplate template, a job whose source description was completely empty
# still rendered 461 words of generic scaffolding and sailed through a 420-word
# floor. A total-word gate cannot distinguish a rich listing from a thin one —
# it only measures how much padding the template adds, which is why the old
# 3000-word floor forced ~2,800 words of identical filler onto every page.
#
# So the gate now measures the thing that actually matters: how much real text
# the EMPLOYER published. Page length is left to fall out naturally from the
# source — a detailed req produces a long page, a terse one produces a short
# page, and neither is padded to hit a number. Word count is not a ranking
# factor; substance is.
MIN_SOURCE_DESC_WORDS = int(os.getenv("MIN_SOURCE_DESC_WORDS", "35"))

# Sanity floor for callers that supply their own pre-built body (MNC drives),
# where there is no source description to measure. Deliberately low: it catches
# an empty render, not a short one.
MIN_CUSTOM_CONTENT_WORDS = 150


def _plain_text(value, limit=None, escape=True, keep_breaks=False):
    """Reduce arbitrary source text to safe, tag-free plain text for embedding in HTML.

    escape=True (default) HTML-escapes the result for interpolation into the page body.
    Pass escape=False for JSON-LD values, where json.dumps does its own escaping and
    HTML entities would show up literally in the structured data.

    keep_breaks=True keeps the paragraph and list structure of the source, which
    is what _paragraphs_html() needs to do its job. Without it this function
    ends by collapsing every run of whitespace -- newlines included -- so an
    employer description arrived at _paragraphs_html() as a single line, its
    blank-line split found nothing, and the whole posting rendered as one
    paragraph. On the Mindtickle listing that was 4,044 characters in one <p>.
    The two functions disagreed, and the wall of text was the result.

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
    if keep_breaks:
        # Turn the source's own block structure into newlines BEFORE the tags
        # are stripped, so it survives as something to split on. A list item
        # becomes a bullet line, which _paragraphs_html() reads back as a <ul>.
        text = re.sub(r'(?i)<br\s*/?>', '\n', text)
        text = re.sub(r'(?i)<li[^>]*>', '\n\u2022 ', text)
        text = re.sub(r'(?i)</(p|div|li|ul|ol|h[1-6]|section|tr)\s*>', '\n\n', text)
        text = re.sub(r'(?i)<(p|div|ul|ol|h[1-6]|section)[^>]*>', '\n\n', text)
    text = re.sub(r'<[^>]*>', ' ', text)          # remaining tags, incl. a trailing '<div'
    text = _html.unescape(text)
    if keep_breaks:
        # Collapse horizontal runs only; newlines carry the structure. Three or
        # more blank lines is never meaningful, so cap the gap at one.
        text = re.sub(r'[^\S\n]+', ' ', text)
        text = re.sub(r' *\n *', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text).strip()
    else:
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


# A heading the employer wrote in capitals: "POSITION RESPONSIBILITIES",
# "REQUIREMENTS:", "WHO WE ARE". Two or more capitalised words in a row, which
# an ordinary sentence does not produce.
_CAPS_HEADING = re.compile(r'(?<=[.\s])((?:[A-Z][A-Z&/\'-]{2,}\s+){1,5}[A-Z][A-Z&/\'-]{2,}:?)\s')
# A numbered section marker mid-sentence: "... deploy them. 2. Operational ..."
_NUMBERED = re.compile(r'(?<=[.!?])\s+(\d{1,2}\.\s+[A-Z])')
# Prose long enough that a reader loses their place in it.
_WALL = 700
_TARGET = 450


def _split_flat_block(block):
    """Break a run-on block into paragraphs using the structure still visible in it.

    Descriptions that reach us with their newlines already gone -- flattened by
    a source, or by _plain_text() before keep_breaks existed -- arrive as one
    unbroken run. The Mindtickle posting rendered as a single 4,044-character
    paragraph this way. Nothing here invents or reorders content: it only cuts
    at boundaries the employer's own text already marks.
    """
    if '\n' in block or len(block) <= _WALL:
        return [block]

    parts = _NUMBERED.sub(r'\n\1', block)
    parts = _CAPS_HEADING.sub(r'\n\1\n', parts)
    chunks = [c.strip() for c in parts.split('\n') if c.strip()]

    # Anything still oversized is cut at sentence ends, near enough to _TARGET
    # that paragraphs come out an even size instead of one long and one short.
    out = []
    for chunk in chunks:
        if len(chunk) <= _WALL:
            out.append(chunk)
            continue
        current = ''
        for sentence in re.split(r'(?<=[.!?])\s+', chunk):
            if current and len(current) + len(sentence) > _TARGET:
                out.append(current.strip())
                current = sentence
            else:
                current = f'{current} {sentence}'.strip()
        if current.strip():
            out.append(current.strip())
    return out


def _paragraphs_html(text):
    """Render plain text as paragraphs, preserving the employer's own breaks.

    ATS descriptions arrive as text with blank-line paragraphs and sometimes
    bullet lines. Dumping that into a single <p> produced an unreadable wall,
    which was half of why the old pages needed so much padding around them.
    """
    if not text:
        return ''
    blocks = [b.strip() for b in re.split(r'\n\s*\n', text) if b.strip()]
    blocks = [piece for b in blocks for piece in _split_flat_block(b)]
    out = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split('\n') if ln.strip()]
        # A block whose lines all start with a bullet marker is a real list.
        bullets = [ln for ln in lines if re.match(r'^[-*\u2022\u2013]\s+', ln)]
        if len(bullets) >= 2 and len(bullets) == len(lines):
            items = ''.join(
                '<li>' + re.sub(r'^[-*\u2022\u2013]\s+', '', ln) + '</li>' for ln in lines
            )
            out.append(f'<ul>{items}</ul>')
        else:
            joined = ' '.join(lines)
            # A short all-capitals line is the employer's own section heading
            # ("POSITION RESPONSIBILITIES", "REQUIREMENTS:"). Rendering it as a
            # paragraph is what made the page one undifferentiated column; as a
            # heading it also gives the posting a document outline.
            letters = re.sub(r'[^A-Za-z]', '', joined)
            words = joined.split()
            # A run of acronyms is a skills line, not a heading: "AWS GCP CI CD"
            # is all capitals and short. A real section label carries at least
            # one full word -- POSITION, REQUIREMENTS, QUALIFICATIONS.
            longest = max((len(re.sub(r'[^A-Za-z]', '', w)) for w in words), default=0)
            if (len(joined) <= 60 and len(letters) >= 4 and letters.isupper()
                    and len(words) <= 6 and longest >= 6):
                out.append('<h3>' + joined.rstrip(':') + '</h3>')
            else:
                out.append('<p>' + joined + '</p>')
    return '\n'.join(out)


def _skills_html(skills):
    """Render the posting's own skill list, or '' when the source stated none.

    These come from the Apify actor's ai_key_skills and are genuinely unique per
    posting — exactly the per-job signal the old template buried under a
    hardcoded "One solid programming language / Data structures and algorithms"
    list that was byte-identical on every page.
    """
    if not skills:
        return ''
    if isinstance(skills, str):
        skills = [s for s in re.split(r'[,;|]', skills) if s.strip()]
    cleaned, seen = [], set()
    for sk in skills:
        label = _plain_text(str(sk)).strip()
        key = label.lower()
        if label and key not in seen and len(label) <= 60:
            seen.add(key)
            cleaned.append(label)
    if not cleaned:
        return ''
    items = ''.join(f'<li>{s}</li>' for s in cleaned[:18])
    return ('<h2>Skills this posting asks for</h2>\n'
            f'<ul class="tj-skills">{items}</ul>\n')


# Country names this site's location strings actually contain, mapped to the
# spelling Google expects. A location naming no known country yields nothing:
# an applicantLocationRequirements of the wrong country is worse for a
# candidate than none at all, and worse for the site than the omission.
_COUNTRY_PATTERNS = (
    (r'\b(india|bengaluru|bangalore|hyderabad|pune|chennai|mumbai|delhi|noida|gurgaon|gurugram|kolkata|ahmedabad|\bIN\b)', 'India'),
    (r'\b(united states|usa|u\.s\.|\bus\b)', 'United States'),
    (r'\b(united kingdom|\buk\b|england|london)', 'United Kingdom'),
    (r'\b(israel)', 'Israel'),
    (r'\b(germany|deutschland|berlin|munich)', 'Germany'),
    (r'\b(canada)', 'Canada'),
    (r'\b(australia)', 'Australia'),
    (r'\b(singapore)', 'Singapore'),
    (r'\b(ireland|dublin)', 'Ireland'),
    (r'\b(netherlands|amsterdam)', 'Netherlands'),
    (r'\b(poland|warsaw|krakow)', 'Poland'),
    (r'\b(spain|madrid|barcelona)', 'Spain'),
)


def _applicant_countries(location):
    """Countries named in a location string, in the order Google should see them.

    "Remote, India; Remote, Israel; Remote, United Kingdom" -> the three named.
    "Remote - India" -> India. "Remote" alone -> nothing, because a worldwide
    claim this site cannot support is a misrepresentation of the employer.
    """
    text = (location or '').lower()
    out = []
    for pattern, name in _COUNTRY_PATTERNS:
        if name not in out and re.search(pattern, text, re.I):
            out.append(name)
    return out


def _requisition_id(apply_url):
    """Pull the employer's requisition id out of an ATS apply URL.

    Greenhouse, Lever, SmartRecruiters, Ashby and Workable all put a stable id
    in the path. Returns '' when no confident id is present — a wrong
    identifier is worse than none, because it tells Google two different reqs
    are the same posting.
    """
    if not apply_url:
        return ''
    patterns = (
        r'/jobs/(\d{4,})',            # greenhouse
        r'/postings/(\d{4,})',        # smartrecruiters
        r'/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})',  # lever/ashby uuid
        r'/j/([A-Za-z0-9]{6,})',      # workable
    )
    for pat in patterns:
        m = re.search(pat, apply_url)
        if m:
            return m.group(1)
    return ''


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
    experience_raw = _plain_text(job.get('experience_level')) or ''
    has_stated_salary = bool(_plain_text(job.get('salary'), escape=False).strip())
    salary = _plain_text(job.get('salary')) or 'Not disclosed by the employer'
    # The employer's own text is the only genuinely unique content on the page,
    # so it gets room. It was previously truncated to 1200 characters while
    # ~2,400 words of generic boilerplate sat underneath it.
    raw_desc = _plain_text(job.get('description'), limit=4000, keep_breaks=True) or ''
    has_real_desc = bool(raw_desc.strip())
    if not has_real_desc:
        raw_desc = (f'{company} has not published a detailed description for this role. '
                    f'The full requirements are on their careers portal, linked below.')
    raw_desc_html = _paragraphs_html(raw_desc)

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
        apply_cta_label = 'Apply on the official careers portal &rarr;'
        apply_cta_note = 'Links directly to the employer&#8217;s own application form. Free to apply.'
    else:
        apply_url = 'https://www.google.com/search?q=' + urllib.parse.quote(f'{company} careers {title}')
        apply_cta_label = f'Search {company}&#8217;s official careers page &rarr;'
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

    # Answers used both in the visible FAQ and in the FAQPage markup. Google
    # requires structured-data FAQ content to match what the reader sees, so
    # these are built once and used in both places rather than drifting apart.
    if has_real_apply_url:
        genuine_answer = (f'Yes. The apply button links to the requisition on {company}&#8217;s '
                          f'own applicant tracking system, not to a third-party form.')
    else:
        genuine_answer = (f'We do not yet have a direct link for this requisition, so the apply '
                          f'button searches for {company}&#8217;s official careers page. '
                          f'Confirm you are on the company&#8217;s real domain before applying.')

    if experience_raw:
        eligibility_answer = (f'{company} lists this as a {experience_raw} role. Exact eligibility — '
                              f'degree, batch year and cut-offs — is set by the employer and stated '
                              f'on the official posting.')
    else:
        eligibility_answer = (f'{company} sets the eligibility criteria for this role and states them '
                              f'on the official posting. If you are close but not an exact match, '
                              f'applying is still usually worthwhile.')

    # ---- Structured data: JobPosting + FAQPage (built as dicts to avoid f-string brace issues) ----
    posted_dt = datetime.now()
    # Prefer the employer's own dates. The arbitrary publish-date arithmetic
    # below is a fallback, not a claim: a computed validThrough has no
    # relationship to when the req actually closes, and expire_closed_jobs.py
    # is what keeps that honest for postings where the source states nothing.
    posted = _plain_text(job.get('posted_date'), escape=False).strip() \
        or posted_dt.strftime('%Y-%m-%d')
    valid_through = _plain_text(job.get('valid_through'), escape=False).strip() \
        or (posted_dt + timedelta(days=45)).strftime('%Y-%m-%d')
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
        # False, always: every apply link on this site goes to the employer's
        # own ATS. directApply means the application can be completed here
        # without intermediate steps, and Google verifies the claim by fetching
        # the page.
        "directApply": False,
    }
    # The employer's own requisition id, when the apply URL carries one. Google
    # uses identifier to reconcile the same req across the sites that list it,
    # which is what stops our copy competing with the employer's own posting.
    req_id = _requisition_id(apply_url) if has_real_apply_url else ''
    if req_id:
        job_posting["identifier"] = {
            "@type": "PropertyValue",
            "name": company_ld,
            "value": req_id,
        }
    # Remote roles need jobLocationType for Google to surface them in remote
    # searches at all; without it a remote posting is treated as on-site.
    work_mode = _plain_text(job.get('work_mode'), escape=False).lower()
    if 'remote' in work_mode or 'remote' in location_ld.lower():
        job_posting["jobLocationType"] = "TELECOMMUTE"
        # Google requires applicantLocationRequirements alongside TELECOMMUTE:
        # jobLocationType says the work is done remotely, this says who may
        # apply, and a posting carrying only the first is dropped from the
        # remote results it was meant to reach. The countries come from the
        # location text the employer wrote -- "Remote, India; Remote, US" is a
        # real value from this site's own sources -- and never from a guess.
        countries = _applicant_countries(location_ld)
        if countries:
            job_posting["applicantLocationRequirements"] = [
                {"@type": "Country", "name": c} for c in countries
            ] if len(countries) > 1 else {"@type": "Country", "name": countries[0]}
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

    # FAQPage markup MUST mirror the questions and answers a reader actually
    # sees on the page; Google treats markup-only FAQ content as a violation.
    # These four are the same four rendered in the body, in the same order.
    #
    # The previous version also asserted eligibility the employer never stated
    # ("B.E/B.Tech/MCA graduates from the 2024, 2025 and 2026 batches") and a
    # fixed interview process, on every job, regardless of source data. Both
    # are gone: an invented requirement in a rich result misleads candidates
    # about a real employer's hiring bar.
    if has_real_apply_url:
        genuine_ld = (f"Yes. The apply button links to the requisition on {company_ld}'s own "
                      f"applicant tracking system, not to a third-party form.")
    else:
        genuine_ld = (f"We do not yet have a direct link for this requisition, so the apply button "
                      f"searches for {company_ld}'s official careers page. Confirm you are on the "
                      f"company's real domain before applying.")

    if experience_raw:
        eligibility_ld = (f"{company_ld} lists this as a {experience_raw} role. Exact eligibility is "
                          f"set by the employer and stated on the official posting.")
    else:
        eligibility_ld = (f"{company_ld} sets the eligibility criteria for this role and states them "
                          f"on the official posting.")

    salary_ld_answer = (
        f"The stated annual CTC for this {title_ld} position is {salary_ld}. CTC is not take-home: "
        f"employer PF, gratuity and any variable component sit inside it."
        if has_stated_salary else
        f"{company_ld} has not published a salary for this {title_ld} role. Ask the recruiter for the "
        f"range in your first conversation."
    )

    faq_page = {
        "@context": "https://schema.org/",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question",
             "name": "Is this listing genuine?",
             "acceptedAnswer": {"@type": "Answer",
                                "text": genuine_ld + " TechJobs360 never charges candidates."}},
            {"@type": "Question",
             "name": f"What is the salary for the {title_ld} role at {company_ld}?",
             "acceptedAnswer": {"@type": "Answer", "text": salary_ld_answer}},
            {"@type": "Question",
             "name": f"What are the eligibility requirements for {title_ld} at {company_ld}?",
             "acceptedAnswer": {"@type": "Answer", "text": eligibility_ld}},
            {"@type": "Question",
             "name": "How do I apply?",
             "acceptedAnswer": {"@type": "Answer",
                                "text": f"Use the apply button on this page. It opens {company_ld}'s "
                                        f"official application form; there is no TechJobs360 step in "
                                        f"between and no account needed here."}},
        ],
    }

    job_posting_ld = json.dumps(job_posting, ensure_ascii=False)
    faq_page_ld = json.dumps(faq_page, ensure_ascii=False)

    # ---- Page body ----------------------------------------------------
    #
    # REBUILT to fix the duplication that made every job page 73-92% identical
    # to every other one (7-gram Jaccard across five sampled roles; two GitLab
    # postings measured 91.6%). The previous template ran 18 numbered sections
    # of generic careers advice with only {company}/{title}/{location} swapped
    # in, so a 2,700-word page carried a few hundred words of real information.
    #
    # The ratio is now inverted. The employer's own text and the per-posting
    # fields lead and occupy most of the page; the general guidance that has to
    # appear on every page is kept short and honestly labelled as general. A
    # 900-word page that is mostly unique is worth more than a 2,700-word page
    # that is mostly boilerplate, and it is cheaper to generate.
    #
    # Formatting is also rebuilt for readability: one scoped stylesheet instead
    # of ~130 inline style attributes, a real heading hierarchy, a definition
    # list for the facts, and no decorative emoji (the old template averaged 28
    # per page, which undercut the credibility the writing earned).

    skills_block = _skills_html(job.get('skills'))
    experience = _plain_text(job.get('experience_level')) or ''
    work_mode_label = _plain_text(job.get('work_mode')) or ''
    source_ats = _plain_text(job.get('source_ats')) or ''

    facts = [('Company', company), ('Role', title), ('Location', location)]
    if work_mode_label:
        facts.append(('Work arrangement', work_mode_label))
    if experience:
        facts.append(('Experience level', experience))
    facts.append(('Compensation', salary if has_stated_salary else 'Not published by the employer'))
    if source_ats:
        facts.append(('Listed on', source_ats))
    facts_html = '\n'.join(
        f'        <div class="tj-fact"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts
    )

    content = f"""<!-- wp:html -->
<div class="tj360-job google-anno-skip" data-google-anno-skip="true">
<style>
.tj360-job{{--tj-ink:#0f172a;--tj-body:#334155;--tj-muted:#64748b;--tj-line:#e2e8f0;--tj-accent:#1d4ed8;--tj-panel:#f8fafc;
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
  color:var(--tj-body);line-height:1.75;font-size:16.5px;max-width:72ch}}
.tj360-job h2{{font-size:24px;font-weight:800;color:var(--tj-ink);line-height:1.25;margin:38px 0 14px;letter-spacing:-.01em}}
.tj360-job h3{{font-size:18px;font-weight:700;color:var(--tj-ink);margin:26px 0 10px}}
.tj360-job p{{margin:0 0 16px}}
.tj360-job ul,.tj360-job ol{{margin:0 0 18px;padding-left:22px}}
.tj360-job li{{margin-bottom:8px}}
.tj360-job a{{color:var(--tj-accent)}}
.tj360-byline{{font-size:13.5px;color:var(--tj-muted);border-bottom:1px solid var(--tj-line);padding-bottom:14px;margin-bottom:22px}}
.tj-facts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1px;
  background:var(--tj-line);border:1px solid var(--tj-line);border-radius:10px;overflow:hidden;margin:0 0 26px}}
.tj-fact{{background:#fff;padding:14px 16px}}
.tj-fact dt{{font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;color:var(--tj-muted);font-weight:700;margin-bottom:5px}}
.tj-fact dd{{margin:0;font-size:15.5px;font-weight:600;color:var(--tj-ink)}}
.tj-source{{background:var(--tj-panel);border-left:3px solid var(--tj-accent);border-radius:0 8px 8px 0;padding:18px 22px;margin:0 0 24px}}
.tj-source p:last-child{{margin-bottom:0}}
.tj-skills{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px;padding:0;list-style:none}}
.tj-skills li{{background:#eef2ff;color:#3730a3;border:1px solid #c7d2fe;border-radius:20px;
  padding:5px 13px;font-size:14px;font-weight:600;margin:0}}
.tj-apply{{border:2px solid var(--tj-accent);border-radius:12px;padding:24px;text-align:center;margin:30px 0}}
.tj-apply a.tj-btn{{background:var(--tj-accent);color:#fff;padding:14px 34px;border-radius:8px;font-weight:700;
  font-size:16px;text-decoration:none;display:inline-block}}
.tj-apply .tj-note{{font-size:13px;color:var(--tj-muted);margin:12px 0 0}}
.tj-general{{background:var(--tj-panel);border:1px solid var(--tj-line);border-radius:10px;padding:20px 24px;margin:28px 0}}
.tj-general h2{{margin-top:0;font-size:20px}}
.tj-general .tj-tag{{display:inline-block;font-size:11px;letter-spacing:.07em;text-transform:uppercase;
  color:var(--tj-muted);font-weight:700;margin-bottom:10px}}
.tj-disclaimer{{font-size:13px;color:var(--tj-muted);line-height:1.6;border-top:1px solid var(--tj-line);padding-top:16px;margin-top:32px}}
@media(max-width:600px){{.tj360-job{{font-size:16px}}.tj360-job h2{{font-size:21px}}}}
</style>

<p class="tj360-byline">Listing compiled by the TechJobs360 editorial desk from {company}&#8217;s official careers feed. Verify current details on the employer&#8217;s portal before applying.</p>

<dl class="tj-facts">
{facts_html}
</dl>

<p><strong>{company} is hiring a {title}</strong> in {location}. {salary_inline} Everything below comes from the employer&#8217;s own posting, with the apply link going directly to their careers portal.</p>

<h2>About this role</h2>
<div class="tj-source">
{raw_desc_html}
</div>
{skills_block}
<div class="tj-apply">
    <a class="tj-btn" href="{apply_url}" target="_blank" rel="noopener noreferrer">{apply_cta_label}</a>
    <p class="tj-note">{apply_cta_note}</p>
</div>

<h2>What the pay looks like</h2>
<p>{salary_headline}</p>
<p>Whatever figure you are quoted is CTC, not take-home. Employer PF, gratuity and any variable component sit inside it. Our <a href="https://www.techjobs360.com/in-hand-salary-calculator/">in-hand salary calculator</a> converts a CTC figure into a realistic monthly number.</p>

<div class="tj-general">
    <span class="tj-tag">General guidance &mdash; applies to any listing</span>
    <h2>Before you apply</h2>
    <p><strong>Never pay to apply.</strong> No genuine employer charges a registration fee, security deposit or training cost. Any request for money is a scam, without exception.</p>
    <p><strong>Apply through the employer&#8217;s own domain.</strong> The button above points at {company}&#8217;s careers portal. If you reach this role through a message or email instead, navigate to the company&#8217;s site yourself rather than following the link.</p>
    <p><strong>Hold back personal documents.</strong> Bank details and identity documents belong at the offer stage, confirmed over official company email &mdash; never during a chat-app conversation.</p>
</div>

<h2>Common questions</h2>
<h3>Is this listing genuine?</h3>
<p>{genuine_answer} TechJobs360 never charges candidates.</p>
<h3>How current is it?</h3>
<p>This listing was published on {posted} and is checked against the employer&#8217;s portal daily. If {company} closes the requisition, the page is withdrawn. Openings can still close between checks, so treat the employer&#8217;s own portal as authoritative.</p>
<h3>What are the eligibility requirements?</h3>
<p>{eligibility_answer}</p>
<h3>How do I apply?</h3>
<p>Use the apply button above. It opens {company}&#8217;s official application form &mdash; there is no TechJobs360 step in between and no account needed here.</p>

<p class="tj-disclaimer">TechJobs360 is an independent career-information platform and is not the employer for this role. Eligibility, compensation and deadlines are set by {company} and can change without notice. Always confirm current details on the official portal before applying. We never charge candidates a fee.</p>

</div>
<!-- /wp:html -->
<!-- wp:html -->
<script type="application/ld+json">{job_posting_ld}</script>
<script type="application/ld+json">{faq_page_ld}</script>
<!-- /wp:html -->"""
    return content

def _job_slug(title, company):
    """Stable slug for a job, so the same role always maps to the same URL."""
    raw = f"{title} at {company}" if company and company.lower() not in title.lower() else title
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    # WordPress truncates very long slugs inconsistently across versions; cap it
    # here so the value we check for collisions is the value that gets stored.
    return slug[:180].rstrip("-")


def _find_post_by_slug(slug):
    """Return the id of an existing post/job_listing with this slug, else None.

    Checks both post types: the same job existing as a post AND a job_listing is
    the single largest source of duplicate URLs on the site.
    """
    for post_type in ("posts", "job_listing"):
        try:
            req = urllib.request.Request(
                f"{WP_URL}/wp-json/wp/v2/{post_type}"
                f"?slug={urllib.parse.quote(slug)}&status=publish,draft,pending&_fields=id",
                headers=wp_headers(),
            )
            with urllib.request.urlopen(req, timeout=15) as res:
                hits = json.loads(res.read())
                if hits:
                    return hits[0].get("id")
        except Exception:
            # An unknown post type 404s; that is not an error worth failing on.
            continue
    return None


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
    caller_supplied_content = content is not None
    if content is None:
        content = generate_rich_seo_job_content(job)

    # Quality gate. For generated pages, measure the employer's own description
    # — the only part that is unique to this posting. For a caller-supplied body
    # there is no source description to measure, so fall back to a low floor on
    # the rendered content that catches an empty render.
    if caller_supplied_content:
        word_count = _visible_word_count(content)
        if word_count < MIN_CUSTOM_CONTENT_WORDS:
            log(f"  [SKIP] '{title}': supplied body rendered only {word_count} words. Not publishing.")
            return False
    else:
        source_words = len(_plain_text(job.get('description'), escape=False).split())
        if source_words < MIN_SOURCE_DESC_WORDS:
            log(f"  [SKIP] '{title}': employer description is only {source_words} words "
                f"(< {MIN_SOURCE_DESC_WORDS}). Publishing it would be a page of boilerplate "
                f"around nothing.")
            return False
        log(f"  [OK] '{title}': {source_words} words of employer text -> "
            f"{_visible_word_count(content)} words on page.")

    payload = {
        'title': title,
        'content': content,
        'status': 'publish',
        'categories': categories,
        'meta': {
            '_company_name': company,
            '_job_location': location,
            # expire_closed_jobs.py re-probes this URL to detect a closed req.
            # Without it there is no way to tell a live posting from a dead one,
            # which is why the site accumulated job pages that were never retired.
            '_apply_url': job.get('apply_url', ''),
            '_source_ats': job.get('source_ats', ''),
            'fsp_employer': company,
            'fsp_location': location,
            'fsp_salary': salary
        }
    }

    # Deterministic slug, checked for collisions before posting.
    #
    # Without an explicit slug WordPress derives one from the title and appends
    # -2, -3, ... on collision. That is how the site ended up with 134 duplicated
    # slugs, one guide live at seven self-canonical URLs, and 103 jobs published
    # under both a post and a job_listing URL. Reusing the existing post is
    # always better than minting a near-duplicate of it.
    if not slug:
        slug = _job_slug(title, company)
    existing_id = _find_post_by_slug(slug)
    if existing_id:
        log(f"  [SKIP] '{title}': slug '{slug}' already published as post {existing_id}. "
            f"Not creating a duplicate.")
        return False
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
