#!/usr/bin/env python3
"""
TechJobs360 Job Quality Filter
Filters out low-quality jobs before posting to WordPress

Features:
- Title/description validation
- Spam keyword detection
- Company name validation
- URL validation
- Duplicate detection
- Quality scoring

Updated: 2025-12-16
"""

import re
import logging
from typing import Dict, List, Tuple
from urllib.parse import urlparse

logger = logging.getLogger("techjobs360.quality_filter")

# Quality criteria
MIN_TITLE_LENGTH = 10
MAX_TITLE_LENGTH = 100
MIN_DESCRIPTION_LENGTH = 50   # relaxed from 100 — many legit API sources give brief descriptions
# A job page has to stand on its own to be worth publishing. Adzuna and Reed
# cap their /search descriptions at ~500 characters, so this floor sits above
# that: sources returning a real posting (JSearch after /job-details
# enrichment, Remotive, RemoteOK, Jobicy, Himalayas, The Muse) clear it easily,
# while excerpt-only sources are rejected instead of becoming thin pages.
# Lower it only alongside a plan for what the resulting pages will contain.
MIN_FULL_DESCRIPTION_LENGTH = 900
MIN_COMPANY_LENGTH = 2

# Titles that are NOT job titles — just job-type/location labels picked up by HTML scrapers
NON_TITLE_LABELS = {
    'remote', 'full time', 'full-time', 'fulltime', 'part time', 'part-time',
    'contract', 'freelance', 'internship', 'temporary', 'permanent',
    'us-based', 'us-based / remote', 'us based / remote',
    'eu-based', 'uk-based', 'worldwide', 'anywhere',
    'apply now', 'view job', 'see details', 'learn more',
}

# Spam keywords (case-insensitive) — kept tight to avoid false-positives.
# Removed terms that frequently appear in legitimate job descriptions:
#   "click here" (in "click here to apply"), "no experience needed" (entry-level roles),
#   "investment opportunity" / "financial freedom" (fintech roles),
#   "quit your job" (career-change marketing), "crypto mining" (legit crypto roles).
SPAM_KEYWORDS = [
    'make money online', 'work from home scheme', 'get rich quick',
    'mlm', 'multi level marketing', 'pyramid scheme',
    'limited time offer', 'easy money',
    'earn from home', 'passive income scam',
    'be your own boss scam', 'work in pajamas',
    'earn while you sleep',
    'become a millionaire', 'automated income'
]

# Low-quality title patterns
LOW_QUALITY_TITLE_PATTERNS = [
    r'^job$',  # Just "job"
    r'^position$',  # Just "position"
    r'^opening$',  # Just "opening"
    r'^opportunity$',  # Just "opportunity"
    r'^hiring now$',  # Just "hiring now"
    r'^\w{1,3}$',  # Very short titles (1-3 chars)
    r'^[^a-zA-Z]+$',  # No letters (just numbers/symbols)
]

# Conversational/forum-post title patterns (catches HackerNews comments scraped as jobs)
CONVERSATIONAL_TITLE_PATTERNS = [
    r'^hi[\s,\.!]',          # "Hi, that's interesting..."
    r'^hey[\s,\.!]',         # "Hey, do you..."
    r'^hello[\s,\.!]',       # "Hello, ..."
    r'^do you\s',             # "Do you have an email..."
    r'^how do (i|we|you)\s', # "How do I contact you..."
    r'^can (i|we|you)\s',    # "Can I apply..."
    r'^is (there|this|it)\s',# "Is there a way..."
    r'^are (you|there|we)\s',# "Are you hiring..."
    r'^what is\s',            # "What is the salary..."
    r'^i am\s',               # "I am interested..."
    r'^i\'m\s',               # "I'm interested..."
    r'^we are\s',             # "We are looking..."  (company "We Are" not real)
    r'^just\s',               # "Just wondering..."
    r'^thanks[\s,\.!]',      # "Thanks for the reply..."
    r'^thank you',            # "Thank you for..."
    r'^by the way',           # "By the way..."
    r'^btw[\s,\.!]',         # "Btw,..."
    r'^this comment\s',       # "This comment says..."
    r'^this post\s',          # "This post says..."
    r'^this (job|role|position)\s.*\?',  # rhetorical
    r'^@\w+',                 # "@username ..."
    r'^re:\s',                # email-like replies
    r'^fwd:\s',
    r'^reply:\s',
    r'^update:\s',
    r'^edit:\s',
    r'^edited:\s',
    r'^update\s+\d',          # "Update 2: ..."
    r'^(yes|no|ok|sure|maybe|nope|yeah|yep)[\s,\.!]',  # one-word reactions
    r'^well[\s,\.!]',
    r'^so[\s,\.!]',
    r'^also[\s,\.!]',
    r'^anyway[\s,\.!]',
    r'^honestly[\s,\.!]',
    r'^actually[\s,\.!]',
]

