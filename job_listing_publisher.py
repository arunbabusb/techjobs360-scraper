"""
Publish scraped jobs as WP Job Manager `job_listing` posts.

WHY THIS REPLACES publish_job_post()
------------------------------------
The site runs the JobScout theme on WP Job Manager. Every job surface a visitor
touches — the homepage "Job Posting" block, the /jobs/ archive, the keyword /
location / category search, the city and Remote pages — queries the
`job_listing` post type and its taxonomies.

publish_job_post() writes a plain `post` with WordPress categories. Those posts
rank and are reachable by URL, but no job surface on the site can see them, so
163 India tech roles a day were being collected, published, and then rendered
invisible. The homepage instead showed the leftover Arbeitnow feed: German
listings like "Praktikum - Political Data Engineering (w/d/m)" on a site
positioned as India's tech career hub.

WHAT MAKES THE FILTERS WORK
---------------------------
A filter is only as good as the field it sorts on, and the existing 167
listings have almost none of them: 104 have `_job_location` set to the bare word
"India", `_remote_position` is 0 on every single one, and job types were
assigned without reference to the role (a Staff/Senior engineer is publicly
tagged "Internship"). So this module's real job is not "create a post" — it is
to write, per listing:

    _job_location      a city, not a country
    _remote_position   so the Remote page stops being empty
    _job_expires       so closed roles retire instead of accumulating
    _application       the employer's own apply URL
    job-categories     from classify_domain()
    job-types          derived from the role, never defaulted blindly
    job_listing_region the city term, which is what the city pages query

Every one of these is already computed by the scraper and was previously thrown
away at publish time.

SALARY
------
WP Job Manager exposes `_job_salary_currency` and `_job_salary_unit` over REST
but no amount field, so a stated range cannot be stored structurally. It goes in
the body instead. Nothing here ever invents a figure: an invented range reaches
JobPosting baseSalary and misrepresents the employer in every rich result.
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import listing_styles
from techjobs360_pipeline import (
    WP_URL,
    generate_rich_seo_job_content,
    log,
    wp_headers,
)

# WP Job Manager's REST bases differ from its taxonomy names: the taxonomies are
# job_listing_category / job_listing_type, but they are served at job-categories
# and job-types. Querying the taxonomy name returns 404, which is what made
# these look unwritable at first.
TAX_CATEGORY = "job-categories"
TAX_TYPE = "job-types"
TAX_REGION = "job_listing_region"

# Cities whose region terms the city pages query. Ordered longest-first on match
# so "New Delhi" is not swallowed by "Delhi".
CITY_PATTERNS = [
    ("Bangalore", r"bangalore|bengaluru"),
    ("Hyderabad", r"hyderabad|secunderabad"),
    ("Chennai", r"chennai|madras"),
    ("Pune", r"pune|pimpri"),
    ("Mumbai", r"mumbai|bombay|navi mumbai|thane"),
    ("Delhi NCR", r"delhi|noida|gurgaon|gurugram|ncr|faridabad|ghaziabad"),
    ("Kolkata", r"kolkata|calcutta"),
    ("Ahmedabad", r"ahmedabad|gandhinagar"),
    ("Kochi", r"kochi|cochin|ernakulam|trivandrum|thiruvananthapuram"),
    ("Coimbatore", r"coimbatore"),
    ("Jaipur", r"jaipur"),
    ("Indore", r"indore"),
    ("Chandigarh", r"chandigarh|mohali"),
]

# How long a listing stays live before WP Job Manager expires it. Employers
# rarely publish a closing date, and a job board with no expiry silently fills
# with dead reqs — which is why the site accumulated listings that were never
# retired.
DEFAULT_EXPIRY_DAYS = 45

_term_cache = {}


def _req(method, path, payload=None):
    url = f"{WP_URL}/wp-json{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=45) as res:
        body = res.read()
    return json.loads(body) if body else None


def _term_id(taxonomy, name, slug=None):
    """Find a term by slug, creating it if absent. Cached per run."""
    slug = slug or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    key = (taxonomy, slug)
    if key in _term_cache:
        return _term_cache[key]

    try:
        found = _req("GET", f"/wp/v2/{taxonomy}?slug={urllib.parse.quote(slug)}")
    except urllib.error.HTTPError:
        found = None

    if found:
        _term_cache[key] = found[0]["id"]
        return found[0]["id"]

    try:
        term = _req("POST", f"/wp/v2/{taxonomy}", {"name": name, "slug": slug})
        log(f"    created {taxonomy} term '{slug}'")
        _term_cache[key] = term["id"]
        return term["id"]
    except urllib.error.HTTPError as e:
        # A term that already exists under a different slug comes back as
        # term_exists with the id attached; anything else is worth surfacing.
        try:
            data = json.loads(e.read())
            existing = (data.get("data") or {}).get("term_id")
            if existing:
                _term_cache[key] = existing
                return existing
        except (ValueError, KeyError):
            pass
        log(f"    could not resolve {taxonomy} term '{slug}' (HTTP {e.code})")
        return None


def parse_city(location):
    """City name for a location string, or None when it names no city.

    Returning None matters: it is what stops a Pan-India posting from being
    filed under a city it is not actually in, which is the mistake that would
    make the city pages untrustworthy in a different direction.
    """
    loc = (location or "").lower()
    for city, pattern in CITY_PATTERNS:
        if re.search(pattern, loc):
            return city
    return None


def is_remote(job):
    """True when the posting is genuinely remote."""
    blob = f"{job.get('work_mode','')} {job.get('location','')}".lower()
    return "remote" in blob and "hybrid" not in blob


def derive_job_type(job):
    """(name, slug) for the job-types term.

    Derived from the role, never defaulted blindly. The existing listings were
    typed without reference to the title, which is how a Staff/Senior engineer
    ended up publicly tagged as an internship.
    """
    title = (job.get("title") or "").lower()
    level = (job.get("experience_level") or "").lower()

    # Fresher is checked before internship on purpose. A Graduate Engineer
    # Trainee is a full-time entry-level hire in India, not an internship, and
    # typing it as one is the same mistake that has a Staff/Senior engineer
    # publicly tagged "Internship" on the existing listings.
    if re.search(r"\bfresher\b|\bgraduate\s+engineer\b|\bgraduate\s+trainee\b|\bcampus\b|\bGET\b", title) \
            or "fresher" in level:
        return ("Fresher", "fresher")
    if re.search(r"\bintern(ship)?\b|\bapprentice", title):
        return ("Internship", "internship")
    if re.search(r"\bcontract\b|\bcontractor\b|\bfixed[- ]term\b", title):
        return ("Contract", "contract")
    if re.search(r"\bpart[- ]time\b", title):
        return ("Part Time", "part-time")
    if is_remote(job):
        return ("Remote", "remote")
    return ("Full Time", "full-time")


def region_terms(job):
    """Region term ids: the city when known, plus India or Remote/Global."""
    ids = []
    city = parse_city(job.get("location"))
    if city:
        tid = _term_id(TAX_REGION, city)
        if tid:
            ids.append(tid)
    if is_remote(job):
        tid = _term_id(TAX_REGION, "Remote/Global", "remote-global")
        if tid:
            ids.append(tid)
    tid = _term_id(TAX_REGION, "India")
    if tid and tid not in ids:
        ids.append(tid)
    return ids


DOMAIN_LABELS = {
    "software-engineering": "Software Engineering",
    "data-science-ai": "Data Science & AI",
    "backend-developer": "Backend Developer",
    "frontend-developer": "Frontend Developer",
    "full-stack-developer": "Full Stack Developer",
    "cloud-devops": "Cloud & DevOps",
    "android-mobile-developer": "Android & Mobile Developer",
    "qa-automation-testing": "QA & Automation Testing",
}


def _expiry(job):
    stated = (job.get("valid_through") or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", stated):
        return stated
    fallback = datetime.now(timezone.utc) + timedelta(days=DEFAULT_EXPIRY_DAYS)
    return fallback.strftime("%Y-%m-%d")


def _slug_for(job):
    base = f"{job.get('title','')}-{job.get('company','')}"
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    return slug[:180]


def _existing(slug):
    try:
        found = _req("GET", f"/wp/v2/job-listings?slug={urllib.parse.quote(slug)}&status=publish,draft,expired")
        return found[0]["id"] if found else None
    except urllib.error.HTTPError:
        return None


# Outcome of a publish attempt. DUPLICATE is deliberately distinct from a plain
# failure: a slug that is already on the site will be a duplicate on every future
# run too, so the caller records it as handled instead of retrying it nightly.
# A failure is transient (HTTP error, bad payload) and must stay retryable.
CREATED = "created"
DUPLICATE = "duplicate"
FAILED = "failed"


def publish_job_listing(job, dry_run=False):
    """Publish one job as a job_listing.

    Returns CREATED, DUPLICATE or FAILED. The three are distinct because the
    caller records a duplicate in the published-jobs ledger (it is permanently
    handled) but leaves a failure out of it (worth retrying tomorrow).
    """
    title = (job.get("title") or "").strip()
    company = (job.get("company") or "").strip() or "Employer"
    apply_url = (job.get("apply_url") or "").strip()
    if not title or not apply_url.startswith("http"):
        log(f"  [SKIP] '{title or 'untitled'}': no usable apply URL.")
        return FAILED

    slug = _slug_for(job)
    city = parse_city(job.get("location"))
    type_name, type_slug = derive_job_type(job)
    domain = job.get("domain") or "software-engineering"

    if dry_run:
        log(f"  [DRY] {title} @ {company}")
        log(f"        city={city or '(none)'}  type={type_slug}  "
            f"remote={is_remote(job)}  domain={domain}  expires={_expiry(job)}")
        return CREATED

    if _existing(slug):
        log(f"  [SKIP] '{title}': already listed as '{slug}'.")
        return DUPLICATE

    payload = {
        "title": title,
        "slug": slug,
        # WP Job Manager renders the description through wp_kses_post(), which
        # permits no <style> element: it drops the tags and keeps their text, so
        # an un-inlined body opens with 300 words of raw CSS as visible copy.
        "content": listing_styles.inline(generate_rich_seo_job_content(job)),
        "status": "publish",
        "meta": {
            "_company_name": company,
            # A city where one is known. The bare word "India" is what made the
            # location filter and every city page useless on the existing 167.
            "_job_location": city or (job.get("location") or "India"),
            "_application": apply_url,
            "_remote_position": 1 if is_remote(job) else 0,
            "_job_expires": _expiry(job),
            "_filled": 0,
        },
    }

    cat_id = _term_id(TAX_CATEGORY, DOMAIN_LABELS.get(domain, "Software Engineering"), domain)
    if cat_id:
        payload["job-categories"] = [cat_id]
    type_id = _term_id(TAX_TYPE, type_name, type_slug)
    if type_id:
        payload["job-types"] = [type_id]
    regions = region_terms(job)
    if regions:
        payload[TAX_REGION] = regions

    try:
        created = _req("POST", "/wp/v2/job-listings", payload)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:250]
        log(f"  [FAIL] '{title}': HTTP {e.code} {body}")
        return FAILED

    log(f"  [OK] {title} @ {company} — {city or 'India'} / {type_slug} "
        f"(id {created['id']})")
    return CREATED
