"""
Remote AI training jobs (Mercor, micro1) and the /remote-ai-work/ hub page.

WHAT IT DOES
------------
1. Reads the public job list of each platform whose "jobs_feed" is on (Mercor:
   the JSON work.mercor.com/explore loads, no login) and keeps the active roles
   open to people in India. micro1's reader is built but off; see below.
2. Publishes each new one as a post in "Worldwide Remote Jobs" plus a WP Job Manager
   listing, with the Apply button on Arun's referral link for that platform (Mercor: plain job
   link, no referral, since 10 Dec 2026).
   With more than one feed, new roles alternate between the platforms.
3. Takes down (drafts) roles a platform has closed, so no dead listing stays live.
   A platform that could not be read this run is left alone.
4. Rebuilds the /remote-ai-work/ page from ai_platforms.json: one card per
   platform with its referral link (Mercor, micro1, Ethos, and any added later).
   Every job page also links the other platforms.

micro1 JOB LIST: OFF FOR NOW
----------------------------
On 17 Nov 2026 micro1's job-list API refused requests from GitHub's servers
(HTTP 403 from its AWS firewall; it answers ordinary browsers). That is
micro1's choice, so "jobs_feed" is false for micro1 in ai_platforms.json and
micro1 appears as a referral card on /remote-ai-work/ and a link on every job
page. If micro1 later gives access (a partner feed, say), set jobs_feed to true:
the reader below is tested against micro1's page format.

WHICH micro1 ROLES (when the feed is on)
----------------------------------------
micro1 gives no country list, so a role is kept only when its "Location" line
says remote or worldwide without naming a country, and neither the title nor
the description limits it to a country ("US-based", "(Canada)", "U.S. military
veterans", "licensed in the United States" and the like).

DISCLOSURE
----------
Every page says, next to the Apply button, that the link is a referral link and
TechJobs360 may earn a referral bonus. Referral terms require referral outreach
to be accurate and non-misleading, and Google expects paid links to be marked,
so the links carry rel="sponsored nofollow".

Dry run by default.

    python remote_ai_jobs.py                 # what would be published / retired
    python remote_ai_jobs.py --apply         # do it (default 12 new roles a run)
    python remote_ai_jobs.py --apply --page-only
    python remote_ai_jobs.py --sources-only  # read the platforms only, no WordPress
"""

import argparse
import hashlib
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

from company_logos import _get_all, _req
from job_listing_publisher import TAX_CATEGORY
from techjobs360_pipeline import (
    WP_URL,
    attach_featured_card,
    log,
    submit_to_indexnow,
)

MERCOR_API = "https://aws.api.mercor.com/work/listings-explore-page"
MICRO1_API = "https://prod-api.micro1.ai/api/v1/job/portal/referral/{code}/jobs?page={page}&limit=100"
MICRO1_POST = "https://jobs.micro1.ai/post/{id}"
MICRO1_PREFIX = "m1:"                 # ledger keys; Mercor keys have no prefix
ALIGNERR_PREFIX = "al:"
ALIGNERR_JOBS = "https://www.alignerr.com/jobs"
ALIGNERR_SITEMAP = "https://www.alignerr.com/sitemap.xml"
ALIGNERR_PAGE_BUDGET = 40             # Alignerr job pages read per run, at most
TERAC_PREFIX = "tr:"
TERAC_LIST = "https://terac.com/opportunities"
TERAC_PAGE_BUDGET = 25                # Terac opportunity pages read per run, at most
MICRO1_PAGE_BUDGET = 45               # micro1 job pages read per run, at most
PLATFORMS_PATH = "ai_platforms.json"
LEDGER_PATH = "remote_ai_ledger.json"
CATEGORY_NAME, CATEGORY_SLUG = "Worldwide Remote Jobs", "worldwide-remote-jobs"
OLD_CATEGORY_SLUG = "remote-ai-jobs"   # first name, 17 Nov 2026; renamed in place
CATEGORY_DESC = ("Remote AI training and expert jobs open worldwide, India included, paid in US "
                 "dollars: software, data, engineering, finance, medicine, languages and more, "
                 "from Mercor, micro1 and similar platforms.")
CONTENT_VERSION = 4                   # bump to re-render pages already published
REMOTE_TECH_CATEGORY = 663          # existing "Remote Tech Jobs" post category
REMOTE_JOB_TYPE = 51                # existing WP Job Manager "Remote" job type
HUB_SLUG = "remote-ai-work"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

# Fields that suit a tech audience go first when choosing what to publish.
DOMAIN_ORDER = ["Software Engineering", "AI and Machine Learning", "Data Analysis",
                "Cybersecurity", "Other Engineering", "Robotics",
                "Life, Physical, and Social Science", "Finance", "Business Operations",
                "Medicine", "Generalist", "Law", "Language and Audio", "Arts & Design",
                "Sales and Marketing", "Humanities"]
TECH_DOMAINS = {"Software Engineering", "Data Analysis", "AI and Machine Learning", "Cybersecurity"}

# micro1's field slugs, shown with the same names Mercor uses where they match.
MICRO1_DOMAINS = {
    "software-engineering": "Software Engineering", "ai-machine-learning": "AI and Machine Learning",
    "data-analysis": "Data Analysis", "cybersecurity": "Cybersecurity",
    "applied-engineering": "Other Engineering", "robotics": "Robotics",
    "sciences-research": "Life, Physical, and Social Science", "finance": "Finance",
    "business-operations": "Business Operations", "medicine": "Medicine",
    "generalist": "Generalist", "law": "Law", "language-audio": "Language and Audio",
    "arts-design": "Arts & Design", "sales-marketing": "Sales and Marketing",
    "humanities": "Humanities",
}

PLATFORM_SITES = {"Mercor": "https://www.mercor.com", "micro1": "https://www.micro1.ai",
                  "AfterQuery": "https://www.afterquery.com", "Snorkel AI": "https://snorkel.ai",
                  "Prolific": "https://www.prolific.com", "Handshake": "https://joinhandshake.com",
                  "Terac": "https://terac.com"}

# AI companies hiring remote staff on their own public job boards (Arun, 23 Nov
# 2026: "Yes to AfterQuery, Snorkel AI and Prolific"). No referral link: Apply goes
# straight to the employer. Remote roles from any country are kept (US/UK added
# 23 Nov at Arun's request); hybrid and on-site roles are not.
EMPLOYER_PREFIX = "emp:"
EMPLOYER_BOARDS = [
    {"key": "afterquery", "name": "AfterQuery", "ats": "ashby", "token": "afterquery"},
    {"key": "snorkelai", "name": "Snorkel AI", "ats": "greenhouse", "token": "snorkelai"},
    {"key": "prolific", "name": "Prolific", "ats": "greenhouse", "token": "prolific"},
    # Handshake (Arun, 24 Nov). Its India roles come in through ats_companies.json
    # like any employer board, so this path takes only the remote roles outside India.
    {"key": "handshake", "name": "Handshake", "ats": "ashby", "token": "handshake", "india_via_main": True},
]
EMPLOYER_PER_RUN = 4   # new employer roles a run, at most, shared across the three
APPLY_STEPS = {
    "Mercor": ("You apply on Mercor's site: create a Mercor profile, upload your CV and complete "
               "the steps the listing asks for, which usually include a short interview. Mercor "
               "decides who is selected, and pay is agreed with Mercor."),
    "Terac": ("The button below opens Terac's sign-up page through TechJobs360's referral link. "
              "Create your free Terac account, then open Opportunities on Terac and find "
              "this one by its title. Most start with a short screening interview. Terac "
              "decides who is selected, and pay is agreed with Terac."),
    "micro1": ("You apply on micro1's site: create a micro1 profile, upload your CV and complete "
               "the steps the listing asks for, which usually include a short interview. micro1 "
               "decides who is selected, and pay is agreed with micro1."),
}


