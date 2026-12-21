"""
Free ATS job scraper for TechJobs360 — zero per-job cost.

WHY THIS EXISTS INSTEAD OF A PAID SCRAPING SERVICE
--------------------------------------------------
Greenhouse, Lever, Ashby, Workable, SmartRecruiters and Recruitee all publish
*public, unauthenticated JSON endpoints* so that customer companies can embed
their own job board on their own marketing site. They are documented, intended
for programmatic reads, and require no key.

The paid "Greenhouse/Lever/Ashby scraper" products sold on scraping
marketplaces at $1–$12 per 1,000 jobs are wrappers around these same endpoints.
Calling them directly costs nothing.

WHY ATS BOARDS AND NOT LINKEDIN / INDEED
----------------------------------------
The single most important field for TechJobs360 is a real apply URL. Scraping
an aggregator yields links back to that aggregator, which gives a visitor no
reason to come here instead of going there. An ATS posting *is* the employer's
own application page, so every job this module emits carries a genuine,
permanent, direct apply link.

CONTRACT
--------
scrape_all() returns a list of dicts shaped for
techjobs360_pipeline.publish_job_post():

    title, company, location, salary, description, apply_url,
    plus extras: skills, posted_date, valid_through, work_mode,
    experience_level, source_ats, domain

A posting without a resolvable apply URL is dropped, never published.
"""

import html
import json
import re
import time
import urllib.error
import random
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

USER_AGENT = "TechJobs360-JobBot/1.0 (+https://www.techjobs360.com)"
REQUEST_TIMEOUT = 20
RETRY_DELAY_SECONDS = 2


def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


# Hosts that still answered HTTP 429 after our waits. Each such job cost 90 s of
# waiting, so four KBR jobs in a row ran the scrape past its 15-minute limit
# (8 of 22 runs cancelled, 14-20 Dec). Once a host says "too many", leave it
# alone for the rest of this run; its jobs are picked up next run.
RATE_LIMITED_HOSTS = set()


def _host(url):
    return urllib.parse.urlsplit(url).netloc.lower()


def _get_json(url, retries=2):
    """GET a public JSON endpoint. Returns parsed JSON or None (never raises)."""
    if _host(url) in RATE_LIMITED_HOSTS:
        return None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            })
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as res:
                return json.loads(res.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            # 404 means the board token is wrong or the company left the ATS.
            # Retrying will not help, so give up immediately and let the caller prune it.
            if e.code in (404, 403, 410):
                return None
            if e.code == 429 and attempt < retries:
                try:
                    wait = min(int(e.headers.get("Retry-After") or 0), 120)
                except ValueError:
                    wait = 0
                time.sleep(max(wait, 30 * (attempt + 1)))   # the site asked us to slow down
                continue
            if attempt == retries:
                log(f"    HTTP {e.code} on {url}")
                if e.code == 429:
                    RATE_LIMITED_HOSTS.add(_host(url))
                    log(f"    {_host(url)} is rate-limiting us: skipping it for the rest of this run")
                return None
        except Exception as e:
            if attempt == retries:
                log(f"    Fetch failed for {url}: {e}")
                return None
        time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
    return None



def _post_json(url, payload, retries=2):
    """POST JSON to a public endpoint. Returns parsed JSON or None (never raises)."""
    if _host(url) in RATE_LIMITED_HOSTS:
        return None
    body = json.dumps(payload).encode("utf-8")
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=body, method="POST", headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Content-Type": "application/json",
            })
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as res:
                return json.loads(res.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 403, 410, 422):
                return None
            if attempt == retries:
                log(f"    HTTP {e.code} on {url}")
                return None
        except Exception as e:
            if attempt == retries:
                log(f"    Fetch failed for {url}: {e}")
                return None
        time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
    return None

# ---------------------------------------------------------------------------
# ATS adapters
#
# Each adapter takes a board token and returns a list of raw-ish job dicts in
# this module's common shape. Field availability differs per platform; missing
# values are left empty rather than invented, because a fabricated salary or
# location would end up in JobPosting structured data.
# ---------------------------------------------------------------------------