# Professional job-title indicator words — also used to whitelist titles that
# would otherwise match the location-string check below (e.g. "Solutions
# Architect, NY" should NOT be rejected just because it ends in ", NY").
PROFESSIONAL_TITLE_INDICATORS = [
    'engineer', 'developer', 'architect', 'manager', 'analyst',
    'designer', 'scientist', 'specialist', 'consultant', 'director',
    'lead', 'senior', 'junior', 'principal', 'staff'
]

# Clearly non-tech roles that slip in from broad scraper queries (e.g.
# "Programme Manager" pulls HR / heritage / charity PM roles). Matched on the
# TITLE only and skipped whenever the listing carries a real tech signal, so a
# "Device Driver Engineer" or a healthcare-TECH role is never dropped.
NON_TECH_ROLE_PATTERNS = [
    re.compile(r"\b(hr|human resources|heritage|charity|fundraising|volunteer|lifestyle|wellbeing|wellness|audience|peer support|hospitality)\b.{0,20}\bprogram(me|mes|s|ming)?\s+(manager|management|lead|officer|coordinator)\b"),
    re.compile(r"\b(registered nurse|care worker|social worker|support worker|teaching assistant|delivery driver|hgv driver|warehouse operative|housekeeper|receptionist|barista|bartender|sales assistant|retail assistant)\b"),
    re.compile(r"\b(hr|human resources) (manager|officer|advisor|administrator|business partner|generalist)\b"),
]

# Stronger variant of the check above: titles that are non-tech occupations
# outright. These are rejected on the TITLE alone even when the description
# contains a tech word — company boilerplate ("we're a technology-driven
# team…") was rescuing listings like "Merchandiser" at a flower company and
# "Patient Care Specialist", all seen live on 2026-07-18. The only escape
# hatch is a tech term in the title itself (e.g. "Procurement Systems
# Engineer" stays; "Senior Director, Procurement" goes).
STRONG_NON_TECH_TITLE_PATTERNS = [
    re.compile(r"\b(merchandiser|florist|beautician|hairdresser|chef|cook|waiter|waitress|cleaner|caretaker|janitor|groundskeeper|security guard)\b"),
    re.compile(r"\b(patient care|nurse|nursing|midwife|caregiver|care assistant|phlebotomist|dental|physiotherap|pharmacist|clinical research associate)\b"),
    re.compile(r"\bprocurement\b(?!.{0,30}\b(engineer|developer|analyst|systems?)\b)"),
    re.compile(r"\b(learning (and|&) development|l&d)\b.{0,20}\b(coordinator|manager|officer|advisor|partner|specialist)\b"),
    re.compile(r"\b(talent acquisition|recruiter|recruitment consultant)\b"),
    re.compile(r"\bbusiness development\b.{0,20}\b(executive|manager|representative|associate|fresher)\b"),
    re.compile(r"\b(sales development representative|account executive|telesales|telemarketer|inside sales)\b"),
    re.compile(r"\bcustomer (success|service|care)\b.{0,20}\b(manager|executive|representative|associate|agent|advisor)\b"),
]
# Title-level tech terms that veto the strong patterns above.
TECH_TITLE_TERMS = (
    "engineer", "developer", "software", "devops", "cloud", "programmer",
    "sre", "data", "machine learning", "ml ", "ai ", " ai", "cyber", "qa",
    "sdet", "architect", "sysadmin", "database", "network", "informatics",
    "salesforce", "sap", "erp", "crm",
)
TECH_SIGNAL_TERMS = (
    "engineer", "developer", "software", "devops", "cloud", "programmer", "sre",
    "cybersecurity", "data engineer", "data scientist", "machine learning",
    "frontend", "backend", "full stack", "fullstack", "technology", "technical",
    "qa engineer", "sdet",
)