def load_platforms():
    with open(PLATFORMS_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_ledger():
    try:
        with open(LEDGER_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_ledger(ledger):
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=1, sort_keys=True)
        f.write("\n")


# ---------------------------------------------------------------------------
# Mercor
# ---------------------------------------------------------------------------

def fetch_mercor():
    req = urllib.request.Request(MERCOR_API, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as res:
        data = json.loads(res.read().decode("utf-8", errors="replace"))
    return data.get("listings") or []


def _countries(v):
    if isinstance(v, list):
        return [str(x).upper() for x in v if x]
    return []


def open_to_india(x):
    """True when the listing accepts applicants in India.

    An explicit country list must include IND. With no list, the location text
    decides: "Remote", "Worldwide", "open worldwide" or "India" pass; anything
    naming other countries ("Remote (US)", "UK, Germany...") does not.
    """
    elig = _countries(x.get("eligibleLocation"))
    if elig:
        return "IND" in elig
    loc = (x.get("location") or "").strip().lower()
    if re.search(r"\b(india|worldwide|global|anywhere|open worldwide)\b", loc):
        return True
    return loc in ("", "remote", "fully remote", "remote only")


def is_live(x):
    return (x.get("status") == "active" and not x.get("isPrivate")
            and not x.get("disableApplications") and not x.get("deletedAt")
            and x.get("listingId") and x.get("title"))


def pay_text(x):
    return fmt_pay(x.get("rateMin"), x.get("rateMax"), x.get("payRateFrequency"))


def _num(v):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def fmt_pay(lo, hi, frequency):
    lo, hi = _num(lo), _num(hi)
    unit = {"hourly": "hour", "per-task": "task", "weekly": "week",
            "monthly": "month", "yearly": "year"}.get(frequency or "", "")
    if not lo and not hi:
        return ""
    def fmt(n):
        return f"${n:,.0f}" if float(n).is_integer() else f"${n:,.2f}"
    rng = fmt(lo or hi) if (not hi or lo == hi or not lo) else f"{fmt(lo)}–{fmt(hi)}"
    return f"{rng} per {unit} (USD)" if unit else f"{rng} (USD)"


def apply_url(listing_id):
    """Plain Mercor job link. No referral code (Arun, 10 Dec 2026)."""
    return f"https://work.mercor.com/jobs/{listing_id}"


def md_to_html(md, limit=7000):
    """Mercor descriptions are markdown. Enough of it, safely escaped."""
    md = (md or "").replace("\r", "")[:limit]
    out, lst = [], None

    def inline(s):
        s = html.escape(s.strip())
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)            # links -> text
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        return s

    def close():
        nonlocal lst
        if lst:
            out.append(f"</{lst}>")
            lst = None

    for line in md.split("\n"):
        t = line.strip()
        if not t:
            close()
            continue
        head = re.match(r"^#{1,6}\s+(.*)$", t)
        bullet = re.match(r"^[-*•]\s+(.*)$", t)
        number = re.match(r"^\d+[.)]\s+(.*)$", t)
        if head:
            close()
            out.append("<h3>" + inline(head.group(1)) + "</h3>")
        elif bullet or number:
            kind = "ul" if bullet else "ol"
            if lst != kind:
                close()
                out.append(f"<{kind}>")
                lst = kind
            out.append("<li>" + inline((bullet or number).group(1)) + "</li>")
        else:
            close()
            out.append(f"<p>{inline(t)}</p>")
    close()
    return "\n".join(out)


def to_job(x):
    """A Mercor listing in the shape the page builders use."""
    elig = _countries(x.get("eligibleLocation"))
    if elig and len(elig) > 1:
        open_to = f"India and {len(elig) - 1} other countries"
    elif elig:
        open_to = "India"
    else:
        open_to = "Worldwide (India included)"
    commitment = (x.get("commitment") or "").replace("-", " ")
    hours = x.get("hoursPerWeek")
    domain = x.get("listingDomain") or ""
    return {
        "id": x["listingId"],
        "ext": x["listingId"],
        "src": "mercor",
        "platform": "Mercor",
        "title": re.sub(r"\s+", " ", x["title"]).strip(),
        "pay": pay_text(x),
        "rate_min": _num(x.get("rateMin")), "rate_max": _num(x.get("rateMax")),
        "frequency": x.get("payRateFrequency") or "",
        "commitment": commitment,
        "hours": f"About {hours} hours a week" if hours else "",
        "openings": "",
        "open_to": open_to,
        "domain": domain,
        "tech": domain in TECH_DOMAINS,
        "posted": (x.get("postedAt") or x.get("createdAt") or "")[:10],
        "client": x.get("companyName") if x.get("companyBrandVisible") else "",
        "description_html": md_to_html(x.get("description") or ""),
        "apply_url": apply_url(x["listingId"]),
        "referral": False,
        "india_explicit": "IND" in elig,
        "referral_amount": x.get("referralAmount") or 0,
    }


def rank(j):
    d = j["domain"]
    return (0 if j["india_explicit"] else 1,
            DOMAIN_ORDER.index(d) if d in DOMAIN_ORDER else len(DOMAIN_ORDER),
            -float(j["referral_amount"] or 0),
            "" if not j["posted"] else "".join(chr(255 - ord(c)) for c in j["posted"]))


# ---------------------------------------------------------------------------
# micro1
# ---------------------------------------------------------------------------

def _get(url, accept="application/json", timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        # Say who refused (a firewall page and the API answer differently).
        hint = " ".join(f"{k}={e.headers.get(k)}" for k in ("server", "cf-ray", "x-amzn-waf-action",
                                                           "x-cache", "via") if e.headers.get(k))
        snippet = re.sub(r"\s+", " ", e.read()[:300].decode("utf-8", "replace"))
        raise urllib.error.URLError(f"HTTP {e.code} from {urllib.parse.urlparse(url).netloc} "
                                    f"[{hint}] {snippet[:200]}") from None


def fetch_micro1(code):
    """Every open role on micro1's referral page (about 350, 100 a page)."""
    rows, page, total = [], 1, None
    while page <= 10:
        data = json.loads(_get(MICRO1_API.format(code=urllib.parse.quote(code), page=page)))
        batch = data.get("data") or []
        total = int(data.get("total") or 0)
        rows.extend(batch)
        if not batch or len(rows) >= total:
            break
        page += 1
    if total and len(rows) < total * 0.9:
        raise RuntimeError(f"micro1 list incomplete: {len(rows)} of {total}")
    return rows


# Countries and regions. Case-sensitive, so "US" is a country and "us" is not.
_GEO = (r"US|USA|U\.S\.A?\.?|United States|American|Canada|Canadian|UK|U\.K\.|United Kingdom|"
        r"Britain|British|England|Europe|European|EU|EEA|LATAM|Latin America|Brazil|Mexico|Spain|"
        r"France|Germany|Italy|Japan|Korea|China|Taiwan|Hong Kong|Philippines|Australia|"
        r"New Zealand|Belgium|Switzerland|Netherlands|Poland|Nigeria|Kenya|South Africa|Singapore|"
        r"Israel|Turkey|Argentina|Colombia|Chile|Peru|Portugal|Ireland|Sweden|Norway|Denmark|"
        r"Finland|Vietnam|Indonesia|Thailand|Malaysia|Pakistan|Bangladesh|Egypt|Saudi Arabia|UAE|"
        r"Dubai|Africa|APAC|EMEA|North America|South America|San Francisco|New York")
GEO_RE = re.compile(rf"(?<![\w.])(?:{_GEO})(?![\w])")
GLOBAL_RE = re.compile(r"\b(?:global|globally|worldwide|anywhere|international|india)\b", re.I)
TITLE_BLOCK_RE = re.compile(r"\b(?:Veterans?|Military)\b", re.I)
_USX = r"(?:the )?(?:US|U\.S\.A?\.?|USA|United States)"
BODY_BLOCK_RE = re.compile(
    rf"(?:(?<![\w.])(?:{_GEO})[- ]based\b"                                   # US-based, EU-based
    rf"|\b(?i:based|located|resid\w*|living)\s+in\s+(?:the\s+)?(?:{_GEO})(?![\w])"  # based in the US
    rf"|(?<![\w.])(?:US|U\.S\.|USA)[- ]only\b"                               # US only
    rf"|\b(?i:only)\s+(?:open\s+to\s+|for\s+)?(?:candidates|applicants|residents|people|"
    rf"professionals|experts)?\s*(?:in|from)\s+{_USX}\b"
    rf"|(?<![\w.])(?:US|U\.S\.|USA)\s+(?i:citizens?|citizenship|persons?|residents?|military|"
    rf"veterans?|armed forces|government|work authori[sz]ation)\b"
    rf"|\b(?i:citizens?\s+of)\s+{_USX}\b"
    rf"|\b(?i:authori[sz]ed\s+to\s+work)\s+in\s+{_USX}\b"
    rf"|\bin\s+the\s+United\s+States\b"
    rf"|\b(?i:security\s+clearance)\b"
    rf"|\b(?i:hybrid|on-?site|in-person)\s+(?i:role|position|work|schedule|arrangement|presence)\b)"
)


def micro1_title_ok(title):
    return not (GEO_RE.search(title) or TITLE_BLOCK_RE.search(title))


class _Clean(HTMLParser):
    """Keeps paragraphs, lists, headings and bold/italic; drops links, styles and scripts."""
    TAGS = {"p": "p", "div": "p", "br": "br", "strong": "strong", "b": "strong", "em": "em",
            "i": "em", "ul": "ul", "ol": "ol", "li": "li", "h1": "h3", "h2": "h3", "h3": "h3",
            "h4": "h3", "h5": "h3", "h6": "h3", "blockquote": "blockquote"}
    DROP = {"script", "style", "iframe", "noscript", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.DROP:
            self.skip += 1
        elif not self.skip and tag in self.TAGS:
            t = self.TAGS[tag]
            self.out.append("<br>" if t == "br" else f"<{t}>")

    def handle_startendtag(self, tag, attrs):
        if not self.skip and tag == "br":
            self.out.append("<br>")

    def handle_endtag(self, tag):
        if tag in self.DROP:
            self.skip = max(0, self.skip - 1)
        elif not self.skip and tag in self.TAGS and self.TAGS[tag] != "br":
            self.out.append(f"</{self.TAGS[tag]}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))


def clean_html(raw, limit=9000):
    p = _Clean()
    p.feed(raw or "")
    p.close()
    s = "".join(p.out)
    s = re.sub(r"<(p|strong|em|li|h3)>(?:\s|<br>)*</\1>", "", s)
    s = re.sub(r"(?:<br>\s*){2,}", "<br>", s).strip()
    if len(s) > limit:
        # Cut after the last whole block that leaves every list closed.
        cut = 0
        for m in re.finditer(r"</p>|</ul>|</ol>|</h3>|</blockquote>", s):
            if m.end() > limit:
                break
            head = s[:m.end()]
            if head.count("<ul>") == head.count("</ul>") and head.count("<ol>") == head.count("</ol>"):
                cut = m.end()
        s = s[:cut] if cut else ""
    return s


def html_text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


_PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


def micro1_page(job_id):
    """(record, description HTML) from the job's own page.

    The page is a Next.js server render: the job record and the description
    travel in the self.__next_f.push(...) chunks, the description as a text row
    ("1e:T<hex byte length>,<html>") that the record points to as "$1e".
    """
    page = _get(MICRO1_POST.format(id=urllib.parse.quote(job_id)), accept="text/html")
    parts = []
    for m in _PUSH_RE.finditer(page):
        try:
            parts.append(json.loads(m.group(1)))
        except ValueError:
            pass
    stream = "".join(parts)
    rec = {}
    m = re.search(r'"data"\s*:\s*(?=\{\s*"client_job_id")', stream)
    if m:
        try:
            rec, _ = json.JSONDecoder().raw_decode(stream, m.end())
        except ValueError:
            rec = {}
    desc = rec.get("job_description") or ""
    if isinstance(desc, str) and re.fullmatch(r"\$[0-9a-z]+", desc):
        ref = desc[1:].encode()
        data = stream.encode("utf-8")
        k = data.find(b"\n" + ref + b":T")
        desc = ""
        if k >= 0:
            start = k + 1 + len(ref) + 2
            comma = data.find(b",", start)
            try:
                n = int(data[start:comma], 16)
                desc = data[comma + 1:comma + 1 + n].decode("utf-8", errors="replace")
            except ValueError:
                desc = ""
    return rec, (desc if isinstance(desc, str) else "")


def micro1_location(text):
    m = re.search(r"\bLocation\s*:\s*(.{0,90})", text)
    if not m:
        return ""
    loc = m.group(1)
    # The line ends where the next "Label:" or sentence starts.
    loc = re.split(r"\s(?=[A-Z][A-Za-z/&' ]{1,30}:)|(?<=[a-z)])\.\s|\s(?=micro1\b)|"
                   r"\s(?:Opportunity|Commitment|Employment|Engagement|Compensation|About|Overview|"
                   r"Role|Duration|Work Arrangement|You’ll|You'll)\b", loc)[0]
    return loc.strip(" .;,-–—")


def micro1_eligible(x, rec, desc_html):
    """(ok, reason). Open to people in India: remote, no country named or required."""
    title = re.sub(r"\s+", " ", x.get("job_name") or "").strip()
    if not micro1_title_ok(title):
        return False, "title names a country or US service"
    if str(rec.get("job_status") or "open").lower() != "open":
        return False, "not open"
    ltype = str(rec.get("location_type") or x.get("location_type") or "").lower()
    if ltype and ltype != "remote":
        return False, f"location type {ltype}"
    lname = (rec.get("location_name") or "").strip()
    if lname and (GEO_RE.search(lname) or not (GLOBAL_RE.search(lname) or "remote" in lname.lower())):
        return False, f"location {lname}"
    text = html_text(desc_html)
    if len(text) < 200:
        return False, "no description"
    loc = micro1_location(text)
    if loc:
        if GEO_RE.search(loc):
            return False, f"location {loc}"
        if not (GLOBAL_RE.search(loc) or re.match(r"(?i)(?:fully\s+|100%\s+)?remote\b", loc)):
            return False, f"location {loc}"
    hit = BODY_BLOCK_RE.search(text)
    if hit:
        return False, f"description: '{hit.group(0)}'"
    return True, loc or "remote"


def micro1_hourly(x):
    v = x.get("ideal_hourly_rate")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            v = None
    if isinstance(v, dict):
        return _num(v.get("min")), _num(v.get("max"))
    return None, None


def micro1_apply_url(x, code):
    url = x.get("apply_url") or ""
    if url.startswith("https://jobs.micro1.ai/") and f"referralCode={code}" in url:
        return url
    return (MICRO1_POST.format(id=x["job_id"]) + f"?referralCode={code}"
            "&utm_source=referral&utm_medium=share&utm_campaign=job_referral")


def micro1_rank(x):
    d = MICRO1_DOMAINS.get(x.get("domain_slug") or "", "")
    return (DOMAIN_ORDER.index(d) if d in DOMAIN_ORDER else len(DOMAIN_ORDER),
            -(_num(x.get("referral_reward_amount")) or 0),
            "".join(chr(255 - ord(c)) for c in (x.get("date_posted") or "")))


def micro1_job(x, rec, desc_html, code):
    lo, hi = micro1_hourly(x)
    commitment = str(x.get("engagement_type") or rec.get("engagement_type") or "").replace("-", " ")
    openings = x.get("no_of_openings") or rec.get("no_of_openings") or 0
    domain = MICRO1_DOMAINS.get(x.get("domain_slug") or "", "")
    return {
        "id": MICRO1_PREFIX + x["job_id"],
        "ext": x["job_id"],
        "src": "micro1",
        "platform": "micro1",
        "title": re.sub(r"\s+", " ", x.get("job_name") or "").strip(),
        "pay": fmt_pay(lo, hi, "hourly"),
        "rate_min": lo, "rate_max": hi,
        "frequency": "hourly" if (lo or hi) else "",
        "commitment": commitment if commitment in ("full time", "part time") else "",
        "hours": "",
        "openings": str(openings) if isinstance(openings, int) and openings > 1 else "",
        "open_to": "Worldwide (India included)",
        "domain": domain,
        "tech": domain in TECH_DOMAINS,
        "posted": (x.get("date_posted") or rec.get("create_datetime") or "")[:10],
        "client": "",
        "description_html": desc_html,
        "apply_url": micro1_apply_url(x, code),
        "india_explicit": False,
        "referral_amount": _num(x.get("referral_reward_amount")) or 0,
    }


def micro1_candidates(rows, ledger, code, want, budget=MICRO1_PAGE_BUDGET):
    """Up to `want` new, eligible micro1 roles, best first; reads at most `budget` pages."""
    out, read, skipped = [], 0, {}
    for x in sorted(rows, key=micro1_rank):
        if len(out) >= want or read >= budget:
            break
        if MICRO1_PREFIX + x["job_id"] in ledger or not micro1_title_ok(x.get("job_name") or ""):
            continue
        read += 1
        try:
            rec, desc = micro1_page(x["job_id"])
        except (urllib.error.URLError, OSError, ValueError) as e:
            skipped["page not read"] = skipped.get("page not read", 0) + 1
            log(f"  micro1 page not read for {x.get('job_name')}: {e}")
            continue
        desc_html = clean_html(desc)
        ok, why = micro1_eligible(x, rec, desc_html)
        if not ok:
            key = why.split(":")[0] if why.startswith("description") else why.split(" ")[0]
            skipped[key] = skipped.get(key, 0) + 1
            log(f"  micro1 skip: {x.get('job_name', '')[:55]:55} {why[:70]}")
            continue
        out.append(micro1_job(x, rec, desc_html, code))
    log(f"micro1: read {read} job pages, {len(out)} open to India; skipped {skipped or 'none'}.")
    return out


# ---------------------------------------------------------------------------
# Alignerr (added 22 Nov 2026)
# ---------------------------------------------------------------------------
# alignerr.com/jobs is a public page (robots.txt allows it) whose __NEXT_DATA__
# carries the first 60 roles; the sitemap lists every role page. Each role page
# carries the full description. Arun's referral link has the form
# app.alignerr.com/signin?referral-code=...&program=...&referralJobId=<role id>,
# and role ids are the same ids as the public pages, so every Apply button is
# his referral link for that exact role.
def _next_data(page_html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page_html, re.S)
    return json.loads(m.group(1)) if m else {}


def fetch_alignerr():
    """{role id: summary} for every open Alignerr role (list page + sitemap)."""
    rows = {}
    data = _next_data(_get(ALIGNERR_JOBS, accept="text/html"))
    for x in (data.get("props", {}).get("pageProps", {}).get("initialJobs") or []):
        if x.get("id"):
            rows[x["id"]] = x
    try:
        sm = _get(ALIGNERR_SITEMAP, accept="application/xml")
        for jid in re.findall(r"alignerr\.com/jobs/([0-9a-f-]{36})", sm):
            rows.setdefault(jid, {"id": jid})
    except (urllib.error.URLError, OSError) as e:
        log(f"Alignerr sitemap not read ({e}); using the first {len(rows)} roles only.")
    if not rows:
        raise ValueError("Alignerr list empty")
    return rows


def alignerr_referral_url(job_id, p):
    return ("https://app.alignerr.com/signin?" + urllib.parse.urlencode(
        {"referral-code": p["referral_code"], "program": p["program"], "referralJobId": job_id}))


def alignerr_job(summary, p):
    jid = summary["id"]
    page = _next_data(_get(f"{ALIGNERR_JOBS}/{jid}", accept="text/html"))
    job = (page.get("props", {}).get("pageProps", {}) or {}).get("job") or {}
    title = re.sub(r"\s+", " ", job.get("name") or summary.get("title") or "").strip()
    if not title:
        raise ValueError("no title")
    long_md = job.get("longDescription") or ""
    loc = re.search(r"\*\*Location:\*\*\s*([^\n]+)", long_md)
    pay = summary.get("pay") or (re.search(r"\$\s?\d[\d,.]*\s*[-\u2013]\s*\$?\d[\d,.]*\s*/\s*h(?:ou)?r", long_md) or [""])[0]
    cat = summary.get("category") or summary.get("originalCategory") or ""
    tech = bool(re.search(r"\b(software|coding|code|engineer|developer|programm|data scien|machine learning|cyber)", 
                          f"{title} {cat}", re.I))
    return {
        "id": ALIGNERR_PREFIX + jid, "ext": jid, "src": "alignerr", "platform": "Alignerr",
        "title": title, "pay": pay, "rate_min": None, "rate_max": None, "frequency": "hourly" if pay else "",
        "commitment": "", "hours": "", "openings": "",
        "open_to": re.sub(r"\s+", " ", loc.group(1)).strip()[:160] if loc else (summary.get("location") or "Remote"),
        "domain": cat.title() if cat.isupper() else cat, "tech": tech,
        "posted": (job.get("createdAt") or "")[:10], "client": "",
        "description_html": md_to_html(re.sub(r"^# .*\n", "", long_md) or job.get("shortDescription") or ""),
        "apply_url": alignerr_referral_url(jid, p),
        "india_explicit": "india" in long_md.lower(), "referral_amount": 0,
    }


def alignerr_candidates(rows, ledger, p, want, budget=ALIGNERR_PAGE_BUDGET):
    out, read = [], 0

    def score(item):
        x = item[1]
        text = f"{x.get('title', '')} {x.get('category', '')} {x.get('originalCategory', '')}"
        tech = bool(re.search(r"(?i)software|coding|code|engineer|develop|data|math|physics|chem|finance|cyber", text))
        top = max([float(n) for n in re.findall(r"\d+(?:\.\d+)?", x.get("pay") or "")] or [0])
        return (0 if tech else 1, -top)
    # Alignerr posts the same role several times (one per region or language),
    # all with the same title. One page per title is enough.
    seen = {(v.get("title") or "").strip().lower() for k, v in ledger.items()
            if k.startswith(ALIGNERR_PREFIX) and v.get("status") == "live"}
    for jid, summary in sorted(rows.items(), key=score):
        if len(out) >= want or read >= budget:
            break
        if ALIGNERR_PREFIX + jid in ledger or (summary.get("title") or "").strip().lower() in seen:
            continue
        read += 1
        try:
            j = alignerr_job(summary, p)
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"  Alignerr page not read for {jid}: {e}")
            continue
        if j["title"].strip().lower() in seen:
            continue
        seen.add(j["title"].strip().lower())
        out.append(j)
    log(f"Alignerr: read {read} role pages, {len(out)} ready to publish.")
    return out


# ---------------------------------------------------------------------------
# Terac (added 11 Dec 2026, Arun: "add this referral link ... after adding their jobs")
# ---------------------------------------------------------------------------
# terac.com/opportunities is a public page (robots.txt allows it) that links every
# open opportunity as /opportunities/<id>; each opportunity page carries a
# schema.org JobPosting block with the title, full description, pay and dates.
# Arun's Terac link is his general referral link (terac.com/refer/<code>), not one
# per opportunity: Terac credits his referral for work on any opportunity that
# takes referrals, so every Apply button is that link and the page tells the
# reader to find the opportunity by its title after signing up.
#
# Kept: paid work for professionals (AI training tasks, evaluations, paid expert
# interviews). Left out: consumer and patient studies (homeowners, shoppers,
# smartphone users, people with a health condition), pre-contacted panels, and
# anything paying under $15 an hour or $20 a task.
TERAC_SKIP = re.compile(
    r"(?i)\b(consumers?|shoppers?|homeowners?|patients?|pre-contacted|smartphones?|usu[aá]rios|"
    r"parents?|enthusiasts?|retail investors?|everyday|participants?|health patients?|"
    r"small business owners?|brazil(?:ian)?)\b")
TERAC_COUNTRY = {  # case-sensitive, so the word "us" is not read as the US
    "United States": re.compile(r"\b(?:US|U\.S\.|USA|United States|NYC|New York)\b"),
    "United Kingdom": re.compile(r"\b(?:UK|U\.K\.|United Kingdom)\b"),
    "Canada": re.compile(r"\bCanad(?:a|ian)\b"),
    "Brazil": re.compile(r"\bBrazil(?:ian)?\b"),
    "Australia": re.compile(r"\bAustralia(?:n)?\b"),
    "India": re.compile(r"\bIndia\b"),
}


def fetch_terac():
    """{opportunity id: {}} for every opportunity linked from the public list page."""
    body = _get(TERAC_LIST, accept="text/html")
    ids = list(dict.fromkeys(re.findall(r'href="/opportunities/([A-Za-z0-9_-]{10,32})"', body)))
    if not ids:
        raise ValueError("Terac list empty")
    return {i: {"id": i} for i in ids}


def _terac_posting(page_html):
    for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page_html, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        for x in (d if isinstance(d, list) else d.get("@graph") or [d]):
            if isinstance(x, dict) and x.get("@type") == "JobPosting":
                return x
    return {}


def _terac_pay(posting, text):
    """("$70/hr", 70.0, "hourly") from the JobPosting, else from the page's "Earn $..." line."""
    sal = posting.get("baseSalary") or {}
    val = sal.get("value") if isinstance(sal, dict) else None
    amount, unit = None, ""
    if isinstance(val, dict):
        amount = _num(val.get("value") or val.get("maxValue") or val.get("minValue"))
        unit = (val.get("unitText") or "").upper()
    elif val is not None:
        amount = _num(val)
    m = re.search(r"Earn \$\s?([\d,]+(?:\.\d+)?)\s*(?:/|per\s+)?\s*(hour|hr|task|session|interview)?", text, re.I)
    if amount is None and m:
        amount = _num(m.group(1).replace(",", ""))
    word = (m.group(2) or "").lower() if m else ""
    if unit == "HOUR" or word in ("hour", "hr") or re.search(r"(?i)\bper hour\b|/hr\b", text[:600]):
        freq = "hourly"
    elif word == "task" or re.search(r"(?i)\bper task\b", text[:600]):
        freq = "per task"
    else:
        freq = "one-time"
    if amount is None:
        return "", None, ""
    amt = f"${amount:,.0f}" if float(amount).is_integer() else f"${amount:,.2f}"
    return {"hourly": f"{amt} an hour", "per task": f"{amt} per task",
            "one-time": f"{amt}, paid once"}[freq], float(amount), freq


def terac_job(oid, p):
    """A Terac opportunity in the page builders' shape, or None when it is left out."""
    page = _get(f"{TERAC_LIST}/{oid}", accept="text/html")
    post = _terac_posting(page)
    title = re.sub(r"\s+", " ", html.unescape(post.get("title") or "")).strip()
    if not title:
        raise ValueError("no JobPosting title")
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
    pay, amount, freq = _terac_pay(post, text)
    desc = post.get("description") or ""
    if TERAC_SKIP.search(title):
        return None
    if amount is None or (freq == "hourly" and amount < 15) or (freq != "hourly" and amount < 20):
        return None
    blob = f"{title} {html_text(desc)}"
    where = [name for name, rx in TERAC_COUNTRY.items() if rx.search(blob)]
    open_to = (f"{', '.join(where)}, as the listing says; Terac checks eligibility when you apply" if where
               else "Not stated; Terac checks eligibility when you apply")
    tech = bool(re.search(r"(?i)software|engineer|developer|data|machine learning|\bAI\b|cyber|"
                          r"architect|product manager|computational", title))
    return {
        "id": TERAC_PREFIX + oid, "ext": oid, "src": "terac", "platform": "Terac",
        "title": title, "pay": pay, "rate_min": amount if freq == "hourly" else None,
        "rate_max": amount if freq == "hourly" else None, "frequency": freq,
        "commitment": "", "hours": "", "openings": "", "open_to": open_to,
        "location_meta": "Remote (" + ("/".join(where[:3]) if where else "check eligibility on Terac") + ")",
        "domain": "", "tech": tech, "posted": (post.get("datePosted") or "")[:10], "client": "",
        "description_html": clean_html(desc) if desc else "",
        "apply_url": p["url"], "india_explicit": "india" in desc.lower(), "referral_amount": 0,
    }


def terac_candidates(rows, ledger, p, want, budget=TERAC_PAGE_BUDGET):
    out, read, skipped = [], 0, 0
    for oid in rows:
        if len(out) >= want or read >= budget:
            break
        if TERAC_PREFIX + oid in ledger:
            continue
        read += 1
        try:
            j = terac_job(oid, p)
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"  Terac page not read for {oid}: {e}")
            continue
        if j is None:
            skipped += 1
            # Remember it so the page is not read again every run.
            ledger[TERAC_PREFIX + oid] = {"title": "", "src": "terac", "status": "skipped",
                                          "published": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
            continue
        out.append(j)
    out.sort(key=lambda j: (not j["tech"], -(j["rate_min"] or 0)))
    log(f"Terac: read {read} opportunity pages, {len(out)} ready to publish, {skipped} left out.")
    return out


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------

BOX = ("margin:18px 0;padding:14px 16px;border:1px solid #e2e8f0;border-radius:10px;"
       "background:#f8fafc;font-size:14px;line-height:1.55;color:#334155")
BTN = ("display:inline-block;background:#166534;color:#ffffff;text-decoration:none;"
       "font-weight:700;padding:13px 22px;border-radius:8px;font-size:16px")


def fetch_employer(board):
    """Open roles on one employer's public board, via the same readers ats_scraper uses."""
    import ats_scraper
    fetch = {"ashby": ats_scraper._fetch_ashby, "greenhouse": ats_scraper._fetch_greenhouse,
             "lever": ats_scraper._fetch_lever}[board["ats"]]
    rows = fetch(board["token"])
    if rows is None:
        raise ValueError(f"{board['name']} board not read")
    return rows


def employer_job(board, row):
    """An employer role in the page builders' shape, or None if an India-based applicant can't take it."""
    title = re.sub(r"\s+", " ", row.get("title") or "").strip()
    url = row.get("apply_url") or ""
    if not title or not url:
        return None
    loc = (row.get("location") or "").strip()
    remote = row.get("work_mode") == "Remote" or "remote" in loc.lower()
    if not remote or re.search(r"(?i)hybrid|on-?site|in-office", loc):
        return None
    if board.get("india_via_main") and "india" in loc.lower():
        return None
    # Any country (Arun, 23 Nov 2026: "Include US/UK roles also"); the page and
    # the listing's location say where the role is open.
    desc = row.get("description") or ""
    desc_html = clean_html(desc) if "<" in desc else md_to_html(desc)
    key = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"{EMPLOYER_PREFIX}{board['key']}:{key}",
        # on_site() searches the site for "ext"; a full URL matches almost every page
        # (WordPress splits it into words), so use the board's own job id.
        "ext": ([x for x in urllib.parse.urlparse(url).path.split("/") if x and x not in ("application", "apply")]
                or [url])[-1], "src": EMPLOYER_PREFIX + board["key"],
        "platform": board["name"], "employer": True,
        "title": title, "pay": row.get("salary") or "", "rate_min": None, "rate_max": None, "frequency": "",
        "commitment": "", "hours": "", "openings": "",
        "open_to": loc if loc and loc.lower() != "remote" else "Worldwide",
        "location_meta": f"Remote ({loc})" if loc and "remote" not in loc.lower() else (loc or "Remote"),
        "domain": "", "tech": True, "posted": (row.get("posted_date") or "")[:10], "client": "",
        "description_html": desc_html, "apply_url": url, "india_explicit": "india" in loc.lower(),
        "referral_amount": 0,
    }


def disclosure(platform="Mercor"):
    return (f'<p style="{BOX}"><strong>Referral disclosure:</strong> the Apply button uses '
            f"TechJobs360's {platform} referral link. If you are hired through it, TechJobs360 "
            f"may receive a referral bonus from {platform}. You apply on {platform}'s own site, "
            "in the same way as applying there directly.</p>")


def job_body(j, platforms=None):
    p = j["platform"]
    emp = bool(j.get("employer"))
    facts = [("Pay", j["pay"] or f"Shown on {p}"),
             ("Type", "Remote" if emp else "Contract" + (f", {j['commitment']}" if j["commitment"] else "") + ", remote"),
             ("Open to", j["open_to"]),
             ("Hours", j["hours"]),
             ("Openings", j.get("openings") or ""),
             ("Field", j["domain"]),
             (f"Posted on {p}", j["posted"])]
    rows = "".join(f"<li><strong>{html.escape(k)}:</strong> {html.escape(v)}</li>" for k, v in facts if v)
    client = (f"<p>{p} runs this role for {html.escape(j['client'])}.</p>" if j["client"] else "")
    referral = not emp and j.get("referral", True)
    rel = "sponsored nofollow noopener" if referral else "nofollow noopener"
    apply_btn = (f'<p style="margin:22px 0"><a href="{html.escape(j["apply_url"])}" target="_blank" '
                 f'rel="{rel}" style="{BTN}">Apply on {p} &rarr;</a></p>')
    more = (f'<p>Browse more paid AI training roles in <a href="{WP_URL}/category/{CATEGORY_SLUG}/">'
            f'Worldwide Remote Jobs</a>, or see <a href="{WP_URL}/{HUB_SLUG}/">all the platforms we list</a>.')
    others = [o for o in (platforms or []) if o.get("key") != j["src"] and o.get("url")
              and o.get("referral", True)]
    if others:
        links = [f'<a href="{html.escape(o["url"])}" target="_blank" rel="sponsored nofollow noopener">'
                 f'{html.escape(o["name"])}</a>' for o in others]
        names = links[0] if len(links) == 1 else ", ".join(links[:-1]) + " and " + links[-1]
        more += (f" Not the right fit? {names} {'also has' if len(links) == 1 else 'also have'} "
                 f"paid remote AI work for professionals ({'a referral link' if len(links) == 1 else 'referral links'}).")
    more += "</p>"
    return "\n".join([
        '<div class="tj360-ai-job google-anno-skip" data-google-anno-skip="true"'
        + (f' data-listing="{html.escape(j["ext"])}">' if j["src"] == "terac" else ">"),
        disclosure(p) if referral else "",
        f"<ul>{rows}</ul>",
        client,
        "<h2>About the role</h2>",
        j["description_html"] or f"<p>The full role description is on the {p} listing.</p>",
        "<h2>How applying works</h2>",
        (f"<p>You apply directly on {html.escape(p)}'s own careers page. {html.escape(p)} reviews "
         "applications and decides who is hired; TechJobs360 is not part of the process.</p>")
        if emp else f"<p>{APPLY_STEPS.get(p, APPLY_STEPS['Mercor'].replace('Mercor', p))}</p>",
        apply_btn,
        more,
        "</div>",
    ])


def job_schema(j):
    posted = j["posted"] or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": j["title"],
        "description": j["description_html"] or html.escape(j["title"]),
        "datePosted": posted,
        "validThrough": (datetime.strptime(posted, "%Y-%m-%d") + timedelta(days=45)).strftime("%Y-%m-%dT23:59:59Z"),
        "employmentType": ["CONTRACTOR"] + (["PART_TIME"] if "part" in j["commitment"] else []),
        "hiringOrganization": {"@type": "Organization", "name": j["platform"],
                               "sameAs": PLATFORM_SITES.get(j["platform"], WP_URL)},
        "jobLocationType": "TELECOMMUTE",
        "applicantLocationRequirements": {"@type": "Country", "name": "India"},
        "directApply": False,
        "identifier": {"@type": "PropertyValue", "name": j["platform"], "value": j["ext"]},
    }
    if j["frequency"] == "hourly" and (j["rate_min"] or j["rate_max"]):
        data["baseSalary"] = {
            "@type": "MonetaryAmount", "currency": "USD",
            "value": {"@type": "QuantitativeValue",
                      "minValue": j["rate_min"] or j["rate_max"],
                      "maxValue": j["rate_max"] or j["rate_min"], "unitText": "HOUR"},
        }
    # "</" inside a script block would end it early.
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")


def hub_page(platforms, count):
    cards = []
    for p in platforms:
        if not p.get("referral", True):
            continue
        cards.append(
            f'<div style="{BOX}"><h2 style="margin:0 0 6px">{html.escape(p["name"])}</h2>'
            f'<p style="margin:0 0 12px">{html.escape(p["blurb"])}</p>'
            f'<a href="{html.escape(p["url"])}" target="_blank" rel="sponsored nofollow noopener" '
            f'style="{BTN}">Join {html.escape(p["name"])} &rarr;</a></div>')
    return "\n".join([
        "<p>Remote contract work for AI labs, paid in US dollars and open worldwide, India included. "
        "Companies building AI models pay professionals to check, grade and write training data "
        "in their own field: software, data, engineering, finance, medicine, law, languages and more.</p>",
        f'<p><a href="{WP_URL}/job-category/{CATEGORY_SLUG}/">See all {count} open Worldwide Remote Jobs &rarr;</a></p>',
        (f'<p style="{BOX}"><strong>Referral disclosure:</strong> the Join buttons below, and Apply '
         "buttons on job pages that carry a referral notice, are TechJobs360 referral links. If you are hired through one, "
         "TechJobs360 may receive a referral bonus from that platform. You sign up on the platform's own "
         "site, in the same way as signing up there directly.</p>"),
        *cards,
        "<h2>Before you apply</h2>",
        "<ul><li>Use your real name and real experience. These platforms verify identity and test your "
        "skills, and a false profile gets removed.</li>"
        "<li>No genuine platform charges you to apply or to get work. Do not pay anyone who asks.</li>"
        "<li>Pay, hours and selection are decided by the platform, not by TechJobs360.</li>"
        "<li>Income from these platforms is taxable in India.</li></ul>",
    ])


# ---------------------------------------------------------------------------
# WordPress
# ---------------------------------------------------------------------------

def _ensure_term(route, name, slug):
    """Term id for slug; renames the first-named term in place, else creates it."""
    want = {"name": name, "slug": slug, "description": CATEGORY_DESC}
    found = _req("GET", f"/wp/v2/{route}?slug={slug}") or []
    if found:
        t = found[0]
        if t.get("name") != name or (t.get("description") or "") != CATEGORY_DESC:
            _req("POST", f"/wp/v2/{route}/{t['id']}", want)
        return t["id"]
    old = _req("GET", f"/wp/v2/{route}?slug={OLD_CATEGORY_SLUG}") or []
    if old:
        _req("POST", f"/wp/v2/{route}/{old[0]['id']}", want)
        log(f"Renamed {route} '{OLD_CATEGORY_SLUG}' -> '{slug}' ({old[0]['id']}).")
        return old[0]["id"]
    made = _req("POST", f"/wp/v2/{route}", want)
    log(f"Created {route} '{slug}' ({made['id']}).")
    return made["id"]


def ensure_post_category():
    return _ensure_term("categories", CATEGORY_NAME, CATEGORY_SLUG)


def ensure_job_category():
    return _ensure_term(TAX_CATEGORY, CATEGORY_NAME, CATEGORY_SLUG)


def ensure_menu_link(cat_id, apply):
    """Header menu: put Worldwide Remote Jobs under Remote Jobs, next to Remote Tech Jobs.

    Adds items only; never deletes or reorders anything already in the menu.
    """
    items = _get_all("/wp/v2/menu-items?_fields=id,title,parent,menus,object,object_id,type")
    parent = next((i for i in items if i.get("type") == "taxonomy" and i.get("object") == "category"
                   and i.get("object_id") == REMOTE_TECH_CATEGORY and not i.get("parent")), None)
    if not parent:
        log("Menu: no top-level Remote Jobs item found; leaving the menu alone.")
        return
    kids = [i for i in items if i.get("parent") == parent["id"]]
    want = [("Remote Tech Jobs (India)", REMOTE_TECH_CATEGORY), (CATEGORY_NAME, cat_id)]
    for order, (title, object_id) in enumerate(want, start=1):
        if any(k.get("object_id") == object_id for k in kids):
            continue
        if not apply:
            log(f"[DRY] menu: would add '{title}' under Remote Jobs.")
            continue
        _req("POST", "/wp/v2/menu-items", {
            "title": title, "type": "taxonomy", "object": "category", "object_id": object_id,
            "menus": parent["menus"], "parent": parent["id"], "menu_order": order, "status": "publish"})
        log(f"Menu: added '{title}' under Remote Jobs.")


def refresh(entry, j, platforms):
    """Re-render a page published with older content (CONTENT_VERSION)."""
    body = job_body(j, platforms)
    if entry.get("post"):
        _req("POST", f"/wp/v2/posts/{entry['post']}", {"content": body + "\n" + job_schema(j)})
    if entry.get("listing"):
        _req("POST", f"/wp/v2/job-listings/{entry['listing']}", {"content": body})
    entry["v"] = CONTENT_VERSION


def on_site(j):
    """True if a post already links to this listing (one small search)."""
    q = urllib.parse.quote(j["ext"])
    try:
        # Since 22 Nov only listings are published (no post copy), so search both.
        return any(_req("GET", f"/wp/v2/{route}?search={q}&per_page=1&_fields=id&status=publish,draft&context=edit")
                   for route in ("posts", "job-listings"))
    except urllib.error.HTTPError:
        return False


def post_title(j):
    """"<role> (Remote) at Mercor": the category cards read the company after " at "."""
    role = j["title"] if "remote" in j["title"].lower() else f"{j['title']} (Remote)"
    return f"{role} at {j['platform']}"


def publish(j, post_cat, job_cat, platforms):
    title = post_title(j)
    body = job_body(j, platforms)
    # Listing only: no blog-post copy of the job (Arun, 22 Nov 2026: "don't
    # make job articles from jobs"). The ledger keeps "post": None.
    media_id = attach_featured_card(None, j["platform"], j["title"])
    listing = _req("POST", "/wp/v2/job-listings", {
        "title": title,
        # WP Job Manager runs this through wp_kses_post, which would print a
        # JSON-LD block as visible text, so the listing gets the body alone.
        "content": body,
        "status": "publish",
        "featured_media": media_id or 0,
        TAX_CATEGORY: [job_cat] if job_cat else [],
        "job-types": [REMOTE_JOB_TYPE],
        "meta": {"_company_name": j["platform"], "_job_location": j.get("location_meta") or "Remote (India eligible)",
                 "_application": j["apply_url"], "_remote_position": 1, "_filled": 0},
    })
    submit_to_indexnow(listing.get("link"))
    return None, listing["id"], listing.get("link")


def retire(entry):
    for route, key in (("posts", "post"), ("job-listings", "listing")):
        if entry.get(key):
            try:
                _req("POST", f"/wp/v2/{route}/{entry[key]}", {"status": "draft"})
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise


def upsert_hub(platforms, count, apply):
    content = hub_page(platforms, count)
    existing = _req("GET", f"/wp/v2/pages?slug={HUB_SLUG}&status=publish,draft&context=edit&_fields=id") or []
    body = {"title": "Remote AI Work: Paid AI Training Jobs Open Worldwide",
            "slug": HUB_SLUG, "content": content, "status": "publish"}
    if not apply:
        log(f"[DRY] would {'update' if existing else 'create'} /{HUB_SLUG}/ with "
            f"{len(platforms)} platform cards and a link to {count} jobs.")
        return
    page = _req("POST", f"/wp/v2/pages/{existing[0]['id']}" if existing else "/wp/v2/pages", body)
    log(f"Hub page {'updated' if existing else 'created'}: {page.get('link')}")


MERCOR_REF_RE = re.compile(r"(https://work\.mercor\.com/[^\s\"'<>?#]*)\?referralCode=[0-9a-fA-F-]+")
MERCOR_NOTE_RE = re.compile(r"<p[^>]*>\s*<strong>Referral disclosure:</strong>[^<]*?Mercor referral link.*?</p>\s*", re.S)
OTHERS_RE = re.compile(r" Not the right fit\? (.*?) (?:also has|also have) paid remote AI work for professionals "
                       r"\((?:a referral link|referral links)\)\.", re.S)


def strip_mercor(text):
    """Remove Arun's Mercor referral from published HTML; other platforms are kept."""
    out = MERCOR_NOTE_RE.sub("", text or "")

    def others(m):
        links = [a for a in re.findall(r"<a [^>]*>.*?</a>", m.group(1), re.S) if "mercor.com" not in a]
        if not links:
            return ""
        if len(links) == len(re.findall(r"<a [^>]*>", m.group(1))):
            return m.group(0)
        one = len(links) == 1
        names = links[0] if one else ", ".join(links[:-1]) + " and " + links[-1]
        return (f" Not the right fit? {names} {'also has' if one else 'also have'} paid remote AI work "
                f"for professionals ({'a referral link' if one else 'referral links'}).")

    out = OTHERS_RE.sub(others, out)
    # A Mercor Apply button is no longer a paid link.
    out = re.sub(r"<a [^>]*work\.mercor\.com[^>]*>",
                 lambda m: m.group(0).replace("sponsored nofollow", "nofollow"), out)
    return MERCOR_REF_RE.sub(r"\1", out)


def unrefer_mercor(apply):
    """Clean every published or draft job, post and page that still carries the Mercor code."""
    changed = left = 0
    for route in ("job-listings", "posts", "pages"):
        found = {}
        for term in ("mercor",):
            rows = _get_all(f"/wp/v2/{route}?search={term}&status=publish,draft&context=edit"
                            "&_fields=id,content,meta")
            found.update({r["id"]: r for r in rows or []})
        for r in found.values():
            raw = (r.get("content") or {}).get("raw") or ""
            link = ((r.get("meta") or {}).get("_application") or "") if isinstance(r.get("meta"), dict) else ""
            body = {}
            if strip_mercor(raw) != raw:
                body["content"] = strip_mercor(raw)
            if MERCOR_REF_RE.search(link):
                body["meta"] = {"_application": MERCOR_REF_RE.sub(r"\1", link)}
            if not body:
                continue
            if not apply:
                changed += 1
                continue
            try:
                _req("POST", f"/wp/v2/{route}/{r['id']}", body)
                changed += 1
                time.sleep(1)  # shared host: go gently
            except (urllib.error.URLError, OSError) as e:
                left += 1
                log(f"  [FAIL] {route} {r['id']}: {e}")
    msg = f"Mercor referral {'removed from' if apply else 'found on'} {changed} items; {left} failed."
    log(msg)
    print(f"::notice title=Mercor links::{msg}")


def source_of(key):
    if key.startswith(EMPLOYER_PREFIX):
        return EMPLOYER_PREFIX + key.split(":")[1]
    if key.startswith(ALIGNERR_PREFIX):
        return "alignerr"
    if key.startswith(TERAC_PREFIX):
        return "terac"
    return "micro1" if key.startswith(MICRO1_PREFIX) else "mercor"


def interleave(*lists):
    """a1, b1, a2, b2, ... so each platform gets its turn."""
    out = []
    for n in range(max((len(x) for x in lists), default=0)):
        out.extend(x[n] for x in lists if n < len(x))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=12, help="New roles to publish this run.")
    ap.add_argument("--unrefer-mercor", action="store_true",
                    help="Strip the Mercor referral code from pages already on the site.")
    ap.add_argument("--page-only", action="store_true", help="Only rebuild the hub page.")
    ap.add_argument("--source", default="", help="Publish new roles from this source only (e.g. terac).")
    ap.add_argument("--sources-only", action="store_true",
                    help="Read the platforms and show what would be published; no WordPress calls.")
    args = ap.parse_args()
    if args.sources_only:
        args.apply = False

    platforms = load_platforms()
    if args.unrefer_mercor:
        unrefer_mercor(args.apply)
        upsert_hub(platforms, sum(1 for v in load_ledger().values() if v.get("status") == "live"), args.apply)
        return
    by_key = {p["key"]: p for p in platforms}
    ledger = load_ledger()

    # live: ledger keys still open on that platform. Only platforms read this run
    # appear here, so a failed read never takes anyone's pages down.
    live = {}
    mercor_jobs, micro1_rows, m1_code = [], [], ""
    mercor = by_key.get("mercor")
    if mercor and mercor.get("jobs_feed"):
        try:
            raw = fetch_mercor()
            ok = [x for x in raw if is_live(x)]
            # Every live role, wherever it is open (Arun, 22 Nov 2026: "don't worry
            # about USA or other location, just list remote jobs from worldwide").
            # Each page still says which countries the role is open to.
            mercor_jobs = sorted((to_job(x) for x in ok), key=rank)
            live["mercor"] = {j["id"] for j in mercor_jobs}
            log(f"Mercor: {len(raw)} listings, {len(ok)} live, "
                f"{sum(1 for x in ok if open_to_india(x))} of them open to India.")
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"Mercor not read this run ({e}); its pages are left as they are.")
    m1 = by_key.get("micro1")
    if m1 and m1.get("jobs_feed"):
        m1_code = os.getenv("MICRO1_REFERRAL_CODE") or m1["referral_code"]
        try:
            micro1_rows = [x for x in fetch_micro1(m1_code) if x.get("job_id") and x.get("job_name")]
            live["micro1"] = {MICRO1_PREFIX + x["job_id"] for x in micro1_rows}
            log(f"micro1: {len(micro1_rows)} open roles.")
        except (urllib.error.URLError, OSError, ValueError, RuntimeError) as e:
            log(f"micro1 not read this run ({e}); its pages are left as they are.")

    al_rows, al = {}, by_key.get("alignerr")
    if al and al.get("jobs_feed"):
        try:
            al_rows = fetch_alignerr()
            live["alignerr"] = {ALIGNERR_PREFIX + k for k in al_rows}
            log(f"Alignerr: {len(al_rows)} open roles.")
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"Alignerr not read this run ({e}); its pages are left as they are.")

    tr_rows, tr = {}, by_key.get("terac")
    if tr and tr.get("jobs_feed"):
        try:
            tr_rows = fetch_terac()
            live["terac"] = {TERAC_PREFIX + k for k in tr_rows}
            log(f"Terac: {len(tr_rows)} open opportunities.")
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"Terac not read this run ({e}); its pages are left as they are.")

    emp_new_all = []
    for board in EMPLOYER_BOARDS:
        src = EMPLOYER_PREFIX + board["key"]
        try:
            rows = fetch_employer(board)
            jobs = [j for j in (employer_job(board, r) for r in rows) if j]
            live[src] = {j["id"] for j in jobs}
            # Tech roles first; sales/HR/legal roles still come, just later.
            non_tech = re.compile(r"(?i)recruit|talent|sales|marketing|gtm|account (?:executive|manager)|"
                                  r"customer success|revenue|finance|counsel|legal|\bhr\b|people|workplace|communications")
            emp_new_all.extend(sorted((j for j in jobs if j["id"] not in ledger),
                                      key=lambda j: bool(non_tech.search(j["title"]))))
            msg = (f"{board['name']}: {len(rows)} open roles, {len(jobs)} remote, "
                   f"{sum(1 for j in jobs if j['id'] not in ledger)} not yet on the site.")
            log(msg)
            print(f"::notice title={board['name']}::{msg}")
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"{board['name']} not read this run ({e}); its pages are left as they are.")

    if args.sources_only:
        for j in emp_new_all[:6]:
            log(f"  [{j['platform']}] {j['title'][:56]:56} {j['open_to'][:40]}")
        if al_rows:
            for j in alignerr_candidates(al_rows, load_ledger(), al, 3, budget=3):
                log(f"  [Alignerr] {j['title'][:56]:56} {j['pay'][:20]:20} {j['open_to'][:60]}")
                log(f"    apply: {j['apply_url']}")
        if tr_rows:
            for j in terac_candidates(tr_rows, dict(load_ledger()), tr, 40, budget=60):
                log(f"  [Terac] {j['title'][:60]:60} {j['pay'][:22]:22} {j['open_to'][:70]}")
            log(f"    Terac apply link: {tr['url']}")
        m1_new = micro1_candidates(micro1_rows, ledger, m1_code, args.limit) if micro1_rows else []
        mc_new = [j for j in mercor_jobs if j["id"] not in ledger]
        log(f"Would publish up to {args.limit} of: {len(mc_new)} new Mercor, {len(m1_new)}+ new micro1.")
        for j in interleave(mc_new[:args.limit], m1_new)[:args.limit]:
            log(f"  [{j['platform']:6}] {j['title'][:56]:56} {j['pay'][:26]:26} {j['domain']}")
        for j in m1_new[:2]:
            text = html_text(j["description_html"])
            log(f"  sample micro1 text ({len(text)} chars): {text[:220]}")
            log(f"  sample Apply link host: {urllib.parse.urlparse(j['apply_url']).netloc}, "
                f"has referral code: {'referralCode=' + m1_code in j['apply_url']}")
        log("[SOURCES ONLY] Nothing read from or written to WordPress.")
        return

    if not args.page_only:
        for src_key, ids in live.items():
            mine = [k for k, v in ledger.items() if v.get("status") == "live" and source_of(k) == src_key]
            gone = [k for k in mine if k not in ids]
            if gone and (not ids or (len(gone) > 5 and len(gone) > len(mine) / 2)):
                log(f"{src_key}: {len(gone)} of {len(mine)} pages would close at once; "
                    "looks like a bad read, so none are taken down this run.")
                continue
            log(f"{src_key}: {len(gone)} published roles closed; taking them down.")
            for k in gone:
                if args.apply:
                    retire(ledger[k])
                    ledger[k]["status"] = "retired"
                    ledger[k]["retired"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                else:
                    log(f"  [DRY] retire {ledger[k].get('title')}")

        post_cat = job_cat = None
        if args.apply:
            post_cat = ensure_post_category()
            job_cat = ensure_job_category()
        by_id = {j["id"]: j for j in mercor_jobs}
        stale = [k for k, v in ledger.items()
                 if v.get("status") == "live" and v.get("v") != CONTENT_VERSION
                 and k in live.get(source_of(k), ())]
        if stale:
            log(f"{len(stale)} published pages use older content; re-rendering.")
        rows_by_id = {MICRO1_PREFIX + x["job_id"]: x for x in micro1_rows}
        for k in stale[:40]:
            if not args.apply:
                continue
            try:
                j = by_id.get(k)
                if j is None and k in rows_by_id:
                    x = rows_by_id[k]
                    rec, desc = micro1_page(x["job_id"])
                    j = micro1_job(x, rec, clean_html(desc), m1_code)
                if j is not None:
                    refresh(ledger[k], j, platforms)
            except (urllib.error.URLError, OSError, ValueError) as e:
                log(f"  [FAIL] refresh {ledger[k].get('title')}: {e}")

        # The ledger is the record; on_site() is a light per-role safety check.
        # (The pipeline's job_exists() pages through the whole site's job list,
        # thousands of rows, which the shared host could not take on 17 Nov.)
        mc_new = [j for j in mercor_jobs if j["id"] not in ledger][: args.limit]
        m1_new = (micro1_candidates(micro1_rows, ledger, m1_code, args.limit)
                  if micro1_rows else [])
        dupes, firsts = [], set()
        for k, v in sorted(ledger.items(), key=lambda kv: kv[1].get("published", "")):
            if k.startswith(ALIGNERR_PREFIX) and v.get("status") == "live":
                t = (v.get("title") or "").strip().lower()
                (dupes.append(k) if t in firsts else firsts.add(t))
        for k in dupes:
            log(f"  duplicate Alignerr title, taking down: {ledger[k].get('title')}")
            if args.apply:
                retire(ledger[k])
                ledger[k]["status"] = "retired"
                ledger[k]["retired"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        al_new = alignerr_candidates(al_rows, ledger, al, args.limit) if al_rows else []
        emp_new = interleave(*[[j for j in emp_new_all if j["src"] == EMPLOYER_PREFIX + b["key"]]
                               for b in EMPLOYER_BOARDS])[:EMPLOYER_PER_RUN]
        tr_new = terac_candidates(tr_rows, ledger, tr, args.limit) if tr_rows else []
        new = interleave(emp_new, mc_new, m1_new, al_new, tr_new)
        if args.source:
            new = [j for j in new if j["src"] == args.source]
        new = new[: args.limit * 3]
        before = len(new)
        new = [j for j in new if not on_site(j)]
        print(f"::notice title=new roles::{len(new)} of {before} not on the site "
              f"({sum(1 for j in new if j.get('employer'))} from employer boards)")
        log(f"{len(new)} new roles not on the site yet "
            f"({sum(j['src'] == 'mercor' for j in new)} Mercor, "
            f"{sum(j['src'] == 'micro1' for j in new)} micro1, "
            f"{sum(j['src'] == 'alignerr' for j in new)} Alignerr, "
            f"{sum(j['src'] == 'terac' for j in new)} Terac); publishing up to {args.limit}.")
        for j in new[:args.limit]:
            if not args.apply:
                log(f"  [DRY] [{j['platform']:6}] {j['title'][:54]:54} {j['pay']:28} {j['open_to']}")
                continue
            try:
                post_id, listing_id, link = publish(j, post_cat, job_cat, platforms)
                ledger[j["id"]] = {"title": j["title"], "src": j["src"], "post": post_id,
                                   "listing": listing_id, "status": "live", "v": CONTENT_VERSION,
                                   "published": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
                log(f"  published [{j['platform']}] {j['title'][:56]} -> {link}")
                if j.get("employer"):
                    print(f"::notice title=published {j['platform']}::{j['title'][:80]} -> {link}")
                # Save after every publish: a later crash must not leave a live
                # listing the ledger doesn't know (22 Nov: 12 duplicates).
                save_ledger(ledger)
            except urllib.error.HTTPError as e:
                log(f"  [FAIL] {j['title']}: HTTP {e.code} {e.read()[:160]!r}")
            except Exception as e:
                log(f"  [ERR] {j['title']}: {e}")
        if args.apply:
            save_ledger(ledger)
        try:
            ensure_menu_link(post_cat or 0, args.apply)
        except urllib.error.HTTPError as e:
            log(f"Menu not updated (HTTP {e.code}); the page still works without it.")

    live_count = sum(1 for v in ledger.values() if v.get("status") == "live")
    upsert_hub(platforms, live_count or len(mercor_jobs), args.apply)
    if not args.apply:
        log("[DRY RUN] Nothing published. Re-run with --apply.")


if __name__ == "__main__":
    main()