def _fetch_greenhouse(token):
    data = _get_json(
        f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    )
    if not data or "jobs" not in data:
        return None
    out = []
    for j in data["jobs"]:
        out.append({
            "title": j.get("title", ""),
            "location": (j.get("location") or {}).get("name", ""),
            # Greenhouse returns the body HTML-*escaped* ("&lt;p&gt;..."), so it
            # arrives double-encoded. Unescape once here; the publisher strips
            # the resulting real tags. Without this the page shows literal
            # "&lt;div class=&quot;...&quot;&gt;" as visible text.
            "description": html.unescape(j.get("content") or ""),
            "apply_url": j.get("absolute_url", ""),
            # first_published is when the req went live; updated_at changes on any edit
            # and made months-old openings look new.
            "posted_date": (j.get("first_published") or j.get("updated_at") or "")[:10],
            "salary": "",
            "skills": [],
        })
    return out


def _fetch_lever(token):
    data = _get_json(f"https://api.lever.co/v0/postings/{token}?mode=json")
    if not isinstance(data, list):
        return None
    out = []
    for j in data:
        cats = j.get("categories") or {}
        # Lever splits the body into descriptionPlain plus structured "lists"
        # (Requirements, Responsibilities...). Flatten them into one text blob.
        body = j.get("descriptionPlain") or j.get("description") or ""
        for lst in (j.get("lists") or []):
            body += "\n\n" + (lst.get("text") or "") + "\n" + (lst.get("content") or "")
        out.append({
            "title": j.get("text", ""),
            "location": cats.get("location", ""),
            "description": body,
            "apply_url": j.get("hostedUrl") or j.get("applyUrl") or "",
            "posted_date": _epoch_ms_to_iso(j.get("createdAt")),
            "salary": (j.get("salaryRange") or {}).get("min") and _lever_salary(j) or "",
            "skills": [],
        })
    return out


def _lever_salary(j):
    r = j.get("salaryRange") or {}
    lo, hi, cur = r.get("min"), r.get("max"), r.get("currency") or ""
    if lo and hi:
        return f"{cur} {lo:,} – {hi:,}".strip()
    return ""


def _epoch_ms_to_iso(ms):
    if not ms:
        return ""
    try:
        return datetime.utcfromtimestamp(int(ms) / 1000).strftime("%Y-%m-%d")
    except Exception:
        return ""


def _fetch_ashby(token):
    data = _get_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"
    )
    if not data or "jobs" not in data:
        return None
    out = []
    for j in data["jobs"]:
        comp = j.get("compensation") or {}
        out.append({
            "title": j.get("title", ""),
            "location": j.get("location") or "",
            "description": j.get("descriptionPlain") or j.get("descriptionHtml") or "",
            "apply_url": j.get("applyUrl") or j.get("jobUrl") or "",
            "posted_date": (j.get("publishedAt") or "")[:10],
            "salary": comp.get("compensationTierSummary") or "",
            "skills": [],
            "work_mode": "Remote" if j.get("isRemote") else "",
        })
    return out


def _fetch_workable(token):
    data = _get_json(
        f"https://apply.workable.com/api/v1/widget/accounts/{token}?details=true"
    )
    if not data or "jobs" not in data:
        return None
    out = []
    for j in data["jobs"]:
        loc = j.get("location") or {}
        city = loc.get("city") or ""
        country = loc.get("country") or ""
        out.append({
            "title": j.get("title", ""),
            "location": ", ".join([p for p in (city, country) if p]),
            "description": j.get("description") or "",
            "apply_url": j.get("application_url") or j.get("url") or "",
            "posted_date": (j.get("published_on") or "")[:10],
            "salary": "",
            "skills": [],
            "work_mode": "Remote" if loc.get("telecommuting") else "",
        })
    return out