# The positive gate. Everything above this point is a blocklist — reject titles
# matching known-bad patterns — which is unavoidably leaky. A blocklist is why
# "Canine Nutritionalist", "Yard Hygiene Operator", "Tax Senior Associate" and
# "Group Financial Controller" all reached a board called TechJobs360: nobody
# had written a pattern for them, and nobody ever will write one for every
# occupation that exists. This inverts that — a title has to look like a tech
# or engineering role to be published at all.
#
# Scope is tech plus every engineering discipline: mechanical, civil,
# structural, electrical and manufacturing included, matching the categories
# config.yaml already classifies against. What it rejects is the sales /
# finance / HR / admin / hospitality / healthcare tail.
#
# Matched against the TITLE only. The 2026-07-18 audit found company
# boilerplate in descriptions ("we're a technology-driven team…") rescuing
# listings like "Merchandiser" at a flower company, so description text gets no
# vote here.
TECH_OR_ENGINEERING_TITLE_RE = re.compile(
    r"""(?xi)
    \b(?:
      # --- software, data, IT ---
      software|developer|programmer|coder|sde|swe
    | dev\s?ops|sre|site\s+reliability|platform\s+engineer
    | front[-\s]?end|back[-\s]?end|full[-\s]?stack|web\s+develop\w*
    | ios|android|flutter|react|angular|node|python|java|golang|kotlin|swift
    | data\s+(?:engineer|scientist|analyst|architect|platform)|big\s+data|data\s+science
    | machine\s+learning|deep\s+learning|ml|ai|artificial\s+intelligence
    | nlp|computer\s+vision|llm
    | cloud|aws|azure|gcp|kubernetes|docker|terraform|infrastructure
    | cyber|information\s+security|infosec|ciso|security\s+(?:engineer|analyst|architect|specialist)
    | penetration\s+test|appsec|soc\s+analyst
    | qa|qad|quality\s+(?:assurance|control|engineer)|sdet|automation
    | test(?:er|ing|s)?\b|test\s+(?:engineer|automation)
    | sys\s?admin|system[s]?\s+(?:administrator|engineer|analyst)
    | network|database|dba|sql|data\s?warehouse|etl
    | \bit\b|help\s?desk|service\s?desk|technical\s+support
    | blockchain|smart\s+contract|web3
    | game\s+(?:designer|developer|programmer|artist)|gameplay
    | techno[-\s]?functional|functional\s+consultant
    | salesforce|sap|erp|crm|servicenow|workday|sharepoint|dynamics
    | peoplesoft|netsuite|magento|shopify|wordpress
    | oracle|informatica|snowflake|databricks|tableau|power\s?bi
    | technical\s+(?:architect|lead|writer|program|project|product|consultant|manager)
    | solutions?\s+architect|enterprise\s+architect|integration
    | scrum\s+master|agile\s+coach
    | technolog\w*|cto|chief\s+technology|chief\s+information|head\s+of\s+engineering
    | vp\s+(?:of\s+)?engineering|engineering\s+(?:manager|director|lead)
    | ui|ux|user\s+experience|user\s+interface|product\s+design\w*

      # --- engineering, all disciplines ---
    | engineer\w*|engineering
    | mechanical|electrical|electronic|civil|structural|geotechnical
    | manufacturing|production|industrial|process|chemical|petroleum|mining
    | aerospace|automotive|marine|nuclear|metallurg\w*|materials
    | biomedical|environmental|agricultural
    | embedded|firmware|fpga|asic|pcb|hardware|robotics|mechatronic\w*
    | hvac|piping|cad|cam|bim|highway|bridge|railway|pipeline|drilling
    | airframe|avionics|telecom|rf\s+engineer|signal\s+processing
    | autocad|solidworks|catia|revit|ansys|matlab
    | draught\w*|draftsman|drafter|surveyor|technologist|technician
    | architect
    )\b
    """,
)

# Genuinely tech, but carrying none of the words above. An explicit list rather
# than looser patterns: every loosening measured against live titles pulled in
# more non-tech than it rescued.
TECH_TITLE_EXCEPTIONS = (
    "release manager", "build and release", "developer advocate",
    "developer relations", "technical account manager",
    "bioinformatics", "geospatial", "gis analyst", "gis specialist",
    "product owner", "site reliability",
)