def _fetch_smartrecruiters(token):
    data = _get_json(
        f"https://api.smartrecruiters.com/v1/companies/{token}/postings?limit=100"
    )
    if not data or "content" not in data:
        return None
    out = []
    for j in data["content"]:
        loc = j.get("location") or {}
        city = loc.get("city") or ""
        country = loc.get("country") or ""
        out.append({
            "title": j.get("name", ""),
            "location": ", ".join([p for p in (city, country) if p]),
            # The list endpoint omits the body; the detail endpoint costs an extra
            # request per job. Left empty here and enriched later only for jobs
            # that survive filtering, to keep request volume sane.
            "description": "",
            # Built from token and id, not from j["ref"]. ref is the API self
            # link (.../v1/companies/<token>/postings/<id>); swapping only the
            # host leaves "/postings/" in the path, and that URL 404s on the
            # public careers site. Every SmartRecruiters listing on the site was
            # published with a dead apply link because of it.
            "apply_url": (
                f"https://jobs.smartrecruiters.com/{token}/{j['id']}"
                if j.get("id") else
                (j.get("ref") or "").replace(
                    "api.smartrecruiters.com/v1/companies", "jobs.smartrecruiters.com"
                ).replace("/postings/", "/")
            ),
            "posted_date": (j.get("releasedDate") or "")[:10],
            "salary": "",
            "skills": [],
            "_sr_detail": f"https://api.smartrecruiters.com/v1/companies/{token}/postings/{j.get('id','')}",
        })
    return out


def _fetch_recruitee(token):
    data = _get_json(f"https://{token}.recruitee.com/api/offers/")
    if not data or "offers" not in data:
        return None
    out = []
    for j in data["offers"]:
        out.append({
            "title": j.get("title", ""),
            "location": ", ".join(
                [p for p in (j.get("city"), j.get("country")) if p]
            ),
            "description": j.get("description") or "",
            "apply_url": j.get("careers_url") or j.get("careers_apply_url") or "",
            "posted_date": (j.get("published_at") or "")[:10],
            "salary": "",
            "skills": [],
        })
    return out


# Workday career sites (Nvidia, Adobe, Intel, Walmart...) load their job list
# from a JSON endpoint on the same host, /wday/cxs/<tenant>/<site>/jobs. It needs
# no key and is what the public careers page itself calls. This is how the big
# MNCs that never use Greenhouse or Lever are covered for free.
#
# Registry token: "<host>/<tenant>/<site>", the three parts of the careers URL
# https://<host>/<site> and of the endpoint above. Example:
#   nvidia.wd5.myworkdayjobs.com/nvidia/NVIDIAExternalCareerSite
WORKDAY_PAGES = 5          # 20 jobs a page, newest first once the India filter is on
_WD_DAYS = re.compile(r"(\d+)(\+?)\s+days?\s+ago", re.I)


def _wd_posted_date(text):
    """'Posted Today' / 'Posted Yesterday' / 'Posted 3 Days Ago' / '30+' -> ISO date."""
    t = (text or "").lower()
    if "today" in t:
        d = date.today()
    elif "yesterday" in t:
        d = date.today() - timedelta(days=1)
    else:
        m = _WD_DAYS.search(t)
        if not m:
            return ""
        d = date.today() - timedelta(days=int(m.group(1)) + (1 if m.group(2) else 0))
    return d.isoformat()


def _wd_india_facet(facets):
    """(facetParameter, id) of the 'India' location value, wherever the tenant keeps it."""
    for f in facets or []:
        param = f.get("facetParameter")
        for v in f.get("values") or []:
            if v.get("facetParameter"):          # a nested facet group
                hit = _wd_india_facet([v])
                if hit:
                    return hit
            elif param and v.get("id") and (v.get("descriptor") or "").strip().lower() == "india":
                return param, v["id"]
    return None


def _fetch_workday(token):
    try:
        host, tenant, site = token.split("/")
    except (AttributeError, ValueError):
        return None
    time.sleep(2)   # Workday rate-limits bursts; a short gap between tenants costs ~80 s a run
    api = f"https://{host}/wday/cxs/{tenant}/{site}"
    first = _post_json(f"{api}/jobs", {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""})
    if not first or "jobPostings" not in first:
        return None
    india = _wd_india_facet(first.get("facets"))
    query = {
        "appliedFacets": {india[0]: [india[1]]} if india else {},
        "limit": 20, "offset": 0,
        # Without a country filter the tenant's search text is the next best thing;
        # the location check downstream drops anything that is not in India.
        "searchText": "" if india else "India",
    }
    out = []
    for page in range(WORKDAY_PAGES):
        query["offset"] = page * 20
        data = _post_json(f"{api}/jobs", query)
        posts = (data or {}).get("jobPostings") or []
        for p in posts:
            path = p.get("externalPath") or ""
            if not path.startswith("/job/"):
                continue
            loc = (p.get("locationsText") or "").strip()
            # "3 Locations" says nothing; the path carries the primary one,
            # "/job/India-Bengaluru/...", which reads as "Bengaluru, India".
            if not loc or re.match(r"^\d+\s+locations?$", loc, re.I):
                seg = path.split("/")[2] if path.count("/") >= 2 else ""
                loc = ", ".join(reversed(seg.split("-", 1))) if seg else ""
            if india and not is_india_or_remote(loc):
                loc = "India"                    # the India filter already vouched for it
            out.append({
                "title": p.get("title", ""),
                "location": loc,
                "description": "",               # list has no body; filled at publish time
                "apply_url": f"https://{host}/{site}{path}",
                "posted_date": _wd_posted_date(p.get("postedOn")),
                "salary": "",
                "skills": [],
                "_wd_detail": f"{api}{path}",
            })
        if len(posts) < 20:
            break
        time.sleep(0.5)
    return out


ATS_ADAPTERS = {
    "greenhouse": _fetch_greenhouse,
    "lever": _fetch_lever,
    "ashby": _fetch_ashby,
    "workable": _fetch_workable,
    "smartrecruiters": _fetch_smartrecruiters,
    "recruitee": _fetch_recruitee,
    "workday": _fetch_workday,
}


# ---------------------------------------------------------------------------
# Company registry
#
# Loaded from ats_companies.json so the list can be edited without touching
# code. Probe mode (`python ats_scraper.py --probe`) verifies every entry and
# reports which tokens are dead, so the registry stays honest over time.
# ---------------------------------------------------------------------------

REGISTRY_PATH = "ats_companies.json"

# A board token is a URL slug, not a brand. Publishing "gitlab is hiring" instead
# of "GitLab is hiring" looks careless on a page whose whole pitch is that the
# listing is verified, so brands whose casing is not simple title-case are named
# explicitly. Anything absent falls back to title-casing the slug.
DISPLAY_NAMES = {
    "gitlab": "GitLab", "mongodb": "MongoDB", "postman": "Postman",
    "observeai": "Observe.AI", "olaelectric": "Ola Electric",
    "browserstack": "BrowserStack", "clevertap": "CleverTap",
    "leadsquared": "LeadSquared", "mindtickle": "Mindtickle",
    "sharechat": "ShareChat", "phonepe": "PhonePe", "byjus": "BYJU'S",
    "cred": "CRED", "zerodha": "Zerodha", "cars24": "CARS24",
    "healthifyme": "HealthifyMe", "curefit": "Cult.fit",
    "urbancompany": "Urban Company", "pristyncare": "Pristyn Care",
    "sumologic": "Sumo Logic", "hashicorp": "HashiCorp",
    "gocardless": "GoCardless", "thoughtworks": "Thoughtworks",
    "smartrecruiters": "SmartRecruiters", "doordash": "DoorDash",
    "airtable": "Airtable", "squarespace": "Squarespace",
    "zscaler": "Zscaler", "nutanix": "Nutanix", "freshworks": "Freshworks",
    "chargebee": "Chargebee", "darwinbox": "Darwinbox", "atlan": "Atlan",
    "entropik": "Entropik", "whatfix": "Whatfix", "unacademy": "Unacademy",
    "meesho": "Meesho", "swiggy": "Swiggy", "slice": "Slice", "groww": "Groww",
}


def display_name(slug):
    if slug in DISPLAY_NAMES:
        return DISPLAY_NAMES[slug]
    return " ".join(w.capitalize() for w in re.split(r"[-_]", str(slug or "")))