# A bare "City, ST" (or "City, ST + extra") string with no professional-title
# word is a location field that leaked into the title — seen live from the
# WP-side scraping pipeline (e.g. "Chattanooga, TN + deployed at customer
# sites"), not an actual job title. Matched against real US state postal
# codes only (not a generic [A-Z]{2}) — a bare two-letter-acronym check false
# -positived on real titles like "Data, AI, and Machine Learning...".
_US_STATE_ABBREVS = (
    'AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|'
    'MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|'
    'WA|WV|WI|WY|DC'
)
LOCATION_AS_TITLE_PATTERN = re.compile(
    r"^[A-Za-z][A-Za-z\s.'-]{1,45},\s*(?:" + _US_STATE_ABBREVS + r")\b"
)

# Title content patterns that indicate forum reply / not a job posting
FORUM_CONTENT_PATTERNS = [
    re.compile(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'),  # email addresses
    re.compile(r'\bhttps?://'),                                              # URLs in title
    re.compile(r'\s@[A-Za-z0-9_]{3,}'),                                      # @user mentions mid-title
    re.compile(r'\bi\s+(applied|sent|emailed|messaged|reached out|just|am)\b', re.IGNORECASE),
    re.compile(r'\byou\s+(should|need to|might|could|can|please|must)\b', re.IGNORECASE),
    re.compile(r'\bplease\s+(reply|respond|contact|email|reach)\b', re.IGNORECASE),
]

# URL domains that indicate forum/discussion links rather than real job apply pages
FORUM_URL_DOMAINS = [
    r'news\.ycombinator\.com',  # HackerNews comments
    r'reddit\.com/r/',          # Reddit threads
    r'twitter\.com',
    r'x\.com',
    r'facebook\.com',
    r'instagram\.com',
]

# Invalid company names (exact full-string match after lowercasing)
INVALID_COMPANIES = [
    'n/a', 'none', 'unknown', 'confidential', '', 'na', 'not available',
    'company', 'test', 'example', 'tbd', 'to be determined',
    'hiring company', 'recruitment', 'recruiter', 'agency', 'various',
    'undisclosed', 'not disclosed', 'company confidential', 'employer',
    'anonymous', 'private company', 'private employer', 'client company',
    'our client', 'leading company', 'top company'
]

# Words that on their own (as the entire company name) indicate invalid listings
INVALID_COMPANY_SOLE_WORDS = {
    'confidential', 'unknown', 'anonymous', 'undisclosed',
    'recruiter', 'agency', 'employer', 'company', 'client'
}

# Suspicious URL patterns
SUSPICIOUS_URL_PATTERNS = [
    r'bit\.ly',  # URL shorteners
    r'tinyurl',
    r'goo\.gl',
    r't\.co',
    r'adf\.ly',  # Ad fly (often used for scams)
]

# Non-English title signals (compiled once at module load)
NON_ENGLISH_SIGNALS = [re.compile(p) for p in [
    r'\b(und|oder|f[uü]r|mit|von|bei|als|auf|in der|in die|zur|zum|wir suchen|gesucht)\b',  # German
    r'\b(initiativbewerbung|bewerbung|stellenangebot|entwickler(in)?|mitarbeiter(in)?'      # German job-ad nouns
    r'|vollzeit|teilzeit|festanstellung|alle identit[aä]ten)\b',
    # German "(m/w/d)" gender marker — requires the 'w' (weiblich); English ads use "(m/f/d)"
    r'\(\s*(m\s*/\s*w|w\s*/\s*m)\s*(/\s*[dx])?\s*\)',
    r'\b(pour|avec|dans|nous recherchons|poste de|offre d)\b',   # French
    r'\b(para|con|por|empresa|trabajar|buscamos)\b',             # Spanish job ads
]]

# High-frequency foreign function words; a description dense with these is not English.
# Checked against the first ~800 chars, word-boundary matched, case-insensitive.
FOREIGN_DESC_STOPWORDS = re.compile(
    r'\b(und|oder|nicht|für|wir|sie|der|die|das|ein|eine|mit|auf|werden|sind'   # German
    r'|nous|vous|être|avec|pour|les|des|une|dans|sont'                          # French
    r'|nosotros|usted|para|con|los|las|una|está|según|años)\b',
    re.IGNORECASE,
)


def _looks_non_english(description: str) -> bool:
    """True when the description is dominated by non-English function words."""
    sample = description[:800]
    words = sample.split()
    if len(words) < 20:
        return False
    hits = len(FOREIGN_DESC_STOPWORDS.findall(sample))
    return hits / len(words) > 0.08  # ~1 in 12 words is a foreign stopword


def _normalise_title_for_matching(title_lower: str) -> str:
    """Turn separators into spaces so \\b can see the words between them.

    Underscore is a word character, so "React & NodeJS developer_AI in
    Delivery" — a real listing — hides "developer" from \\bdeveloper\\b and the
    role reads as non-tech. Slashes, pipes and en dashes cause the same class of
    miss. Dots, plus and hash survive so "node.js", "c++" and "c#" stay intact.
    """
    return re.sub(r"[^a-z0-9+#.]+", " ", title_lower)


def _is_tech_or_engineering_title(title_lower: str) -> bool:
    """True when the title reads as a tech or engineering role."""
    normalised = _normalise_title_for_matching(title_lower)
    if TECH_OR_ENGINEERING_TITLE_RE.search(normalised):
        return True
    return any(term in normalised for term in TECH_TITLE_EXCEPTIONS)


def is_high_quality_job(job: Dict, *, require_full_description: bool = True,
                        require_tech: bool = True) -> Tuple[bool, str, int]:
    """
    Check if job meets quality standards

    Args:
        job: Job dictionary with title, company, description, url, etc.
        require_full_description: enforce the truncated-excerpt and
            MIN_FULL_DESCRIPTION_LENGTH rules (checks 4a/4b).

            Default True is what the scraper wants: never publish an excerpt
            in the first place.

            Callers that *delete* rather than ingest must pass False unless a
            human has opted in. This flag exists because those two jobs share
            one function: cleanup_junk_jobs.py runs from maintenance.yml on a
            daily schedule that always passes --execute, so tightening the
            ingest rules would otherwise have swept ~18,000 already-published
            Adzuna listings into the Trash on the next nightly run, with
            nobody in the loop. Purging them may well be the right call, but
            it is a decision someone makes on purpose — see
            cleanup_junk_jobs.py --purge-truncated.

    Returns:
        (is_quality, reason, score)
        - is_quality: bool - True if job passes quality checks
        - reason: str - Reason for rejection or "OK"
        - score: int - Quality score 0-100
    """
    score = 100  # Start with perfect score, deduct for issues

    # Extract fields
    title = (job.get('title') or '').strip()
    company = (job.get('company') or '').strip()
    description = (job.get('description') or '').strip()
    url = (job.get('url') or '').strip()
    location = (job.get('location') or '').strip()

    # Check 1: Required fields
    if not title:
        return False, "Missing title", 0
    if not company:
        return False, "Missing company", 0
    if not description:
        return False, "Missing description", 0
    if not url:
        return False, "Missing URL", 0

    # Check 2: Title length
    if len(title) < MIN_TITLE_LENGTH:
        return False, f"Title too short: {len(title)} chars", 0

    if len(title) > MAX_TITLE_LENGTH:
        return False, f"Title too long: {len(title)} chars (max {MAX_TITLE_LENGTH})", 0

    # Check 2b: Non-English title (reject German, French, etc.)
    # Heuristic: if >40% of title chars are non-ASCII letters, likely non-English
    letters = [c for c in title if c.isalpha()]
    if letters:
        non_ascii = sum(1 for c in letters if ord(c) > 127)
        if non_ascii / len(letters) > 0.3:
            return False, f"Non-English title (likely foreign-language listing): {title[:60]}", 0
    # Also catch common German/French/Spanish words that signal non-English listings
    title_lower_check = title.lower()
    for sig in NON_ENGLISH_SIGNALS:
        if sig.search(title_lower_check):
            return False, f"Non-English title detected: {title[:60]}", 0

    # Check 3: Title quality
    title_lower = title.lower()
    for pattern in LOW_QUALITY_TITLE_PATTERNS:
        if re.match(pattern, title_lower):
            return False, f"Low quality title pattern: {title}", 0

    # Check 3b: Conversational/forum-comment titles (HackerNews replies scraped as jobs)
    for pattern in CONVERSATIONAL_TITLE_PATTERNS:
        if re.match(pattern, title_lower):
            return False, f"Conversational title (forum post, not a job): {title[:60]}", 0

    # Check 3c: Title with embedded question mark mid-sentence (forum reply indicator)
    if '?' in title and len(title) > 40:
        return False, f"Question-style title (likely forum comment): {title[:60]}", 0

    # Check 3d: Title is just a job-type / location label (not an actual job title)
    if title_lower.strip(' /-.,!') in NON_TITLE_LABELS:
        return False, f"Title is just a label, not a job role: {title}", 0

    # Check 3e: Title contains email, URL, or @-mention — forum reply leak
    for content_pattern in FORUM_CONTENT_PATTERNS:
        if content_pattern.search(title):
            return False, f"Title contains forum-comment content (email/URL/mention): {title[:60]}", 0

    # Check 3f: Title has ellipsis/truncation marker (long comment was cut off)
    if '...' in title or '…' in title:
        return False, f"Title is truncated (likely scraped from long comment): {title[:60]}", 0

    # Check 3g: Title is a "City, ST" location string, not a job title
    if LOCATION_AS_TITLE_PATTERN.match(title) and not any(
            ind in title_lower for ind in PROFESSIONAL_TITLE_INDICATORS):
        return False, f"Title looks like a location, not a job role: {title[:60]}", 0

    # Check 3h: Clearly non-tech role for a TECH job board (HR/heritage Programme
    # Manager, nurse, retail, …). Skipped when a real tech signal is present so
    # genuine tech roles (and healthcare/retail-TECH roles) are never dropped.
    nontech_hay = f"{title_lower} {description[:400].lower()}"
    if not any(sig in nontech_hay for sig in TECH_SIGNAL_TERMS):
        for pat in NON_TECH_ROLE_PATTERNS:
            if pat.search(title_lower):
                return False, f"Non-tech role for a tech job board: {title[:60]}", 0

    # Check 3h-strong: outright non-tech occupations — rejected on the title
    # alone (description boilerplate doesn't rescue these; only a tech term in
    # the title itself does).
    if not any(term in title_lower for term in TECH_TITLE_TERMS):
        for pat in STRONG_NON_TECH_TITLE_PATTERNS:
            if pat.search(title_lower):
                return False, f"Non-tech occupation title: {title[:60]}", 0

    # Check 3i: the positive gate — the title has to read as a tech or
    # engineering role. Checks 3h and 3h-strong above are blocklists, and a
    # blocklist only ever catches the occupations somebody thought to write
    # down; this is what keeps "Tax Senior Associate" and "Group Financial
    # Controller" off a tech board without needing a pattern per profession.
    #
    # Off for the cleanup path (require_tech=False). maintenance.yml runs
    # cleanup_junk_jobs.py --execute unattended every night, and every non-tech
    # listing already published would otherwise be swept into the Trash with
    # nobody watching — the same trap require_full_description exists to avoid.
    if require_tech and not _is_tech_or_engineering_title(title_lower):
        return False, f"Not a tech or engineering role: {title[:60]}", 0

    # Check 4: Description length
    if len(description) < MIN_DESCRIPTION_LENGTH:
        return False, f"Description too short: {len(description)} chars", 0

    # Check 4a: Truncated API snippet, not a real posting.
    #
    # Adzuna's and Reed's /search endpoints return a ~500-character excerpt in
    # the description field, cut mid-word and closed with an ellipsis; neither
    # API offers a full-description endpoint. Those excerpts made up the great
    # majority of what this board published — a fragment of someone else's
    # posting, with the reader sent off-site to read the rest.
    #
    # Rejecting on the *shape* of the text rather than on a source allowlist is
    # deliberate: it catches any source that starts truncating, and it stops
    # silently passing one that changes its format. A posting whose description
    # ends mid-sentence in an ellipsis is an excerpt no matter who sent it.
    if require_full_description:
        stripped = description.rstrip()
        if stripped.endswith(("…", "...", "..")):
            return False, f"Truncated description ({len(description)} chars, ends in ellipsis)", 0
        if len(description) < MIN_FULL_DESCRIPTION_LENGTH:
            return False, f"Description too thin for a standalone page: {len(description)} chars", 0

    # Check 4b: Non-English description (German/French/Spanish listings slip through
    # title checks when the title is in English, e.g. "Software Engineer (m/w/d)")
    if _looks_non_english(description):
        return False, f"Non-English description: {title[:60]}", 0

    # Give bonus for detailed descriptions
    if len(description) > 500:
        score += 5
    if len(description) > 1000:
        score += 5

    # Check 5: Spam keywords (word-boundary match to avoid substring false positives like
    # "mlm" matching inside random HTML attribute names, or "$$$" matching salary ranges)
    text_lower = f"{title} {description} {company}".lower()
    for keyword in SPAM_KEYWORDS:
        pattern = r'(?<![a-z0-9])' + re.escape(keyword) + r'(?![a-z0-9])'
        if re.search(pattern, text_lower):
            return False, f"Spam keyword detected: {keyword}", 0

    # Check 6: Company name validation
    company_lower = company.lower().strip()
    if company_lower in INVALID_COMPANIES:
        return False, f"Invalid company name: {company}", 0

    # Catch cases like "Confidential Employer", "Anonymous Recruiter" where a single
    # invalid word IS the entire meaningful content of the company field
    company_words = set(re.split(r'[\s,./()&]+', company_lower)) - {'', 'the', 'a', 'an', 'and'}
    if company_words and company_words.issubset(INVALID_COMPANY_SOLE_WORDS):
        return False, f"Invalid company name: {company}", 0

    if len(company) < MIN_COMPANY_LENGTH:
        return False, f"Company name too short: {company}", 0

    # Check for suspicious company patterns
    if re.match(r'^[^a-zA-Z]+$', company):  # No letters in company name
        return False, f"Company name has no letters: {company}", 0

    # Check 6b: Company/location field is a leaked prompt/conversational fragment,
    # not an actual value — seen live as e.g. company="Can you change this to the
    # following:ML6" with the real skills text dumped into location. Every source
    # that writes _company_name/_job_location writes into these two fields, so
    # this check (unlike the title-only ones above) catches bad data regardless
    # of which pipeline produced it — including feeds outside this repo.
    for field_name, field_value in (("company", company), ("location", location)):
        if not field_value:
            continue
        field_lower = field_value.lower().strip()
        for pattern in CONVERSATIONAL_TITLE_PATTERNS:
            if re.match(pattern, field_lower):
                return False, f"Conversational/prompt-leak text in {field_name}: {field_value[:60]}", 0
        for content_pattern in FORUM_CONTENT_PATTERNS:
            if content_pattern.search(field_value):
                return False, f"Forum/prompt-leak content in {field_name}: {field_value[:60]}", 0

    # Check 7: URL validation
    if not url.startswith('http://') and not url.startswith('https://'):
        return False, f"Invalid URL protocol: {url}", 0

    # Check for suspicious URLs
    for pattern in SUSPICIOUS_URL_PATTERNS:
        if re.search(pattern, url, re.IGNORECASE):
            score -= 20
            logger.warning(f"Suspicious URL pattern: {url}")

    # Check for forum/discussion apply URLs (HackerNews comments, Reddit threads etc.)
    for pattern in FORUM_URL_DOMAINS:
        if re.search(pattern, url, re.IGNORECASE):
            return False, f"Apply URL is a forum/discussion link, not a job page: {url[:80]}", 0

    # Check URL is parseable
    try:
        parsed = urlparse(url)
        if not parsed.netloc:
            return False, f"Invalid URL: {url}", 0
    except Exception as e:
        return False, f"URL parse error: {e}", 0

    # Check 8: Title quality indicators (positive signals)
    # Look for professional job titles
    has_professional_title = any(ind in title_lower for ind in PROFESSIONAL_TITLE_INDICATORS)
    if has_professional_title:
        score += 10

    # Check 9: Description quality indicators
    # Look for standard job description elements
    quality_indicators = [
        'responsibilities', 'requirements', 'qualifications', 'experience',
        'skills', 'benefits', 'salary', 'compensation', 'remote', 'location'
    ]

    quality_count = sum(1 for indicator in quality_indicators if indicator in description.lower())
    score += min(quality_count * 2, 10)  # Max 10 bonus points

    # Check 10: Location quality
    if location and len(location) > 2:
        score += 5

    # Check 11: Tech stack mentions (positive for tech jobs)
    tech_keywords = [
        'python', 'javascript', 'java', 'react', 'node', 'aws', 'docker',
        'kubernetes', 'sql', 'mongodb', 'typescript', 'golang', 'rust'
    ]

    tech_count = sum(1 for tech in tech_keywords if tech in text_lower)
    score += min(tech_count * 3, 15)  # Max 15 bonus points for tech mentions

    # Check 12: Salary transparency (positive SEO signal, better UX)
    salary_signals = ['salary', 'compensation', '£', '$', '€', 'per year', 'per annum',
                      '/year', 'k per', 'annual', 'remuneration', 'package']
    if any(sig in description.lower() for sig in salary_signals):
        score += 8

    # Check 13: Red flags in description
    red_flags = [
        'no salary', 'commission only', 'pay to apply', 'fee required',
        'investment required', 'deposit required', 'certification fee'
    ]

    for flag in red_flags:
        if flag in description.lower():
            score -= 30
            logger.warning(f"Red flag in job: {flag}")

    # Check 14: Excessive repetition (spam indicator)
    words = title.split() + description.split()
    if words:
        word_freq = {}
        for word in words:
            word_lower = word.lower()
            if len(word_lower) > 3:  # Only count words > 3 chars
                word_freq[word_lower] = word_freq.get(word_lower, 0) + 1

        # Check if any word repeats too much (excluding common words)
        common_words = {'that', 'this', 'with', 'from', 'have', 'will', 'your', 'they'}
        for word, freq in word_freq.items():
            if word not in common_words and freq > len(words) * 0.18:  # More than 18% repetition (tightened from 10% which was too aggressive)
                score -= 20
                logger.warning(f"Excessive word repetition: '{word}' appears {freq} times")

    # Final score check
    score = max(0, min(100, score))  # Clamp between 0-100

    # Minimum score threshold
    MIN_SCORE = 60
    if score < MIN_SCORE:
        return False, f"Quality score too low: {score}/{MIN_SCORE}", score

    return True, "OK", score


def filter_jobs(jobs: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    """
    Filter job list for high quality

    Args:
        jobs: List of job dictionaries

    Returns:
        (quality_jobs, rejected_jobs)
        - quality_jobs: List of jobs that passed quality checks
        - rejected_jobs: List of dicts with {'job': job, 'reason': reason, 'score': score}
    """
    quality = []
    rejected = []

    for job in jobs:
        is_quality, reason, score = is_high_quality_job(job)

        if is_quality:
            # Add quality score to job metadata
            job['_quality_score'] = score
            quality.append(job)
            logger.debug(f"Accepted job (score {score}): {job.get('title', 'N/A')}")
        else:
            rejected.append({
                'job': job,
                'reason': reason,
                'score': score
            })
            logger.info(f"Rejected job: {job.get('title', 'N/A')} - {reason}")

    logger.info(f"Quality filter: {len(quality)} accepted, {len(rejected)} rejected")

    return quality, rejected


def get_quality_stats(jobs: List[Dict]) -> Dict:
    """
    Get statistics about job quality

    Args:
        jobs: List of jobs with _quality_score

    Returns:
        Dict with quality statistics
    """
    if not jobs:
        return {
            'count': 0,
            'avg_score': 0,
            'min_score': 0,
            'max_score': 0
        }

    scores = [job.get('_quality_score', 0) for job in jobs]

    return {
        'count': len(jobs),
        'avg_score': sum(scores) / len(scores),
        'min_score': min(scores),
        'max_score': max(scores),
        'score_distribution': {
            'excellent (90-100)': sum(1 for s in scores if s >= 90),
            'good (75-89)': sum(1 for s in scores if 75 <= s < 90),
            'fair (60-74)': sum(1 for s in scores if 60 <= s < 75),
            'poor (50-59)': sum(1 for s in scores if 50 <= s < 60),
        }
    }


if __name__ == '__main__':
    # Test the filter
    logging.basicConfig(level=logging.DEBUG)

    test_jobs = [
        {
            'title': 'Senior Python Developer',
            'company': 'TechCorp Inc',
            'description': 'We are looking for an experienced Python developer with 5+ years of experience. Responsibilities include building scalable web applications, working with AWS, Docker, and PostgreSQL. Requirements: Strong Python skills, experience with Django or Flask, knowledge of microservices architecture. Benefits: Competitive salary, remote work, health insurance.',
            'url': 'https://example.com/job/123',
            'location': 'Remote'
        },
        {
            'title': 'Job',  # Too generic
            'company': 'Company',
            'description': 'Work from home and make money online! Easy money! Click here!',  # Spam
            'url': 'https://example.com/job/456',
            'location': 'Anywhere'
        },
        {
            'title': 'Frontend Developer',
            'company': 'n/a',  # Invalid company
            'description': 'Build React applications',  # Too short
            'url': 'https://example.com/job/789',
            'location': 'New York'
        }
    ]

    quality, rejected = filter_jobs(test_jobs)

    print(f"\nQuality jobs: {len(quality)}")
    for job in quality:
        print(f"  - {job['title']} at {job['company']} (score: {job['_quality_score']})")

    print(f"\nRejected jobs: {len(rejected)}")
    for item in rejected:
        job = item['job']
        print(f"  - {job['title']} - {item['reason']} (score: {item['score']})")

    print(f"\nQuality stats:")
    stats = get_quality_stats(quality)
    for key, value in stats.items():
        print(f"  {key}: {value}")