def load_registry(path=REGISTRY_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        log(f"Registry {path} not found — no companies to scrape.")
        return []


# ---------------------------------------------------------------------------
# Filtering and classification
# ---------------------------------------------------------------------------

INDIA_LOCATION_TOKENS = (
    "india", "bengaluru", "bangalore", "hyderabad", "pune", "chennai",
    "mumbai", "delhi", "gurgaon", "gurugram", "noida", "kolkata",
    "ahmedabad", "kochi", "cochin", "trivandrum", "thiruvananthapuram",
    "coimbatore", "jaipur", "indore", "chandigarh", "mysore", "mysuru",
    "vizag", "visakhapatnam", "bhubaneswar", "nagpur",
)

REMOTE_TOKENS = ("remote", "anywhere", "work from home", "distributed")

# A remote posting is only useful to this audience if an Indian candidate can
# actually take it. "Remote, Canada" and "Remote - United States" are remote in
# name only; they are tied to a jurisdiction nobody reading this site can work
# from. Matching on the word "remote" alone let those through, so a remote job
# is accepted only when it either names India or names no other country at all.
FOREIGN_LOCATION_TOKENS = (
    "united states", "usa", "u.s.", "canada", "united kingdom", "england",
    "scotland", "ireland", "germany", "france", "spain", "italy", "portugal",
    "netherlands", "belgium", "poland", "romania", "czech", "sweden", "norway",
    "denmark", "finland", "switzerland", "austria", "australia", "new zealand",
    "singapore", "japan", "china", "korea", "brazil", "mexico", "argentina",
    "colombia", "chile", "israel", "uae", "dubai", "philippines", "vietnam",
    "indonesia", "malaysia", "thailand", "nigeria", "kenya", "south africa",
    "estonia", "latvia", "lithuania", "hungary", "bulgaria", "greece",
    "croatia", "serbia", "slovakia", "slovenia", "ukraine", "turkey", "egypt",
    "morocco", "ghana", "peru", "uruguay", "costa rica", "panama", "taiwan",
    "hong kong", "pakistan", "bangladesh", "sri lanka", "nepal", "armenia",
    "georgia", "kazakhstan", "cyprus", "malta", "luxembourg", "iceland",
    "emea", "latam", "amer", "namer", "north america", "south america",
    "europe", "united arab",
)

# Country/state abbreviations must match as whole words: a substring test for
# "us" hits "Austin" and "Belarus", and "ca" hits "Chandigarh". Spelling them out
# as \b-anchored alternatives is what catches "San Francisco, CA, US; Remote, US",
# which the long-form list above misses entirely.
FOREIGN_ABBREV_RE = re.compile(
    r"\b(us|usa|uk|ca|eu|uae|nyc|sf|dc|"
    r"ny|nj|tx|wa|il|ma|va|ga|co|az|or|nc|pa|oh|mi|mn|"
    r"on|bc|qc|ab)\b",
    re.I,
)

# Maps a job to one of the site's existing WordPress category slugs.
# Order matters: the first matching domain wins, so the more specific
# domains are listed before the general software one.
DOMAIN_RULES = [
    ("data-science-ai", (
        "data scien", "machine learning", " ml ", "deep learning", "ai engineer",
        "data engineer", "analytics", "nlp", "computer vision", "llm",
        "data analyst", "big data", "mlops",
    )),
    ("cloud-devops", (
        "devops", "site reliability", " sre", "platform engineer", "cloud engineer",
        "infrastructure", "kubernetes", "aws", "azure", "gcp", "observability",
    )),
    ("qa-automation-testing", (
        "qa ", "quality assurance", "test engineer", "sdet", "automation engineer",
        "quality engineer", "test automation",
    )),
    ("android-mobile-developer", (
        "android", "ios ", "mobile engineer", "mobile developer", "react native",
        "flutter", "swift", "kotlin",
    )),
    ("frontend-developer", (
        "frontend", "front-end", "front end", "react", "angular", "vue",
        "ui engineer", "web developer",
    )),
    ("backend-developer", (
        "backend", "back-end", "back end", "java developer", "golang", "python engineer",
        "node", "api engineer", "server", "microservice",
    )),
    ("full-stack-developer", ("full stack", "fullstack", "full-stack")),
    ("software-engineering", (
        "software engineer", "sde", "developer", "programmer", "engineer",
    )),
]

# Titles that are not engineering roles, even when they appear on a tech
# company's board. Keeps the feed on-topic for the site's audience.
EXCLUDE_TITLE_TOKENS = (
    "sales", "account executive", "recruiter", "talent acquisition",
    "customer success", "marketing", "hr ", "human resources", "legal",
    "counsel", "finance", "accountant", "office manager", "executive assistant",
    "business development", "partnerships", "content writer", "copywriter",
    "social media", "community manager", "procurement", "facilities",
)


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


_CC_UPPER = {"IN": "India", "US": "United States", "GB": "United Kingdom", "DE": "Germany", "SG": "Singapore",
             "IE": "Ireland", "NL": "Netherlands", "FR": "France", "PL": "Poland", "AE": "United Arab Emirates"}
_CC_LOWER = {"in": "India", "us": "United States", "uk": "United Kingdom", "gb": "United Kingdom", "de": "Germany",
             "sg": "Singapore", "ie": "Ireland", "nl": "Netherlands", "fr": "France", "pl": "Poland"}


def _cap_words(text):
    # "bengaluru" -> "Bengaluru", "hosur road bangalore" -> "Hosur Road Bangalore"; "20th" stays "20th".
    return " ".join(w[:1].upper() + w[1:] for w in text.split(" "))


def tidy_location(location):
    """A readable place for the page and Google's jobLocation (14 Dec 2026).

    Workday sends "IN-HARYANA-GURUGRAM-10th Floor, Tower 10B, DLF Cyber City..." and SmartRecruiters
    "bengaluru, in"; both were published as is. Gives "Gurugram, Haryana, India" and "Bengaluru, India".
    Deliberately narrow: anything else is returned unchanged ("San Francisco, CA" is a state, not Canada)."""
    loc = re.sub(r"\s+", " ", str(location or "")).strip()
    if not loc or ";" in loc:
        return loc
    # Workday: upper-case country code, state, city, then the street address.
    # Needs a street-address tail, or a 2-letter state: "DE-Berlin-Trion Building" is country-city-building.
    m = re.match(r"^([A-Z]{2})-([A-Za-z .&']+?)-([A-Za-z .&']+?)(-.+)?$", loc)
    if m and m.group(1) in _CC_UPPER and (m.group(4) or re.fullmatch(r"[A-Z]{2}", m.group(2).strip())):
        state, city = (_cap_words(g.strip().lower()) if g.strip().isupper() and len(g.strip()) > 3 else g.strip()
                       for g in m.group(2, 3))
        return ", ".join(dict.fromkeys(p for p in (city, state, _CC_UPPER[m.group(1)]) if p))
    # SmartRecruiters: ends in a lower-case country code ("bengaluru, in", "Chennai, in").
    parts = [p.strip() for p in loc.split(",") if p.strip()]
    if len(parts) >= 2 and parts[-1] in _CC_LOWER:
        return ", ".join([_cap_words(p) if p.islower() else p for p in parts[:-1]] + [_CC_LOWER[parts[-1]]])
    # One shouted word ("BANGALORE"); "REMOTE US" and "NYC OR REMOTE" stay as sent.
    if re.fullmatch(r"[A-Z]{4,30}", loc):
        return _cap_words(loc.lower())
    return loc


def is_india_or_remote(location):
    """True when an India-based candidate could plausibly take this role.

    India is matched first, so "Remote, Bangalore, India" wins regardless of any
    other country also listed. Otherwise a remote role qualifies only if it is
    unscoped — naming another country disqualifies it (see FOREIGN_LOCATION_TOKENS).
    """
    loc = _norm(location)
    if not loc:
        return False
    if any(tok in loc for tok in INDIA_LOCATION_TOKENS):
        return True
    if any(tok in loc for tok in REMOTE_TOKENS):
        if any(tok in loc for tok in FOREIGN_LOCATION_TOKENS):
            return False
        return not FOREIGN_ABBREV_RE.search(loc)
    return False


# Core engineering (mechanical, manufacturing, process, civil, electrical...) is a
# first-class lane on TechJobs360 (job category "Core Engineering" and its
# disciplines). Until 2026-12-01 these titles were dropped here because they are
# not software, so the site got almost no new core roles.
CORE_TITLE_RE = re.compile(
    r"\b(engineer\s*[-–—]\s*(process|mechanical|manufacturing|civil|electrical|piping)|mechanical|manufacturing|production engineer|process engineer|process design|piping|hvac|mep|"
    r"civil|structural|electrical|instrumentation|chemical engineer|mechatronics|maintenance engineer|"
    r"plant engineer|reliability engineer|quality engineer|qa/qc|qc engineer|welding|metallurg\w*|"
    r"rotating equipment|static equipment|boiler|commissioning engineer|project engineer|planning engineer|"
    r"design engineer|tool design|cad engineer|stress engineer|hse|ehs|safety engineer|"
    r"hydrogen|electrolyser|electrolyzer|turbine|substation|power systems?|automotive|aerospace|"
    r"supply chain engineer|industrial engineer|npd|new product development|nvh|powertrain)\b")
SOFTWARE_TITLE_RE = re.compile(
    r"\b(software|developer|data|cloud|devops|front ?end|back ?end|full ?stack|sdet|sap|salesforce|java|python|"
    r"react|android|ios|machine learning|ml|cyber|network|firmware|embedded|sre|kubernetes|database|it support|"
    r"servicenow|\.net|qa automation|test automation|automation test)\b")


def is_core_title(title):
    t = _norm(title)
    return bool(CORE_TITLE_RE.search(t)) and not SOFTWARE_TITLE_RE.search(t)


def classify_domain(title):
    """Return a WordPress category slug for the job, or None if it isn't tech."""
    t = " " + _norm(title) + " "
    if any(tok in t for tok in EXCLUDE_TITLE_TOKENS):
        return None
    if is_core_title(title):
        return "core-engineering"
    for slug, tokens in DOMAIN_RULES:
        if any(tok in t for tok in tokens):
            return slug
    return None


def detect_work_mode(location, existing=""):
    if existing:
        return existing
    loc = _norm(location)
    if any(tok in loc for tok in REMOTE_TOKENS):
        return "Remote"
    if "hybrid" in loc:
        return "Hybrid"
    return "On-site"


def guess_experience_level(title):
    t = _norm(title)
    if any(k in t for k in ("intern", "trainee", "graduate", "fresher", "campus")):
        return "0-2"
    if any(k in t for k in ("principal", "staff", "director", "head of", "vp ")):
        return "10+"
    if any(k in t for k in ("senior", "sr.", "lead", "architect")):
        return "5-10"
    if re.search(r"\b(i{1,3}|1|2)\b", t) and "engineer" in t:
        return "0-2"
    return "2-5"


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def scrape_company(entry):
    """Fetch and normalise one company's board. Returns (jobs, status)."""
    ats = entry.get("ats")
    token = entry.get("token")
    # Registry entries written by discover_ats_boards.py carry the slug as
    # "name"; map it to a presentable brand unless a human set one explicitly.
    name = entry.get("display_name") or display_name(entry.get("name") or token)
    adapter = ATS_ADAPTERS.get(ats)
    if not adapter:
        return [], "unknown-ats"

    raw = adapter(token)
    if raw is None:
        return [], "dead"

    jobs = []
    for r in raw:
        title = (r.get("title") or "").strip()
        apply_url = (r.get("apply_url") or "").strip()

        # Hard gate. A posting we cannot link to has no value to a visitor and
        # must never reach the publisher.
        if not title or not apply_url.startswith("http"):
            continue

        location = (r.get("location") or "").strip()
        if not is_india_or_remote(location):
            continue
        location = tidy_location(location)

        domain = classify_domain(title)
        if not domain:
            continue

        jobs.append({
            "title": title,
            "company": name,
            "location": location,
            "salary": (r.get("salary") or "").strip(),
            "description": r.get("description") or "",
            "apply_url": apply_url,
            "skills": r.get("skills") or [],
            "posted_date": r.get("posted_date") or "",
            "work_mode": detect_work_mode(location, r.get("work_mode", "")),
            "experience_level": guess_experience_level(title),
            "source_ats": ats,
            "domain": domain,
            "_sr_detail": r.get("_sr_detail") or "",
            "_wd_detail": r.get("_wd_detail") or "",
        })
    return jobs, "ok"


def fetch_detail_description(job):
    """Fill an empty description from the ATS detail endpoint (SmartRecruiters, Workday).

    The SmartRecruiters list endpoint has no body, so those jobs were published
    with only "The employer's posting has the full description" -- a thin page
    for Google for Jobs. Called only for jobs about to be published, so it costs
    one request per published job. Returns "" on any problem (never raises).
    """
    if job.get("description"):
        return job["description"]
    wd = job.get("_wd_detail") or ""
    if wd:
        data = _get_json(wd, retries=2)
        info = (data or {}).get("jobPostingInfo") or {}
        return (info.get("jobDescription") or "").strip()
    url = job.get("_sr_detail") or ""
    if not url:
        return ""
    data = _get_json(url, retries=1)
    try:
        sections = ((data or {}).get("jobAd") or {}).get("sections") or {}
        parts = []
        for key in ("jobDescription", "qualifications", "additionalInformation"):
            sec = sections.get(key) or {}
            text = (sec.get("text") or "").strip()
            if text:
                heading = html.escape((sec.get("title") or "").strip())
                parts.append((f"<h3>{heading}</h3>" if heading else "") + text)
        return "\n".join(parts)
    except Exception as e:
        log(f"    SmartRecruiters detail unreadable for {url}: {e}")
        return ""


def dedupe(jobs):
    """Drop repeats of the same role. Keyed on apply URL, then company+title."""
    seen_urls = set()
    seen_pairs = set()
    out = []
    for j in jobs:
        url_key = j["apply_url"].split("?")[0].rstrip("/").lower()
        pair_key = (_norm(j["company"]), _norm(j["title"]), _norm(j["location"]))
        if url_key in seen_urls or pair_key in seen_pairs:
            continue
        seen_urls.add(url_key)
        seen_pairs.add(pair_key)
        out.append(j)
    return out


def scrape_all(registry=None, per_domain_cap=None, total_cap=None):
    """Scrape every company in the registry and return filtered, deduped jobs.

    per_domain_cap balances the feed across domains so one large board cannot
    flood the site with a single category.
    """
    registry = registry if registry is not None else load_registry()
    if not registry:
        return []

    all_jobs = []
    dead = []
    # Workday answers HTTP 429 to most tenants in a run (32 of 40 on 21 Dec), and
    # always to whichever come after it starts. A new order each run spreads the
    # lucky slots, so every employer is read some runs instead of the same ones never.
    registry = list(registry)
    random.shuffle(registry)
    log(f"Scraping {len(registry)} company boards across "
        f"{len(set(e.get('ats') for e in registry))} ATS platforms...")

    for entry in registry:
        jobs, status = scrape_company(entry)
        if status == "dead":
            dead.append(f"{entry.get('name')} ({entry.get('ats')}/{entry.get('token')})")
            continue
        if jobs:
            log(f"  {entry.get('name')}: {len(jobs)} matching roles")
        all_jobs.extend(jobs)

    all_jobs = dedupe(all_jobs)

    if per_domain_cap:
        counts = {}
        capped = []
        for j in all_jobs:
            d = j["domain"]
            if counts.get(d, 0) >= per_domain_cap:
                continue
            counts[d] = counts.get(d, 0) + 1
            capped.append(j)
        all_jobs = capped

    if total_cap:
        all_jobs = all_jobs[:total_cap]

    if dead:
        log(f"\n{len(dead)} dead board token(s) — prune these from {REGISTRY_PATH}:")
        for d in dead:
            log(f"  - {d}")

    by_domain = {}
    for j in all_jobs:
        by_domain[j["domain"]] = by_domain.get(j["domain"], 0) + 1
    log(f"\nCollected {len(all_jobs)} jobs, all with direct apply links.")
    for d, n in sorted(by_domain.items(), key=lambda kv: -kv[1]):
        log(f"  {d}: {n}")

    return all_jobs


def probe(registry=None):
    """Verify every registry entry. Prints which boards are live and which are dead."""
    registry = registry if registry is not None else load_registry()
    live, dead = [], []
    log(f"Probing {len(registry)} board tokens...\n")
    for entry in registry:
        adapter = ATS_ADAPTERS.get(entry.get("ats"))
        if not adapter:
            dead.append((entry, "unknown ats"))
            continue
        raw = adapter(entry.get("token"))
        if raw is None:
            dead.append((entry, "no response / 404"))
            log(f"  DEAD  {entry.get('name'):<28} {entry.get('ats')}/{entry.get('token')}")
        else:
            india = [r for r in raw if is_india_or_remote(r.get("location", ""))]
            tech = [r for r in india if classify_domain(r.get("title", ""))]
            live.append((entry, len(raw), len(tech)))
            log(f"  LIVE  {entry.get('name'):<28} {len(raw):>4} total, "
                f"{len(tech):>3} India/remote tech roles")
    log(f"\n{len(live)} live, {len(dead)} dead.")
    return live, dead


if __name__ == "__main__":
    import sys
    if "--probe" in sys.argv:
        probe()
    else:
        jobs = scrape_all(per_domain_cap=40)
        print(json.dumps(jobs[:3], indent=2)[:3000])
