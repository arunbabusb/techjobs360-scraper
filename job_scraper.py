#!/usr/bin/env python3
"""
TechJobs360 Combined Global Job Scraper (fixed & formatted)

Features:
- RapidAPI JSearch (if JSEARCH_API_KEY is provided and source enabled)
- Free sources: Remotive, RemoteOK, WeWorkRemotely, Arbeitnow, Jobicy, Himalayas
- API sources (with keys): Adzuna (ADZUNA_APP_ID/KEY), Reed (REED_API_KEY)
- Optional: Indeed / LinkedIn HTML scrapers (disabled by default in config.yaml)
- Dedup (legacy list of hashes or list of dicts), pruning, and saving to posted_jobs.json
- Clearbit logo fetch + WP media upload
- Posts jobs to WordPress via REST API (App Password)
- Simple keyword-based classification (role, seniority, remote/onsite)
- Quality filtering (filters out spam and low-quality jobs)
- Polite rate-limiting, retries, and robust error handling
- Config driven via config.yaml (continents, sources, posting, dedup)
"""

import os
import re
import sys
import json
import time
import html
import logging
import hashlib
import random
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import quote, urljoin, urlparse
import requests
import yaml
from bs4 import BeautifulSoup
from slugify import slugify
from PIL import Image
from io import BytesIO
from datetime import datetime, timedelta

# Import quality filter
try:
    from job_quality_filter import is_high_quality_job, filter_jobs, get_quality_stats
    QUALITY_FILTER_ENABLED = True
    logger = logging.getLogger("techjobs360")
    logger.info("Quality filter enabled")
except ImportError:
    QUALITY_FILTER_ENABLED = False
    logger = logging.getLogger("techjobs360")
    logger.warning("Quality filter not available (job_quality_filter.py not found)")

# Import token cache for API optimization. token_cache.py is vendored into this
# repo alongside shared_performance.py — reaching into a sibling checkout named
# "avoltium.in" cannot work, because a directory with a dot in its name is not
# an importable package and the checkout only exists on a development machine.
try:
    from token_cache import get_cache
    CACHE_ENABLED = True
    logger.info("API response caching enabled")
except ImportError:
    CACHE_ENABLED = False
    logger.warning("Token cache not available (token_cache.py not found)")

# -------------------------
# Paths & environment
# -------------------------
BASE_DIR = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config.yaml"
DEDUP_PATH = BASE_DIR / "posted_jobs.json"

WP_URL = os.environ.get("WP_URL")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")
JSEARCH_API_KEY = os.environ.get("JSEARCH_API_KEY")
JSEARCH_OPENWEBNINJA_KEY = os.environ.get("JSEARCH_OPENWEBNINJA_KEY")
ADZUNA_APP_ID = os.environ.get("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.environ.get("ADZUNA_APP_KEY")
REED_API_KEY = os.environ.get("REED_API_KEY")
APIFY_API_TOKEN = os.environ.get("APIFY_API_TOKEN")
PROCESS_CONTINENT = os.environ.get("PROCESS_CONTINENT")
AUTO_ROTATE_ENV = os.environ.get("AUTO_ROTATE", "false").lower() in ("1", "true", "yes")

REQUESTS_TIMEOUT = 20
USER_AGENT = "TechJobs360Scraper-final (+https://techjobs360.com)"

# -------------------------
# UK Postcode → City lookup
# -------------------------
UK_POSTCODE_AREAS: Dict[str, str] = {
    'AB': 'Aberdeen', 'AL': 'St Albans', 'B': 'Birmingham', 'BA': 'Bath',
    'BB': 'Blackburn', 'BD': 'Bradford', 'BH': 'Bournemouth', 'BL': 'Bolton',
    'BN': 'Brighton', 'BR': 'Bromley', 'BS': 'Bristol', 'BT': 'Belfast',
    'CA': 'Carlisle', 'CB': 'Cambridge', 'CF': 'Cardiff', 'CH': 'Chester',
    'CM': 'Chelmsford', 'CO': 'Colchester', 'CR': 'Croydon', 'CT': 'Canterbury',
    'CV': 'Coventry', 'CW': 'Crewe', 'DA': 'Dartford', 'DD': 'Dundee',
    'DE': 'Derby', 'DG': 'Dumfries', 'DH': 'Durham', 'DL': 'Darlington',
    'DN': 'Doncaster', 'DT': 'Dorchester', 'DY': 'Dudley',
    'E': 'London', 'EC': 'London', 'EH': 'Edinburgh', 'EN': 'Enfield',
    'EX': 'Exeter', 'FK': 'Falkirk', 'FY': 'Blackpool',
    'G': 'Glasgow', 'GL': 'Gloucester', 'GU': 'Guildford',
    'HA': 'Harrow', 'HD': 'Huddersfield', 'HG': 'Harrogate',
    'HP': 'Hemel Hempstead', 'HR': 'Hereford', 'HU': 'Hull', 'HX': 'Halifax',
    'IG': 'Ilford', 'IP': 'Ipswich', 'IV': 'Inverness',
    'KA': 'Kilmarnock', 'KT': 'Kingston upon Thames', 'KW': 'Wick', 'KY': 'Kirkcaldy',
    'L': 'Liverpool', 'LA': 'Lancaster', 'LD': 'Llandrindod Wells',
    'LE': 'Leicester', 'LL': 'Llandudno', 'LN': 'Lincoln',
    'LS': 'Leeds', 'LU': 'Luton',
    'M': 'Manchester', 'ME': 'Medway', 'MK': 'Milton Keynes', 'ML': 'Motherwell',
    'N': 'London', 'NE': 'Newcastle upon Tyne', 'NG': 'Nottingham',
    'NN': 'Northampton', 'NP': 'Newport', 'NR': 'Norwich', 'NW': 'London',
    'OL': 'Oldham', 'OX': 'Oxford',
    'PA': 'Paisley', 'PE': 'Peterborough', 'PH': 'Perth',
    'PL': 'Plymouth', 'PO': 'Portsmouth', 'PR': 'Preston',
    'RG': 'Reading', 'RH': 'Redhill', 'RM': 'Romford',
    'S': 'Sheffield', 'SA': 'Swansea', 'SE': 'London', 'SG': 'Stevenage',
    'SK': 'Stockport', 'SL': 'Slough', 'SM': 'Sutton', 'SN': 'Swindon',
    'SO': 'Southampton', 'SP': 'Salisbury', 'SR': 'Sunderland',
    'SS': 'Southend-on-Sea', 'ST': 'Stoke-on-Trent', 'SW': 'London',
    'SY': 'Shrewsbury', 'TA': 'Taunton', 'TD': 'Galashiels', 'TF': 'Telford',
    'TN': 'Tunbridge Wells', 'TQ': 'Torquay', 'TR': 'Truro',
    'TS': 'Teesside', 'TW': 'Twickenham',
    'UB': 'Uxbridge',
    'W': 'London', 'WA': 'Warrington', 'WC': 'London', 'WD': 'Watford',
    'WF': 'Wakefield', 'WN': 'Wigan', 'WR': 'Worcester', 'WS': 'Walsall',
    'WV': 'Wolverhampton', 'YO': 'York', 'ZE': 'Lerwick',
}

_UK_POSTCODE_RE = re.compile(r'^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$')

def resolve_uk_postcode(location) -> str:
    """Convert a raw UK postcode (e.g. TF11AA) to a readable city name (Telford, UK).
    Returns the original string unchanged if it is not a recognised postcode.
    Handles list locations from APIs that return location as an array."""
    if not location:
        return ""
    # Some APIs return location as a list e.g. ["London", "Remote"]
    if isinstance(location, list):
        location = ", ".join(str(x) for x in location if x)
    if not location:
        return ""
    location = str(location)
    cleaned = location.strip().upper().replace(' ', '')
    if not _UK_POSTCODE_RE.match(cleaned):
        return location
    m = re.match(r'^([A-Z]{1,2})', cleaned)
    if not m:
        return location
    area = m.group(1)
    city = UK_POSTCODE_AREAS.get(area) or UK_POSTCODE_AREAS.get(area[0])
    if city:
        logger.debug("Resolved postcode %s -> %s", location, city)
        return f"{city}, UK"
    return location


# Canonical-city normalisation. Some sources still emit the old name
# "Bangalore" while the site (and its homepage city chip, which deep-links to
# ?search_keywords=Bengaluru) standardises on the current official spelling
# "Bengaluru". Normalising here — before dedup, quality filter and posting —
# keeps the displayed _job_location and the chip's search on the same spelling.
_CITY_NORMALISATIONS = (
    (re.compile(r'\bBangalore\b', re.IGNORECASE), "Bengaluru"),
)

def normalize_city_name(location):
    """Rewrite legacy city spellings to the site's canonical form, e.g.
    "Bangalore, Karnataka" -> "Bengaluru, Karnataka". Non-string/empty input is
    returned unchanged."""
    if not location or not isinstance(location, str):
        return location
    for pattern, canonical in _CITY_NORMALISATIONS:
        location = pattern.sub(canonical, location)
    return location


# Content-based dedup fingerprint. The per-source hash (sha1 of id/url/title)
# is stable within a source but different sources emit different IDs and URLs
# for the same listing, so the same job posted through JSearch, Adzuna, and a
# careers-site scrape used to slip past dedup and get republished — visible on
# the live homepage as "-4/-5/-9" slug-suffixed duplicates. The fingerprint
# below folds company + title + location to a canonical form so the same
# listing collapses to the same hash regardless of provider, capitalisation,
# entity suffixes, or punctuation. Persisted in posted_jobs.json alongside the
# per-source hash, and written as _job_fingerprint on the WP post.
_COMPANY_STOPWORDS = re.compile(
    # Legal-entity suffixes and the leading article "the" only.
    # Descriptive words like "Group", "Technologies", "Solutions", "Labs" stay
    # in the fingerprint — stripping them collides genuinely different
    # companies (e.g. "Dash Inc" vs "The Dash Group Ltd") into the same key.
    r'\b(the|inc|incorporated|llc|ltd|limited|corp|corporation|company|plc|'
    r'pte|pvt|private|gmbh|mbh|ag|sa|sarl|srl|bv|nv|kk|kg|ohg|spa|oyj)\b',
    re.IGNORECASE,
)


def _fold_ascii(text: str) -> str:
    if not text:
        return ""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()


def _normalize_company_for_fp(company: str) -> str:
    folded = _fold_ascii(company)
    stripped = _COMPANY_STOPWORDS.sub(" ", folded)
    return re.sub(r'[^a-z0-9]+', "", stripped)


def _normalize_title_for_fp(title: str) -> str:
    return re.sub(r'[^a-z0-9]+', "", _fold_ascii(title))


def _normalize_location_for_fp(location: str) -> str:
    if not location:
        return ""
    folded = _fold_ascii(location)
    # Take only the first component ("Bengaluru, Karnataka, India" -> "Bengaluru").
    # Different sources add or drop state/country tails on the same city, so keying
    # on the leading city keeps those variants collapsing to one fingerprint.
    first = folded.split(",")[0]
    return re.sub(r'[^a-z0-9]+', "", first)


def job_fingerprint(title: str, company: str, location: str = "") -> str:
    """Content-based dedup key stable across providers.

    Returns an empty string if there's nothing meaningful to hash (both title
    and company blank after normalisation) — callers should fall through to
    the per-source hash in that case.
    """
    t = _normalize_title_for_fp(title or "")
    c = _normalize_company_for_fp(company or "")
    loc = _normalize_location_for_fp(location or "")
    if not (t or c):
        return ""
    return hashlib.sha1(f"{c}|{t}|{loc}".encode("utf-8")).hexdigest()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("techjobs360")

# Validate WP_URL has proper scheme
if WP_URL and not (WP_URL.startswith("http://") or WP_URL.startswith("https://")):
    logger.warning("WP_URL is set but missing http:// or https:// scheme. Current value: %s", WP_URL)
    logger.warning("WordPress posting will be disabled. Please set WP_URL to a valid URL like https://techjobs360.com")
    WP_URL = None  # Disable WordPress posting if URL is invalid

# Resolve canonical WP_URL by following redirects (no auth on the probe request).
# This prevents 403 errors when WP_URL is the non-www version that redirects to www,
# because Python requests strips the Authorization header on cross-host redirects.
if WP_URL:
    try:
        _probe = requests.head(WP_URL.rstrip("/") + "/wp-json/", timeout=10, allow_redirects=True)
        _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
        if _canonical != WP_URL.rstrip("/"):
            logger.info("WP_URL resolved: %s -> %s (following redirect)", WP_URL, _canonical)
            WP_URL = _canonical
        else:
            logger.info("WP_URL canonical confirmed: %s", WP_URL)
    except Exception as _probe_err:
        logger.warning("WP_URL canonical probe failed (%s). Using auth-preserving session as fallback.", _probe_err)


class _SameDomainAuthAdapter(requests.adapters.HTTPAdapter):
    """Keep Authorization header when redirected within the same registered domain.

    Python requests strips auth on cross-host redirects (e.g. techjobs360.com →
    www.techjobs360.com). This adapter preserves auth when the base domain matches,
    preventing 403 errors caused by the non-www → www redirect stripping credentials.
    """

    @staticmethod
    def _base_domain(url: str) -> str:
        host = urlparse(url).hostname or ""
        parts = host.split(".")
        return ".".join(parts[-2:]) if len(parts) >= 2 else host

    def rebuild_auth(self, prepared_request, response):
        if "Authorization" not in prepared_request.headers:
            return
        orig_base = self._base_domain(response.request.url)
        redir_base = self._base_domain(prepared_request.url)
        if orig_base != redir_base:
            del prepared_request.headers["Authorization"]


def _make_wp_session() -> requests.Session:
    """Return a requests Session configured to preserve auth across www redirects."""
    s = requests.Session()
    if WP_USERNAME and WP_APP_PASSWORD:
        s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    adapter = _SameDomainAuthAdapter()
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


_WP_SESSION: Optional[requests.Session] = None


def wp_session() -> requests.Session:
    global _WP_SESSION
    if _WP_SESSION is None:
        _WP_SESSION = _make_wp_session()
    return _WP_SESSION

# -------------------------
# Helpers: config & dedup
# -------------------------
def load_config() -> Dict:
    if not CONFIG_PATH.exists():
        logger.error("Missing config.yaml - place it in repo root.")
        sys.exit(1)
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}

def load_dedup() -> List[Dict]:
    if not DEDUP_PATH.exists():
        return []
    try:
        with open(DEDUP_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as e:
        logger.warning("Could not read dedup file, starting fresh: %s", e)
        return []
    normalized = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                normalized.append({"hash": item, "first_seen": 0})
            elif isinstance(item, dict):
                h = item.get("hash")
                if not h:
                    key = (item.get("url") or "") + (item.get("title") or "")
                    h = hashlib.sha1(key.encode("utf-8")).hexdigest()
                title = item.get("title")
                company = item.get("company")
                location = item.get("location")
                fp = item.get("fingerprint")
                if not fp and (title or company):
                    fp = job_fingerprint(title or "", company or "", location or "")
                normalized.append({
                    "hash": h,
                    "fingerprint": fp,
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": item.get("url"),
                    "first_seen": int(item.get("first_seen") or 0)
                })
            else:
                logger.debug("Skipping unknown dedup item type: %r", item)
    else:
        logger.warning("Unexpected dedup file format; expected list.")
    return normalized

def save_dedup(entries: List[Dict]):
    try:
        with open(DEDUP_PATH, "w", encoding="utf-8") as fh:
            json.dump(entries, fh, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning("Failed saving dedup file: %s", e)

def prune_dedup(dedup_list: List[Dict], max_age_days: int) -> List[Dict]:
    if not max_age_days:
        return dedup_list
    cutoff = int((datetime.utcnow() - timedelta(days=max_age_days)).timestamp())
    kept = []
    removed = 0
    for e in dedup_list:
        try:
            fs = int(e.get("first_seen", 0) or 0)
            if fs >= cutoff:
                kept.append(e)
            else:
                removed += 1
        except Exception:
            removed += 1
    if removed:
        logger.info("Pruned %d old dedup entries", removed)
    return kept

# -------------------------
# HTTP with retries/backoff
# -------------------------
def http_request(method: str, url: str, **kwargs) -> requests.Response:
    attempts = 4
    delay = 1.0
    # Callers with a genuinely long-running remote operation (e.g. Apify's
    # run-sync endpoint, which can legitimately take minutes) pass their own
    # timeout in kwargs. Previously this was silently discarded -- the
    # request always used the fixed 20s REQUESTS_TIMEOUT regardless, so a
    # caller asking for a 180s budget still got cut off at 20s on every one
    # of the 4 retries. Respect an explicit timeout; fall back to the
    # short default for every other (fast, best-effort) call site.
    request_timeout = kwargs.pop("timeout", REQUESTS_TIMEOUT)
    for attempt in range(1, attempts + 1):
        try:
            headers = kwargs.pop("headers", {}) or {}
            if "User-Agent" not in headers:
                headers["User-Agent"] = USER_AGENT
            return requests.request(method, url, timeout=request_timeout, headers=headers, **kwargs)
        except Exception as e:
            logger.debug("HTTP %s %s failed (%d/%d): %s", method, url, attempt, attempts, e)
            if attempt == attempts:
                raise
            time.sleep(delay + random.random())
            delay *= 2
    raise RuntimeError("unreachable")

# -------------------------
# RapidAPI JSearch (kept)
# -------------------------
def query_jsearch(query: str, location: Optional[str] = None, per_page: int = 20) -> List[Dict]:
    """Query JSearch with fallback: tries RapidAPI first, then OpenWeb Ninja.

    Implements caching to reduce API calls and costs.

    Args:
        query: Search query string
        location: Optional location filter
        per_page: Number of results to fetch (default 20)

    Returns:
        List of job dictionaries
    """
    results = []

    # Check cache first if enabled
    if CACHE_ENABLED:
        cache = get_cache()
        cache_params = {"location": location, "per_page": per_page}
        cache_key = f"jsearch:{query}:{location}"

        cached_results = cache.get_cached_content(cache_key, cache_params)
        if cached_results:
            try:
                results = json.loads(cached_results)
                logger.info("✓ Cache hit for JSearch query: %s (location: %s)", query, location or "any")
                cache.log_api_call("jsearch_cache_hit", tokens_used=0, cached=True)
                return results
            except json.JSONDecodeError:
                logger.warning("Corrupted cache entry for %s, refetching", cache_key)

    # 1. Try RapidAPI first
    if JSEARCH_API_KEY:
        try:
            url = "https://jsearch.p.rapidapi.com/search"
            headers = {
                "X-RapidAPI-Key": JSEARCH_API_KEY,
                "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
                "Accept": "application/json"
            }
            # Use per_page parameter: JSearch returns 10 results per page by default
            # Calculate number of pages needed to get desired results
            num_pages = max(1, (per_page + 9) // 10)  # Ceiling division
            params = {"query": query or "", "location": location or "", "page": 1, "num_pages": num_pages}
            resp = http_request("GET", url, headers=headers, params=params)
            
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("data", []):
                    results.append({
                        "id": item.get("job_id") or item.get("id"),
                        "title": item.get("job_title") or item.get("title"),
                        "company": item.get("employer_name") or item.get("company"),
                        "location": item.get("job_city") or item.get("location") or location,
                        "description": item.get("job_description") or "",
                        "url": item.get("job_apply_link") or item.get("apply_link") or item.get("url"),
                        "raw": item
                    })
                logger.info("RapidAPI JSearch returned %d jobs", len(results))
                # Cache the results
                if CACHE_ENABLED and results:
                    cache = get_cache()
                    cache.cache_content(
                        topic=f"jsearch:{query}:{location}",
                        content=json.dumps(results),
                        params={"location": location, "per_page": per_page},
                        tokens_saved=len(results) * 100,  # Estimate 100 tokens per job
                        ttl_days=1  # 24-hour TTL for job listings
                    )
                    cache.log_api_call("jsearch", tokens_used=len(results) * 50, cost_usd=0.001)
                return results
            elif resp.status_code == 429:
                logger.warning("RapidAPI rate limit (429), trying OpenWeb Ninja fallback")
            else:
                logger.warning("RapidAPI returned %s, trying OpenWeb Ninja fallback", resp.status_code)
        except Exception as e:
            logger.warning("RapidAPI JSearch failed: %s, trying OpenWeb Ninja fallback", e)
    
    # 2. Fallback to OpenWeb Ninja
    if JSEARCH_OPENWEBNINJA_KEY:
        try:
            url = "https://api.openwebninja.com/jsearch/search"
            headers = {
                "x-api-key": JSEARCH_OPENWEBNINJA_KEY,
                "Accept": "application/json"
            }
            params = {"query": query or "", "location": location or "", "page": 1, "num_pages": 1}
            resp = http_request("GET", url, headers=headers, params=params)
            
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("data", []):
                    results.append({
                        "id": item.get("job_id") or item.get("id"),
                        "title": item.get("job_title") or item.get("title"),
                        "company": item.get("employer_name") or item.get("company"),
                        "location": item.get("job_city") or item.get("location") or location,
                        "description": item.get("job_description") or "",
                        "url": item.get("job_apply_link") or item.get("apply_link") or item.get("url"),
                        "raw": item
                    })
                logger.info("OpenWeb Ninja JSearch returned %d jobs", len(results))
                # Cache the results
                if CACHE_ENABLED and results:
                    cache = get_cache()
                    cache.cache_content(
                        topic=f"jsearch:{query}:{location}",
                        content=json.dumps(results),
                        params={"location": location, "per_page": per_page},
                        tokens_saved=len(results) * 100,
                        ttl_days=1
                    )
                    cache.log_api_call("jsearch_openwebninja", tokens_used=len(results) * 50, cost_usd=0.001)
                return results
            else:
                logger.warning("OpenWeb Ninja returned %s", resp.status_code)
        except Exception as e:
            logger.warning("OpenWeb Ninja JSearch failed: %s", e)
    
    # If both failed or no keys set
    if not JSEARCH_API_KEY and not JSEARCH_OPENWEBNINJA_KEY:
        logger.debug("No JSearch API keys set; skipping jsearch")

    return results

# -------------------------
# Remotive (free JSON)
# -------------------------
def query_remotive(query: str, limit: int = 50) -> List[Dict]:
    try:
        url = "https://remotive.com/api/remote-jobs"
        params = {"search": query or ""}
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("Remotive returned %s for %r", resp.status_code, query)
            return []
        data = resp.json()
        jobs = []
        for item in data.get("jobs", [])[:limit]:
            jobs.append({
                "id": item.get("id"),
                "title": item.get("title"),
                "company": item.get("company_name") or item.get("company"),
                "location": item.get("candidate_required_location"),
                "description": item.get("description") or "",
                "url": item.get("url") or item.get("job_apply_url"),
                "raw": item
            })
        return jobs
    except Exception as e:
        logger.warning("Remotive query failed for %r: %s", query, e)
        return []

# -------------------------
# RemoteOK (free JSON)
# -------------------------
def query_remoteok(query: str, limit: int = 80) -> List[Dict]:
    try:
        url = "https://remoteok.com/api"
        resp = http_request("GET", url)
        if resp.status_code != 200:
            logger.debug("RemoteOK returned %s", resp.status_code)
            return []
        data = resp.json()
        if not isinstance(data, list):
            return []
        qlow = (query or "").lower()
        jobs = []
        for item in data:
            if not item.get("id"):
                continue
            title = item.get("position") or item.get("title") or ""
            company = item.get("company") or ""
            combined = f"{title} {company} {' '.join(item.get('tags') or [])}".lower()
            if qlow and qlow not in combined:
                continue
            jobs.append({
                "id": item.get("id"),
                "title": title,
                "company": company,
                "location": item.get("location") or "",
                "description": item.get("description") or "",
                "url": item.get("url") or item.get("apply_url") or f"https://remoteok.com/remote-jobs/{item.get('id')}",
                "raw": item
            })
            if len(jobs) >= limit:
                break
        return jobs
    except Exception as e:
        logger.warning("RemoteOK query failed: %s", e)
        return []

# -------------------------
# WeWorkRemotely HTML parse
# -------------------------
def parse_weworkremotely(query: str, limit: int = 30) -> List[Dict]:
    try:
        url = f"https://weworkremotely.com/remote-jobs/search?term={quote(query or '')}"
        resp = http_request("GET", url)
        if resp.status_code != 200:
            logger.debug("WeWorkRemotely returned %s for %r", resp.status_code, query)
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        jobs = []
        for a in soup.select("section.jobs article a, section.jobs ul li a")[:limit]:
            href = a.get("href")
            title_el = a.select_one(".title") or a.select_one("span.title") or a.select_one("h2") or a
            company_el = a.select_one(".company") or a.select_one("span.company")
            title = title_el.get_text(strip=True) if title_el else a.get_text(strip=True)
            company = company_el.get_text(strip=True) if company_el else ""
            if not href:
                continue
            full_url = urljoin("https://weworkremotely.com", href)
            jobs.append({
                "id": None,
                "title": title,
                "company": company,
                "location": "",
                "description": "",
                "url": full_url,
                "raw": {}
            })
        return jobs
    except Exception as e:
        logger.warning("WeWorkRemotely parse failed for %r: %s", query, e)
        return []


# ---------------------------
# Arbeitnow (free JSON API)
# ---------------------------
def query_arbeitnow(query: str, limit: int = 50) -> List[Dict]:
    try:
        url = "https://arbeitnow.com/api/job-board-api"
        resp = http_request("GET", url)
        if resp.status_code != 200:
            logger.debug("Arbeitnow returned %s", resp.status_code)
            return []
        data = resp.json()
        jobs = []
        qlow = (query or "").lower()
        for item in data.get("data", []):
            title = item.get("title", "")
            if qlow and qlow not in title.lower():
                continue
            jobs.append({
                "id": item.get("slug"),
                "title": title,
                "company": item.get("company_name", ""),
                "location": item.get("location", ""),
                "description": item.get("description", ""),
                "url": item.get("url", ""),
                "raw": item
            })
            if len(jobs) >= limit:
                break
        return jobs
    except Exception as e:
        logger.warning("Arbeitnow query failed: %s", e)
        return []

# ---------------------------
# Jobicy (free JSON API)
# ---------------------------
def query_jobicy(query: str, limit: int = 50) -> List[Dict]:
    try:
        url = "https://jobicy.com/api/v2/remote-jobs"
        params = {"count": limit}
        if query:
            params["tag"] = query
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("Jobicy returned %s", resp.status_code)
            return []
        data = resp.json()
        jobs = []
        for item in data.get("jobs", []):
            jobs.append({
                "id": item.get("id"),
                "title": item.get("jobTitle", ""),
                "company": item.get("companyName", ""),
                "location": item.get("jobGeo", "Remote"),
                "description": item.get("jobDescription", ""),
                "url": item.get("url", ""),
                "raw": item
            })
        return jobs
    except Exception as e:
        logger.warning("Jobicy query failed: %s", e)
        return []

# ---------------------------
# Himalayas (free JSON API)
# ---------------------------
def query_himalayas(query: str, limit: int = 40) -> List[Dict]:
    try:
        url = "https://himalayas.app/jobs/api"
        params = {"limit": limit}
        if query:
            params["q"] = query
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("Himalayas returned %s", resp.status_code)
            return []
        data = resp.json()
        jobs = []
        for item in data.get("jobs", []):
            jobs.append({
                "id": item.get("id"),
                "title": item.get("title", ""),
                "company": item.get("companyName", ""),
                "location": item.get("locationRestrictions", "Remote"),
                "description": item.get("description", ""),
                "url": f"https://himalayas.app/jobs/{item.get('slug', '')}",
                "raw": item
            })
        return jobs
    except Exception as e:
        logger.warning("Himalayas query failed: %s", e)
        return []

# ---------------------------
# The Muse (free JSON API, no key required)
# ---------------------------
def query_themuse(query: str, limit: int = 100) -> List[Dict]:
    """Query The Muse public jobs API. Free, no key required. Good tech/creative job quality."""
    try:
        jobs: List[Dict] = []
        page = 0
        per_page = 20  # The Muse returns 20 per page max
        pages_needed = max(1, (limit + per_page - 1) // per_page)
        for p in range(pages_needed):
            params: Dict = {"page": p, "category": "Software Engineer", "descending": "true"}
            if query:
                params["q"] = query
            resp = http_request("GET", "https://www.themuse.com/api/public/jobs", params=params)
            if resp.status_code != 200:
                logger.debug("The Muse returned %s for %r", resp.status_code, query)
                break
            data = resp.json()
            results = data.get("results", [])
            if not results:
                break
            for item in results:
                locations = item.get("locations", [])
                location = ", ".join(loc.get("name", "") for loc in locations if loc.get("name"))
                contents = item.get("contents", "")
                refs = item.get("refs", {})
                apply_url = refs.get("landing_page", "") if isinstance(refs, dict) else ""
                company_info = item.get("company", {})
                company = company_info.get("name", "") if isinstance(company_info, dict) else ""
                jobs.append({
                    "id": item.get("id"),
                    "title": item.get("name", ""),
                    "company": company,
                    "location": location or "Remote",
                    "description": contents,
                    "url": apply_url,
                    "raw": item,
                })
                if len(jobs) >= limit:
                    break
            if len(jobs) >= limit or len(results) < per_page:
                break
            time.sleep(0.3)
        logger.info("The Muse returned %d jobs for %r", len(jobs), query)
        return jobs
    except Exception as e:
        logger.warning("The Muse query failed for %r: %s", query, e)
        return []


# ---------------------------
# Adzuna API (requires app_id & app_key)
# Docs: https://developer.adzuna.com/docs/search
# ---------------------------
def query_adzuna(query: str, location: Optional[str] = None, limit: int = 20,
                 country_code: str = "us", max_days_old: Optional[int] = None,
                 sort_by: str = "relevance", full_time: bool = False,
                 permanent: bool = False) -> List[Dict]:
    """
    Query Adzuna API for jobs.

    Args:
        query: Job title/keywords to search
        location: Location filter (city, region, etc.)
        limit: Number of results to return
        country_code: ISO country code (us, gb, ca, au, etc.) - default: us
        max_days_old: Only show jobs posted within last N days
        sort_by: Sort order - 'relevance', 'date', or 'salary'
        full_time: Filter for full-time positions only
        permanent: Filter for permanent contracts only

    Returns:
        List of job dictionaries
    """
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        logger.debug("No ADZUNA_APP_ID or ADZUNA_APP_KEY set; skipping adzuna")
        return []

    try:
        # Adzuna uses country-specific endpoints
        # Format: https://api.adzuna.com/v1/api/jobs/{country}/search/1
        url = f"https://api.adzuna.com/v1/api/jobs/{country_code}/search/1"

        # Build parameters according to official API docs
        params = {
            "app_id": ADZUNA_APP_ID,
            "app_key": ADZUNA_APP_KEY,
            "results_per_page": limit,
            "what": query or "",
            "content-type": "application/json"
        }

        # Optional parameters
        if location:
            params["where"] = location

        if max_days_old:
            params["max_days_old"] = max_days_old

        if sort_by and sort_by != "relevance":
            params["sort_by"] = sort_by

        if full_time:
            params["full_time"] = 1

        if permanent:
            params["permanent"] = 1

        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.warning("Adzuna returned %s for %r/%r (country=%s): %s",
                          resp.status_code, query, location, country_code, (resp.text or "")[:300])
            return []

        data = resp.json()
        jobs = []

        for item in data.get("results", []):
            # Extract company name (can be dict or string)
            company = item.get("company", {})
            company_name = company.get("display_name") if isinstance(company, dict) else company

            # Extract location (can be dict or string)
            loc = item.get("location", {})
            location_name = loc.get("display_name") if isinstance(loc, dict) else location or ""

            jobs.append({
                "id": item.get("id"),
                "title": item.get("title"),
                "company": company_name,
                "location": location_name,
                "description": item.get("description") or "",
                "url": item.get("redirect_url") or "",
                "raw": item
            })

        logger.info("Adzuna returned %d jobs for %r in %s", len(jobs), query, country_code)
        return jobs
    except Exception as e:
        logger.warning("Adzuna request exception for %r/%r (country=%s): %s", query, location, country_code, e)
        return []

# ---------------------------
# Reed API (UK jobs, requires API key)
# ---------------------------
def query_reed(query: str, location: Optional[str] = None, limit: int = 20) -> List[Dict]:
    if not REED_API_KEY:
        logger.debug("No REED_API_KEY set; skipping reed")
        return []

    try:
        url = "https://www.reed.co.uk/api/1.0/search"

        params = {
            "keywords": query or "",
            "resultsToTake": min(limit, 100)  # Reed max is 100
        }

        if location:
            params["locationName"] = location

        # Reed uses Basic Auth with API key as username and empty password
        resp = http_request("GET", url, params=params, auth=(REED_API_KEY, ""))

        if resp.status_code != 200:
            logger.warning("Reed returned %s for %r/%r: %s", resp.status_code, query, location, (resp.text or "")[:300])
            return []

        data = resp.json()
        jobs = []

        for item in data.get("results", []):
            jobs.append({
                "id": item.get("jobId"),
                "title": item.get("jobTitle"),
                "company": item.get("employerName"),
                "location": item.get("locationName") or location or "",
                "description": item.get("jobDescription") or "",
                "url": item.get("jobUrl") or "",
                "raw": item
            })

        return jobs
    except Exception as e:
        logger.warning("Reed request exception for %r/%r: %s", query, location, e)
        return []


# -------------------------
# Apify: Indeed (bulk, cheap, full descriptions)
# -------------------------
def _apify_text(value) -> str:
    """Coerce an Apify field to plain text.

    Some actors nest a field that is normally a plain string inside an
    object instead (e.g. {"text": "..."} or {"name": "..."}) for certain
    rows -- observed directly: a live run crashed the whole scraper with
    'dict object has no attribute strip' because job_quality_filter.py
    calls .strip() on title unconditionally, and one Apify item's title
    was a dict, not a string. Downstream code (quality filter, dedup,
    WordPress posting) all assume every job field is a string, so this
    normalises at the source rather than trusting the actor's output shape.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("text", "name", "value", "title"):
            v = value.get(key)
            if isinstance(v, str):
                return v
        return ""
    return str(value)


def query_apify_indeed(query: str, location: Optional[str] = None, limit: int = 30) -> List[Dict]:
    """Run the kaix/indeed-scraper Actor synchronously and return full job postings.

    Uses Apify's run-sync-get-dataset-items endpoint so no polling/second call
    is needed: the request blocks until the run finishes and returns the
    dataset directly. Cost is ~$0.00005/job (kaix/indeed-scraper pricing) --
    the bulk, cheap half of the Apify mix (vs. the curated LinkedIn batch).
    """
    if not APIFY_API_TOKEN:
        logger.debug("No APIFY_API_TOKEN set; skipping apify_indeed")
        return []

    try:
        url = "https://api.apify.com/v2/acts/kaix~indeed-scraper/run-sync-get-dataset-items"
        payload = {
            "keyword": query or "",
            "location": location or "Remote",
            "country": "US",
            "maxItems": limit,
        }
        resp = http_request(
            "POST", url,
            params={"token": APIFY_API_TOKEN, "timeout": 120},
            json=payload,
            timeout=130,
        )
        # run-sync-get-dataset-items returns 201 (Created) on a normal
        # successful run, not 200 -- confirmed against a live run (200
        # was rejecting valid dataset responses, see PR #217 history).
        if resp.status_code not in (200, 201):
            logger.warning("Apify indeed-scraper returned %s for %r: %s",
                           resp.status_code, query, (resp.text or "")[:300])
            return []

        items = resp.json() if resp.content else []
        jobs = []
        for item in items:
            if not isinstance(item, dict):
                continue
            jobs.append({
                "id": item.get("jobKey") or item.get("id") or item.get("url"),
                "title": _apify_text(item.get("title") or item.get("positionName")),
                "company": _apify_text(item.get("company") or item.get("companyName")),
                "location": _apify_text(item.get("location")) or location or "",
                "description": _apify_text(item.get("description") or item.get("descriptionText")),
                "url": item.get("url") or item.get("applyUrl") or item.get("externalApplyLink") or "",
                "raw": item,
            })
        return jobs
    except Exception as e:
        logger.warning("Apify indeed-scraper exception for %r/%r: %s", query, location, e)
        return []


# -------------------------
# Apify: LinkedIn (small curated batch -- LinkedIn itself throttles hard,
# see the FSPoster share-limit errors this is deliberately kept small)
# -------------------------
def query_apify_linkedin(query: str, location: Optional[str] = None, limit: int = 10) -> List[Dict]:
    """Run the curious_coder/linkedin-jobs-scraper Actor synchronously.

    Kept to a small limit by design/config (see config.yaml comment): LinkedIn
    throttles aggressively, and inflating this source just produces more
    listings than can ever be shared back to LinkedIn via FSPoster anyway.
    Cost ~$0.002/result.
    """
    if not APIFY_API_TOKEN:
        logger.debug("No APIFY_API_TOKEN set; skipping apify_linkedin")
        return []

    try:
        url = "https://api.apify.com/v2/acts/curious_coder~linkedin-jobs-scraper/run-sync-get-dataset-items"
        payload = {
            "keywords": query or "",
            "location": location or "Remote",
            "limitPerSource": limit,
        }
        resp = http_request(
            "POST", url,
            params={"token": APIFY_API_TOKEN, "timeout": 180},
            json=payload,
            timeout=190,
        )
        if resp.status_code not in (200, 201):
            logger.warning("Apify linkedin-jobs-scraper returned %s for %r: %s",
                           resp.status_code, query, (resp.text or "")[:300])
            return []

        items = resp.json() if resp.content else []
        jobs = []
        for item in items:
            if not isinstance(item, dict):
                continue
            company = _apify_text(item.get("companyName")) or _apify_text(item.get("company"))
            jobs.append({
                "id": item.get("id") or item.get("jobId") or item.get("link"),
                "title": _apify_text(item.get("title") or item.get("jobTitle")),
                "company": company,
                "location": _apify_text(item.get("location")) or location or "",
                "description": _apify_text(item.get("descriptionText") or item.get("description")),
                "url": item.get("link") or item.get("jobUrl") or item.get("url") or "",
                "raw": item,
            })
        return jobs
    except Exception as e:
        logger.warning("Apify linkedin-jobs-scraper exception for %r/%r: %s", query, location, e)
        return []


# -------------------------
# Indeed HTML parse (careful)
# -------------------------
def parse_indeed(query: str, city: Optional[str] = None, limit: int = 20) -> List[Dict]:
    try:
        base = "https://www.indeed.com/jobs"
        params = {"q": query or "", "l": city or ""}
        resp = http_request("GET", base, params=params, headers={"User-Agent": USER_AGENT})
        if resp.status_code != 200:
            logger.debug("Indeed returned %s", resp.status_code)
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        jobs = []
        for card in soup.select(".result, .jobsearch-SerpJobCard")[:limit]:
            title_el = card.select_one("h2.jobTitle, .jobTitle a, a.jobtitle")
            link = title_el.select_one("a") if title_el else card.select_one("a")
            title = title_el.get_text(strip=True) if title_el else (link.get_text(strip=True) if link else "")
            company_el = card.select_one(".company")
            location_el = card.select_one(".location")
            href = link.get("href") if link else None
            if href and not href.startswith("http"):
                href = urljoin("https://www.indeed.com", href)
            jobs.append({
                "id": None,
                "title": title,
                "company": company_el.get_text(strip=True) if company_el else "",
                "location": location_el.get_text(strip=True) if location_el else city or "",
                "description": "",
                "url": href
            })
        return jobs
    except Exception as e:
        logger.warning("Indeed parse failed: %s", e)
        return []

# -------------------------
# LinkedIn HTML parse (BEST EFFORT)
# -------------------------
def parse_linkedin(query: str, location: Optional[str] = None, limit: int = 15) -> List[Dict]:
    try:
        url = "https://www.linkedin.com/jobs/search/"
        params = {"keywords": query or "", "location": location or ""}
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("LinkedIn returned %s", resp.status_code)
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        jobs = []
        for card in soup.select(".result-card.job-result-card")[:limit]:
            title_el = card.select_one(".result-card__title") or card.select_one("h3")
            company_el = card.select_one(".result-card__subtitle") or card.select_one(".result-card__company")
            link_el = card.select_one("a.result-card__full-card-link") or card.select_one("a")
            href = link_el.get("href") if link_el else None
            title = title_el.get_text(strip=True) if title_el else ""
            company = company_el.get_text(strip=True) if company_el else ""
            jobs.append({
                "id": None,
                "title": title,
                "company": company,
                "location": location or "",
                "description": "",
                "url": href
            })
        return jobs
    except Exception as e:
        logger.warning("LinkedIn parse failed: %s", e)
        return []

# -------------------------
# Logo fetch & WP media
# -------------------------
def fetch_logo(domain: str) -> Optional[bytes]:
    """Fetch a company logo, trying several sources instead of relying on a
    single provider. Clearbit gives the best quality but only has ~40-60% of
    companies; Unavatar aggregates several providers; the Google/DuckDuckGo
    favicons are low-res but almost always resolve. Any real image is far
    better than an empty (broken) logo box on the listing, so we return the
    first source that yields a usable image."""
    if not domain:
        return None
    domain = domain.strip().lower()
    sources = (
        f"https://logo.clearbit.com/{domain}",
        f"https://unavatar.io/{domain}?fallback=false",
        f"https://icons.duckduckgo.com/ip3/{domain}.ico",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
    )
    for url in sources:
        try:
            resp = http_request("GET", url, timeout=10)
            if (resp.status_code == 200
                    and "image" in (resp.headers.get("content-type") or "")
                    and len(resp.content) > 100):
                return resp.content
        except Exception:
            continue
    return None

def generate_job_card(title: str, company: str, location: str) -> bytes:
    """Render a branded "NOW HIRING" card as a PNG, matching the visual
    design of techjobs360-seo-enhancer.php's tj360_serve_og_image() (navy
    background, blue accent bar, green NOW HIRING badge) so Instagram posts
    look consistent with the site's existing OG-image branding.

    Used as the fallback featured image whenever fetch_logo() returns
    nothing (many companies aren't in any logo provider) or returns a
    favicon too small to look presentable (16x16/32x32 stretched to fill a
    post looks broken) -- Instagram's API hard-rejects any post with no
    image at all, so every job needs *some* real image, not just a logo
    when one happens to exist.
    """
    from PIL import ImageDraw, ImageFont

    W, H = 1200, 630
    c_navy = (15, 23, 42)
    c_blue = (10, 102, 194)
    c_card = (30, 41, 59)
    c_white = (255, 255, 255)
    c_muted = (148, 163, 184)
    c_green = (34, 197, 94)

    img = Image.new("RGB", (W, H), c_navy)
    draw = ImageDraw.Draw(img)
    draw.rectangle([48, 48, W - 48, H - 48], fill=c_card)
    draw.rectangle([48, 48, W - 48, 108], fill=c_blue)

    def _font(size: int, bold: bool = False):
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        ]
        for path in candidates:
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
        return ImageFont.load_default()

    f_brand = _font(28, bold=True)
    f_tagline = _font(18)
    f_title = _font(34, bold=True)
    f_meta = _font(22)
    f_badge = _font(20, bold=True)

    draw.text((80, 130), "TECHJOBS360", font=f_brand, fill=c_blue)
    draw.text((80, 170), "Global Remote & International Tech Jobs", font=f_tagline, fill=c_muted)
    draw.rectangle([80, 210, W - 80, 212], fill=c_blue)

    # Wrap title across up to 3 lines, ~30 chars/line at this font size.
    words = (title or "Tech Job").split()
    lines, cur = [], ""
    for w in words:
        test = w if not cur else f"{cur} {w}"
        if len(test) > 34 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)

    y = 240
    for line in lines[:3]:
        draw.text((80, y), line, font=f_title, fill=c_white)
        y += 44

    meta = " · ".join(p for p in (company, location) if p)
    if meta:
        draw.text((80, y + 14), meta, font=f_meta, fill=c_muted)

    draw.rectangle([80, H - 128, 260, H - 90], fill=c_green)
    draw.text((96, H - 118), "NOW HIRING", font=f_badge, fill=c_navy)
    draw.text((280, H - 116), "Apply at techjobs360.com", font=f_meta, fill=c_muted)

    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def upload_media_to_wp(image_bytes: bytes, filename: str) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return None
    # IMPORTANT: upload via the ?rest_route= form, NOT the /wp-json/ path, for
    # the exact reason the job-listing create does (see the comment at the
    # job_manager_endpoint definition): this host's WAF 403s any write to
    # /wp-json/wp/v2/* . The direct /wp-json/wp/v2/media path this used before
    # was silently blocked on every call -- which is why featured images never
    # attached, _company_logo/_thumbnail_id stayed empty, and Instagram shares
    # failed 100% of the time with "An image/video is required". A content-type
    # header is required here because, unlike the JSON job payload, the body is
    # raw image bytes with no extension for WP to sniff.
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "png"
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "gif": "image/gif", "webp": "image/webp"}.get(ext, "image/png")
    endpoint = WP_URL.rstrip("/") + "/?rest_route=/wp/v2/media"
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": mime,
    }
    try:
        resp = wp_session().post(endpoint, headers=headers, data=image_bytes, timeout=30)
        if resp.status_code in (200, 201):
            mid = resp.json().get("id")
            logger.info("Media uploaded OK: id=%s (%s)", mid, filename)
            return mid
        logger.warning("WP media upload returned %s: %s", resp.status_code, (resp.text or "")[:200])
        return None
    except Exception as e:
        logger.warning("WP media upload failed: %s", e)
        return None


def set_featured_media(post_id: int, media_id: int) -> None:
    """Explicitly attach the featured image to an already-created listing.

    Belt-and-suspenders to setting featured_media in the create payload: on
    this host the custom job-listings REST route did not reliably persist the
    featured image from the create call (listings came back with
    featured_media=0 and empty _company_logo/_thumbnail_id even after the
    media upload was fixed). A dedicated update sets the core featured_media
    field AND the _thumbnail_id/_company_logo meta WP Job Manager's theme
    reads for the company logo, via the same ?rest_route= WAF-safe form.
    """
    if not (post_id and media_id):
        return
    url = WP_URL.rstrip("/") + f"/?rest_route=/wp/v2/job-listings/{post_id}"
    payload = {
        "featured_media": media_id,
        "meta": {"_thumbnail_id": media_id, "_company_logo": media_id},
    }
    try:
        r = wp_session().post(url, json=payload, timeout=30)
        if r.status_code in (200, 201):
            logger.info("Featured image set: post=%s media=%s", post_id, media_id)
        else:
            logger.warning("Set featured image on %s returned %s: %s",
                           post_id, r.status_code, (r.text or "")[:150])
    except Exception as e:
        logger.warning("Set featured image failed for %s: %s", post_id, e)


def publish_post(post_id: int) -> bool:
    """Flip a draft listing to 'publish'. Returns True on success.

    This is the step that fires the social auto-posters (FSPoster + the
    channel poster hook the draft->publish transition). Called only after the
    featured image is attached, so every social share goes out with the image
    already present -- the reliable, competitor-grade ordering that avoids the
    'image required' failures a publish-then-attach flow causes.
    """
    if not post_id:
        return False
    url = WP_URL.rstrip("/") + f"/?rest_route=/wp/v2/job-listings/{post_id}"
    try:
        r = wp_session().post(url, json={"status": "publish"}, timeout=PUBLISH_TIMEOUT)
        if r.status_code in (200, 201):
            logger.info("Published listing %s (image attached first)", post_id)
            return True
        logger.warning("Publish of %s returned %s: %s",
                       post_id, r.status_code, (r.text or "")[:200])
        return False
    except Exception as e:
        logger.warning("Publish of %s failed: %s", post_id, e)
        return False

# -------------------------
# Description HTML cleaner
# -------------------------
_SECTION_HEADING_RE = re.compile(
    r"^(responsibilities|requirements|qualifications|what you.{0,3}ll do"
    r"|about the role|about this role|about us|benefits|perks"
    r"|key responsibilities|basic qualifications|preferred qualifications"
    r"|minimum qualifications|why join us|what we offer|what we.{0,3}re looking for"
    r"|skills required|skills & experience|who you are|nice to have"
    r"|what you.{0,3}ll bring|what you need|our stack|tech stack"
    r"|job requirements|role requirements|job summary|overview"
    r"|the role|the team|compensation|equal opportunity)\s*:?\s*$",
    re.IGNORECASE,
)

_ABOUT_INTRO_RE = re.compile(
    r"^About\s+([A-Z][A-Za-z0-9&.,'’-]*(?:\s+[A-Z][A-Za-z0-9&.,'’-]*){0,5})\b"
)


def _normalize_company_token(name: str) -> str:
    folded = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r'[^a-z0-9]', '', folded.lower())


def _about_intro_mismatches_company(text: str, company: str) -> bool:
    """True if a leading "About <Other Company>" paragraph names a company
    that isn't this listing's employer — a sign the description text was
    cross-contaminated with a different job's "About us" boilerplate (seen on
    aggregator-sourced listings where two postings sit back to back on the
    source page and the wrong company's blurb gets attached)."""
    if not company:
        return False
    m = _ABOUT_INTRO_RE.match(text.strip())
    if not m:
        return False
    named = _normalize_company_token(m.group(1))
    ours = _normalize_company_token(company)
    if not named or not ours:
        return False
    return named not in ours and ours not in named


def clean_description_html(raw: str, company: str = "") -> str:
    """
    Normalize job description for clean rendering.
    - Converts plain-text to <p> paragraphs
    - Upgrades standalone section labels to <h3> headings
    - Strips whole-paragraph <strong> wrappers that cause bold blocks
    - Removes redundant "Job Description:" prefix
    - Drops a leading "About <Company>" paragraph naming a different company
    """
    if not raw:
        return ""

    has_tags = bool(re.search(r'<[a-zA-Z]', raw))

    if not has_tags:
        paras = [p.strip() for p in re.split(r'\n{2,}', raw) if p.strip()]
        if paras and _about_intro_mismatches_company(paras[0], company):
            paras = paras[1:]
        parts: List[str] = []
        for para in paras:
            if _SECTION_HEADING_RE.match(para):
                parts.append(f'<h3 class="tjobs-section-h">{para.rstrip(":")}</h3>')
            else:
                inner = para.replace('\n', '<br>')
                parts.append(f'<p>{inner}</p>')
        return '\n'.join(parts) if parts else ""

    soup = BeautifulSoup(raw, 'html.parser')

    # Unwrap <strong> that wraps the entire content of a block element
    for tag in soup.find_all(['p', 'li', 'td']):
        real_children = [c for c in tag.children if not (isinstance(c, str) and not c.strip())]
        if len(real_children) == 1 and getattr(real_children[0], 'name', None) == 'strong':
            real_children[0].unwrap()

    # Strip leading "Job Description:" artefact from first paragraph
    first_p = soup.find('p')
    if first_p:
        txt = first_p.get_text()
        cleaned = re.sub(r'^Job\s+Description\s*:\s*', '', txt, flags=re.IGNORECASE).strip()
        if cleaned != txt:
            if cleaned:
                first_p.string = cleaned
            else:
                first_p.decompose()

    # Drop a leading "About <Other Company>" paragraph that doesn't name this
    # listing's employer (re-fetch: the prefix strip above may have replaced
    # or decomposed the original first <p>).
    first_p = soup.find('p')
    if first_p and _about_intro_mismatches_company(first_p.get_text(), company):
        first_p.decompose()

    # Upgrade lone section labels inside <p> to <h3>
    for p in soup.find_all('p'):
        txt = p.get_text().strip()
        if _SECTION_HEADING_RE.match(txt):
            h3 = soup.new_tag('h3', attrs={'class': 'tjobs-section-h'})
            h3.string = txt.rstrip(':')
            p.replace_with(h3)

    return str(soup)


def _tag_source(jobs: List[Dict], source_label: str) -> List[Dict]:
    """Stamp each job with the config source type (e.g. "jsearch", "adzuna:us")
    it was fetched from, so posts can be traced back to their origin in WP."""
    for job in jobs:
        job["source"] = source_label
    return jobs


# -------------------------
# Post to WordPress
# -------------------------
# Publishing on this shared host routinely takes longer than 30s (the publish
# request fires inline channel-poster notifications and WPJM save hooks). A
# client timeout shorter than the server's real work time is what created the
# live duplicate clusters: the client gave up and retried while WP was still
# finishing the insert, so every retry minted another copy — and because PHP
# aborts when it notices the disconnect, those copies were half-written (post
# inserted, meta/terms/logo never saved → the literal "Company" cards). See
# repair_half_posted_jobs.py for cleaning up the ones that already exist.
PUBLISH_TIMEOUT = 90

# ── Run-frequency guards ─────────────────────────────────────────────────────
# Limit how often idempotent startup routines hit the WP REST API. Each
# guard writes a tiny lock file in /tmp; subsequent calls within the window
# return early so the API isn't hammered on every scheduled run.

def _should_skip_with_guard(name: str, max_age_hours: float) -> bool:
    lock_path = f"/tmp/tj360_guard_{name}"
    try:
        if time.time() - os.path.getmtime(lock_path) < max_age_hours * 3600:
            return True
    except FileNotFoundError:
        pass
    try:
        with open(lock_path, "w") as _f:
            _f.write(str(time.time()))
    except OSError:
        pass
    return False


# ── Salary extraction from description text ───────────────────────────────────
_SALARY_RE = re.compile(
    r'(?:USD|GBP|EUR|INR|AUD|CAD|\$|£|€|₹)\s*'
    r'(\d{1,3}(?:,\d{3})*|\d+)([kK])?\b'
    r'(?:\s*[-–—to]+\s*(?:USD|GBP|EUR|INR|AUD|CAD|\$|£|€|₹)?\s*'
    r'(\d{1,3}(?:,\d{3})*|\d+)([kK])?\b)?',
    re.IGNORECASE,
)
_CURRENCY_SYMBOLS = {'$': 'USD', '£': 'GBP', '€': 'EUR', '₹': 'INR'}


def _extract_salary_from_text(text: str) -> Optional[Dict]:
    """Extract an annual salary range from free-form description text.

    Only extracts figures that look clearly annual (≥ $20k). Returns a dict
    with min, max (annualised ints) and currency, or None.
    """
    if not text:
        return None
    seen = text[:3000]
    for m in _SALARY_RE.finditer(seen):
        full = m.group(0)
        lo_s, lo_k, hi_s, hi_k = m.group(1), m.group(2), m.group(3), m.group(4)
        if not lo_s:
            continue
        def _parse(s, k):
            v = float(s.replace(',', ''))
            return v * 1000 if k else v
        lo_val = _parse(lo_s, lo_k)
        hi_val = _parse(hi_s, hi_k) if hi_s else lo_val
        # Plausibility: $20k–$10M annual
        if lo_val < 20_000 or lo_val > 10_000_000:
            continue
        if hi_val < lo_val:
            hi_val = lo_val
        # Detect currency from the full match prefix character
        cur_char = full.lstrip()[:1]
        currency = _CURRENCY_SYMBOLS.get(cur_char, 'USD')
        return {"min": int(lo_val), "max": int(hi_val), "currency": currency}
    return None


def _find_job_listing_by_slug(sess: requests.Session, slug: str) -> Optional[int]:
    """Return the post ID of an existing job_listing with this slug, else None.

    Used to make posting idempotent: before (and instead of) retrying a
    publish whose response we never saw — timeout, connection reset, 5xx from
    a proxy in front of a completed request — check whether WP actually
    created the post. Retrying blind is how duplicates get minted.
    """
    try:
        r = sess.get(
            WP_URL.rstrip("/") + "/?rest_route=/wp/v2/job-listings",
            params={"slug": slug, "status": "publish,draft,pending",
                    "_fields": "id,slug"},
            timeout=30,
        )
        if r.status_code == 200:
            arr = r.json()
            if isinstance(arr, list) and arr:
                return arr[0].get("id")
    except Exception as e:
        logger.debug("Slug lookup failed for %r: %s", slug, e)
    return None


def _repair_partial_post(sess: requests.Session, post_id: int, payload: Dict) -> None:
    """Re-send meta/terms/media to a post that may have been created by an
    aborted request (client disconnect mid-request skips everything WP writes
    after the post insert: WPJM meta, taxonomy terms, featured media). The
    update is idempotent, so repairing an already-complete post is harmless."""
    fixup = {k: payload[k] for k in
             ("meta", "job-types", "job-categories", "job_listing_region",
              "featured_media", "excerpt")
             if k in payload}
    if not fixup:
        return
    try:
        r = sess.post(
            WP_URL.rstrip("/") + f"/?rest_route=/wp/v2/job-listings/{post_id}",
            json=fixup, timeout=PUBLISH_TIMEOUT,
        )
        if r.status_code == 200:
            logger.info("Repaired meta/terms on existing post %s", post_id)
        else:
            logger.warning("Repair of post %s returned %s: %s",
                           post_id, r.status_code, (r.text or "")[:200])
    except Exception as e:
        logger.warning("Repair of post %s failed: %s", post_id, e)


def post_to_wp(job: Dict, continent_id: str, country_code: str, posting_cfg: Dict,
               status_override: Optional[str] = None) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials; cannot post.")
        return None

    # WP Job Manager registers the REST base as "job-listings" (plural, hyphen).
    # IMPORTANT: create via the ?rest_route= form, NOT the /wp-json/ path. The
    # host WAF returns 403 Forbidden on POSTs to /wp-json/wp/v2/job-listings,
    # which was silently dropping ~97% of jobs into the regular-posts fallback —
    # they showed up as "Uncategorized" blog posts at /slug/ URLs, absent from
    # the /jobs/ search and the job-categories. The ?rest_route= form routes
    # through index.php and isn't matched by the WAF (the same evasion every
    # backfill script uses for job-listing writes). The direct /wp-json path is
    # kept as a secondary attempt for setups without that WAF rule.
    job_manager_endpoint = WP_URL.rstrip("/") + "/?rest_route=/wp/v2/job-listings"
    job_manager_endpoint_direct = WP_URL.rstrip("/") + "/wp-json/wp/v2/job-listings"

    title = job.get("title") or "Job"
    # Truncate titles > 100 chars — prevents card overflow; very long titles are usually spam
    if len(title) > 100:
        title = title[:97].rsplit(' ', 1)[0] + '...'
    company = job.get("company") or ""
    location = job.get("location") or ""
    apply_url = job.get("url") or ""
    description_raw = job.get("description") or ""
    cls = job.get("_classification") or {}
    skills = cls.get("skills") or []
    work_type = cls.get("work_type") or ""
    seniority = cls.get("seniority") or ""
    # status_override lets the caller create the listing as a draft first (so
    # the featured image can be attached before it goes live), then flip it to
    # publish in a separate step. This is what guarantees the social auto-poster
    # (FSPoster / the channel poster) sees the image at share time -- they fire
    # on the draft->publish transition, by which point the image is already set.
    post_status = status_override or (posting_cfg.get("post_status", "draft") if posting_cfg else "draft")
    # Compute role early so content (internal links) and category IDs share the same value.
    role_key = cls.get("role") or "other"
    role_label = ROLE_CATEGORY_LABELS.get(role_key) or DEFAULT_JOB_CATEGORY_NAME

    # SEO-friendly slug: title + company, no location (avoids duplicate slugs for remote roles)
    slug = slugify(f"{title}-{company}")[:180]

    # Clean and structure the description HTML
    description_html = clean_description_html(description_raw, company)

    # Plain-text excerpt for meta description (160 chars, no HTML)
    plain_desc = re.sub(r'<[^>]+>', ' ', description_html)
    plain_desc = re.sub(r'\s+', ' ', plain_desc).strip()
    excerpt = plain_desc[:157].rsplit(' ', 1)[0] + '...' if len(plain_desc) > 157 else plain_desc

    # Social-media summary (used by FSPoster via the fsp_summary custom field):
    # no URLs/emails, skips generic lead-ins, longer than the SEO excerpt so the
    # post reads like a description rather than a fragment.
    social_src = re.sub(r'https?://\S+|\S+@\S+\.\S+', '', plain_desc)
    social_src = re.sub(
        r'^(About (the )?(role|job|company|team|us)|Job Description|Overview|Description|Summary)[:\s\-–—]+',
        '', social_src, flags=re.IGNORECASE)
    social_src = re.sub(r'\s+', ' ', social_src).strip()
    social_summary = (social_src[:237].rsplit(' ', 1)[0] + '…') if len(social_src) > 237 else social_src

    # Listings expire after a fixed window so stale roles drop out of the search
    # index: the SEO-enhancer plugin noindexes any job past _job_expires, and the
    # cleanup workflow can delete them. Without an expiry, jobs stay indexed forever.
    expiry_days = int((posting_cfg or {}).get("job_expiry_days") or 30)
    posted_dt = datetime.utcnow()
    date_posted = posted_dt.strftime("%Y-%m-%d")
    valid_through = (posted_dt + timedelta(days=expiry_days)).strftime("%Y-%m-%d")

    # Location → WP job_listing_region term (country read from the location
    # string, else Remote/Global, else the continent being processed). Computed
    # here, before the badges below, so the header-card region badge names the
    # same place as the official taxonomy term — previously it always named
    # whichever continent's query list happened to surface the job (a generic
    # query like "manufacturing engineer" run under the Africa query batch can
    # return an India-based listing; every such job was mislabelled "Africa").
    region_slug, region_name = classify_region(location, continent_id, work_type == "remote")

    # Header card badges — joined with a space so a badge never visually fuses
    # with its neighbour if the theme's CSS ever overrides the .tjobs-badges gap.
    badge_list: List[str] = []
    if location:
        badge_list.append(f'<span class="tjobs-badge tjobs-loc">&#128205; {location}</span>')
    if work_type == "remote":
        badge_list.append('<span class="tjobs-badge tjobs-remote">Remote</span>')
    elif work_type == "hybrid":
        badge_list.append('<span class="tjobs-badge tjobs-hybrid">Hybrid</span>')
    if seniority:
        badge_list.append(f'<span class="tjobs-badge tjobs-level">{seniority.title()}</span>')
    if region_name and region_name.lower() not in location.lower():
        badge_list.append(f'<span class="tjobs-badge tjobs-region">{region_name}</span>')
    badges = " ".join(badge_list)

    # Skills tags
    skills_html = ""
    if skills:
        tags = "".join(f'<span class="tjobs-skill">{s}</span>' for s in skills[:8])
        skills_html = f'<div class="tjobs-skills">{tags}</div>'

    # Apply CTA block (at bottom)
    apply_html = ""
    if apply_url:
        apply_html = (
            f'<div class="tjobs-apply-cta">'
            f'<p class="tjobs-apply-msg">Ready to apply? Click below to view the full job posting on the company\'s website.</p>'
            f'<a href="{apply_url}" target="_blank" rel="noopener nofollow" class="tjobs-apply-btn">'
            f'Apply for this Position &#8594;'
            f'</a>'
            f'</div>'
        )

    # Inline CSS — scoped to .tjobs-* so it never collides with theme or other plugins.
    inline_css = (
        '<style id="tjobs360-styles">'
        # Header card
        '.tjobs-header-card{padding:1.1rem 1.25rem;background:#f8faff;border-left:4px solid #1a73e8;'
        'border-radius:0 6px 6px 0;margin:0 0 1.5rem}'
        '.tjobs-company-name{font-size:1.1rem;font-weight:700;color:#0f172a;margin:0 0 .6rem}'
        '.tjobs-badges{display:flex;flex-wrap:wrap;gap:.4rem}'
        # Badges
        '.tjobs-badge{display:inline-flex;align-items:center;padding:3px 11px;border-radius:20px;'
        'font-size:.78rem;font-weight:600;letter-spacing:.03em;line-height:1.6}'
        '.tjobs-loc{background:#f0f4ff;color:#374151}'
        '.tjobs-remote{background:#d1fae5;color:#065f46}'
        '.tjobs-hybrid{background:#fef9c3;color:#713f12}'
        '.tjobs-level{background:#ede9fe;color:#5b21b6}'
        '.tjobs-region{background:#e8f0fe;color:#1a73e8}'
        # Skills
        '.tjobs-skills{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 1.75rem}'
        '.tjobs-skill{background:#ecfdf5;color:#065f46;padding:4px 12px;border-radius:20px;'
        'font-size:.78rem;font-weight:600;letter-spacing:.02em}'
        # Description typography — explicit font-weight:400 overrides any theme bold default
        '.tjobs-description{color:#374151;font-size:.97rem;line-height:1.85;margin:0 0 2rem}'
        '.tjobs-description p{font-weight:400!important;color:#374151;line-height:1.85;margin:0 0 1rem}'
        '.tjobs-description li{font-weight:400!important;margin:.35rem 0}'
        '.tjobs-description ul,.tjobs-description ol{padding-left:1.5rem;margin:.5rem 0 1rem}'
        '.tjobs-description h3.tjobs-section-h{font-size:1.05rem;font-weight:700;color:#111827;'
        'margin:1.75rem 0 .5rem;padding-bottom:.35rem;border-bottom:2px solid #e5e7eb}'
        '.tjobs-description h2{font-size:1.15rem;font-weight:700;color:#111827;'
        'margin:1.75rem 0 .6rem;padding-bottom:.35rem;border-bottom:2px solid #e5e7eb}'
        '.tjobs-description img{max-width:100%;height:auto;border-radius:6px}'
        # Apply CTA
        '.tjobs-apply-cta{background:linear-gradient(135deg,#eff6ff,#f0fdf4);border:1px solid #bfdbfe;'
        'border-radius:12px;padding:1.5rem;margin:2rem 0 1rem}'
        '.tjobs-apply-msg{font-size:.9rem;color:#374151;font-weight:400!important;margin:0 0 1rem}'
        '.tjobs-apply-btn{display:inline-block;background:#1a73e8;color:#fff!important;'
        'padding:13px 32px;border-radius:6px;text-decoration:none!important;font-size:1rem;'
        'font-weight:700;letter-spacing:.02em;transition:background .2s,transform .1s;'
        'box-shadow:0 2px 8px rgba(26,115,232,.25)}'
        '.tjobs-apply-btn:hover{background:#1558b0!important;transform:translateY(-1px)}'
        # tj360-* flex order fix (WP Automation Pro posts: apply box sits before description in HTML)
        '.tj360-job-detail{display:flex!important;flex-direction:column!important}'
        '.tj360-quick-facts{order:1!important}'
        '.tj360-description{order:2!important}'
        '.tj360-apply-box{order:3!important;margin:2rem 0 1rem!important}'
        # Mobile
        '@media(max-width:768px){'
        '.tjobs-header-card{padding:.85rem 1rem}'
        '.tjobs-apply-btn{display:block;text-align:center;padding:14px;border-radius:8px}'
        '.tj360-apply-btn{display:block!important;text-align:center!important;padding:14px!important}'
        '.tjobs-description{font-size:.93rem;line-height:1.75}}'
        # Dark mode: the site toggles [data-theme="dark"] (page bg #0f172a).
        # Recolor text/cards so this post stays readable; light mode untouched.
        '[data-theme="dark"] .tjobs-header-card{background:#1e293b;border-left-color:#3b82f6}'
        '[data-theme="dark"] .tjobs-company-name,'
        '[data-theme="dark"] .tjobs-description h2,'
        '[data-theme="dark"] .tjobs-description h3.tjobs-section-h{color:#f1f5f9;border-bottom-color:#334155}'
        '[data-theme="dark"] .tjobs-description,'
        '[data-theme="dark"] .tjobs-description p,'
        '[data-theme="dark"] .tjobs-description li{color:#cbd5e1!important}'
        '[data-theme="dark"] .tjobs-apply-cta{background:#1e293b;border-color:#334155}'
        '[data-theme="dark"] .tjobs-apply-msg{color:#cbd5e1!important}'
        '[data-theme="dark"] .tjobs-loc{background:#334155;color:#e2e8f0}'
        '[data-theme="dark"] .tjobs-region{background:#1e3a5f;color:#bfdbfe}'
        '[data-theme="dark"] .tjobs-skill{background:#064e3b;color:#a7f3d0}'
        # Company-logo alignment safety-net: WP Job Manager prints
        # <img class="company_logo" src> with an EMPTY src when a listing has no
        # _company_logo, which renders as a broken box and knocks the company
        # header out of alignment. Hide the empty image and keep the header row
        # aligned; real logos (with a src) are untouched.
        '.single_job_listing .company{display:flex;align-items:center;gap:14px}'
        '.single_job_listing .company .company_logo:not([src]),'
        '.single_job_listing .company .company_logo[src=""],'
        'img.company_logo:not([src]),img.company_logo[src=""]{display:none!important}'
        # Internal links
        '.tjobs-related-links{font-size:.85rem;margin:1.5rem 0 .5rem;color:#64748b}'
        '.tjobs-related-links a{color:#1a73e8;text-decoration:none}'
        '.tjobs-related-links a:hover{text-decoration:underline}'
        '</style>'
    )

    # Internal linking — passes PageRank to role category archives + company search
    _related_parts: List[str] = []
    if role_key != "other":
        _role_slug = ROLE_CATEGORY_SLUGS.get(role_key, "")
        if _role_slug:
            _related_parts.append(
                f'<a href="/job-category/{_role_slug}/">Browse more {role_label} jobs →</a>'
            )
    if company:
        _related_parts.append(
            f'<a href="/jobs/?search={quote(company)}">See all {company} jobs →</a>'
        )
    related_links_html = ""
    if _related_parts:
        related_links_html = (
            f'<p class="tjobs-related-links">'
            + " &nbsp;·&nbsp; ".join(_related_parts)
            + "</p>"
        )

    content = (
        f'{inline_css}\n'
        f'<div class="tjobs-header-card">'
        f'<div class="tjobs-company-name">{company}</div>'
        f'<div class="tjobs-badges">{badges}</div>'
        f'</div>\n'
        f'{skills_html}\n'
        f'<div class="tjobs-description">{description_html}</div>\n'
        f'{apply_html}'
        f'{related_links_html}'
    )

    # Detect employment type → WP Job Manager taxonomy term ID
    job_type_id = _job_type_id(job)

    # Classification → WP job-categories term IDs. Every job is filed under a
    # role category (Backend, Data, … or the default "Other Tech" bucket when no
    # specific role matches, so nothing is ever left "Uncategorized") AND, when
    # it's an early-career listing, under the experience-level categories the
    # homepage advertises (Fresher / Off-Campus).
    category_ids: List[int] = []
    role_key = cls.get("role") or "other"
    role_label = ROLE_CATEGORY_LABELS.get(role_key) or DEFAULT_JOB_CATEGORY_NAME
    rid = _get_or_create_job_category_id(role_label, ROLE_CATEGORY_SLUGS.get(role_key))
    if rid:
        category_ids.append(rid)
    for term_name, term_slug in seniority_category_terms(title, description_raw, seniority):
        sid = _get_or_create_job_category_id(term_name, term_slug)
        if sid and sid not in category_ids:
            category_ids.append(sid)

    # job_listing_region term IDs (region_slug/region_name were computed above,
    # alongside the header-card badge, so both stay in sync).
    region_ids: List[int] = []
    if region_name:
        reg_id = _get_or_create_region_id(region_name, region_slug)
        if reg_id:
            region_ids.append(reg_id)

    # ── Smart-filter meta (powers techjobs360-smart-filters.php) ─────────────
    # Fast, queryable copies of the dimensions candidates filter by. The plugin
    # reads these directly via meta_query instead of re-parsing the rendered
    # card HTML, so faceted search stays cheap. Every value is optional: a job
    # missing one simply won't appear under that facet option (the facet hides
    # itself entirely until at least one job carries it).
    filter_meta: Dict[str, object] = {}

    # Work mode: remote / hybrid / onsite. classify_job only distinguishes
    # remote vs onsite, so re-check the text for "hybrid" here.
    wt_txt = f"{title} {description_raw}".lower()
    if work_type == "hybrid" or "hybrid" in wt_txt:
        filter_meta["_tj_work_mode"] = "hybrid"
    elif work_type == "remote" or "remote" in wt_txt or "work from home" in wt_txt:
        filter_meta["_tj_work_mode"] = "remote"
    else:
        filter_meta["_tj_work_mode"] = "onsite"

    # Experience bucket: fresher / junior / mid / senior. Fresher wins over
    # junior — an entry-level role is what a fresher searches for even when the
    # listing also reads as "junior" — reusing the same fresher detection that
    # files the job under the "fresher" category above.
    is_fresher = any(slug == "fresher"
                     for _n, slug in seniority_category_terms(title, description_raw, seniority))
    if is_fresher:
        filter_meta["_tj_seniority"] = "fresher"
    elif seniority in ("junior", "mid", "senior"):
        filter_meta["_tj_seniority"] = seniority

    # Salary (only when JSearch disclosed it), annualised so the "Salary
    # disclosed" facet and any future range filter compare like for like.
    _raw = job.get("raw") if isinstance(job.get("raw"), dict) else {}
    _sal_min = _annualise_salary(_raw.get("job_min_salary"), _raw.get("job_salary_period"))
    _sal_max = _annualise_salary(_raw.get("job_max_salary"), _raw.get("job_salary_period"))
    if _sal_min:
        filter_meta["_tj_salary_min"] = _sal_min
    if _sal_max:
        filter_meta["_tj_salary_max"] = _sal_max
    if _raw.get("job_salary_currency"):
        filter_meta["_tj_salary_currency"] = str(_raw.get("job_salary_currency"))[:8]

    # Salary fallback: extract from description text when JSearch didn't disclose it
    if not filter_meta.get("_tj_salary_min"):
        _sal_text = _extract_salary_from_text(description_raw)
        if _sal_text:
            filter_meta.setdefault("_tj_salary_min", _sal_text["min"])
            filter_meta.setdefault("_tj_salary_max", _sal_text["max"])
            filter_meta.setdefault("_tj_salary_currency", _sal_text["currency"])

    # Employment type for schema.org (read by rankmath-job-fix.php)
    _ET_MAP = {2: "FULL_TIME", 3: "PART_TIME", 248: "CONTRACTOR",
               5: "CONTRACTOR", 6: "INTERN", 4: "TEMPORARY", 51: "FULL_TIME"}
    filter_meta["_tj_employment_type"] = _ET_MAP.get(job_type_id, "FULL_TIME")

    # WP Job Manager payload
    job_manager_payload = {
        "title": title,
        "content": content,
        "excerpt": excerpt,
        "slug": slug,
        "status": post_status,
        "job-types": [job_type_id],
        "meta": {
            "_company_name": company,
            "_job_location": location,
            "_application": apply_url,
            "_job_expires": valid_through,
            "_filled": "0",
            "_job_source": job.get("source") or "",
            # Content fingerprint (see job_fingerprint in this file). Written on
            # every post so a future WP-side dedup lookup can catch duplicates
            # even after posted_jobs.json is rotated or lost.
            "_job_fingerprint": job.get("_fingerprint") or "",
            # Public aliases read by FSPoster templates ({custom_field_fsp_*}).
            # Registered for REST by the FSPoster-WJM bridge plugin; silently
            # ignored by WordPress if the bridge is not installed.
            "fsp_employer": company,
            "fsp_location": location or "Remote",
            "fsp_apply_url": apply_url,
            "fsp_summary": social_summary,
        }
    }
    job_manager_payload["meta"].update(filter_meta)

    if job.get("_featured_media_id"):
        media_id = job.get("_featured_media_id")
        job_manager_payload["featured_media"] = media_id
        # WP Job Manager renders the listing logo from the _company_logo meta
        # (an attachment ID), NOT the post's featured image. Without it the
        # theme prints <img class="company_logo" src> with an empty src, which
        # shows as a broken box and knocks the company header out of alignment
        # on every scraped job. Set _company_logo (and _thumbnail_id) so the
        # uploaded logo actually displays and the header stays aligned.
        job_manager_payload["meta"]["_company_logo"] = media_id
        job_manager_payload["meta"]["_thumbnail_id"] = media_id

    if category_ids:
        job_manager_payload["job-categories"] = category_ids
    if region_ids:
        job_manager_payload["job_listing_region"] = region_ids

    sess = wp_session()

    # Try WP Job Manager: WAF-safe ?rest_route= form first, then the direct
    # /wp-json path.
    #
    # rest_route is retried on transient failures (timeouts, connection errors,
    # 5xx) before moving on — a momentary host hiccup here used to fall straight
    # through to wp-json, which the WAF always 403s.
    #
    # A 4xx here most often means a slug collision (two scraped listings with
    # the same title+company — very common for generic titles like "Project
    # Manager"): WP Job Manager's own slug-uniquing sometimes 400s instead of
    # silently suffixing on this host. So a 4xx gets exactly one more attempt
    # with a de-duplicated slug before giving up — cheap, and it resolves the
    # single largest cause of jobs previously falling through to the
    # regular-post fallback below.
    last_body = ""
    for retry in range(3):
        try:
            resp = sess.post(job_manager_endpoint, json=job_manager_payload, timeout=PUBLISH_TIMEOUT)
            if resp.status_code == 201:
                logger.info("Posted to WP Job Manager (rest_route): %s", title)
                return resp.json().get("id")
            last_body = (resp.text or "")[:300]
            if resp.status_code < 500:
                logger.warning("WP Job Manager (rest_route) returned %s for %r — body: %s",
                               resp.status_code, title, last_body)
                break
            logger.warning("WP Job Manager (rest_route) returned %s for %r (retry %d/3)",
                           resp.status_code, title, retry + 1)
        except Exception as e:
            logger.warning("WP Job Manager (rest_route) post exception for %r (retry %d/3): %s",
                           title, retry + 1, e)
        # A timeout / connection error / 5xx does NOT mean the post wasn't
        # created — on this host it usually means WP was still working (or a
        # proxy dropped the response) when the client gave up, and blind
        # retries then mint duplicate listings. Check by slug before retrying;
        # if the post exists, re-send meta/terms (the aborted request may have
        # skipped them) and report success.
        existing_id = _find_job_listing_by_slug(sess, slug)
        if existing_id:
            logger.info("Post already exists after failed attempt (id=%s) — repairing instead of retrying: %s",
                        existing_id, title)
            _repair_partial_post(sess, existing_id, job_manager_payload)
            return existing_id
        if retry < 2:
            time.sleep(2 * (retry + 1))

    if last_body:
        deduped_slug = f"{slug}-{random.getrandbits(24):06x}"[:180]
        job_manager_payload["slug"] = deduped_slug
        try:
            resp = sess.post(job_manager_endpoint, json=job_manager_payload, timeout=PUBLISH_TIMEOUT)
            if resp.status_code == 201:
                logger.info("Posted to WP Job Manager (rest_route, de-duplicated slug): %s", title)
                return resp.json().get("id")
            logger.warning("WP Job Manager (rest_route, de-duplicated slug) returned %s for %r — body: %s",
                           resp.status_code, title, (resp.text or "")[:300])
        except Exception as e:
            logger.warning("WP Job Manager (rest_route, de-duplicated slug) post exception for %r: %s", title, e)
            existing_id = _find_job_listing_by_slug(sess, deduped_slug)
            if existing_id:
                logger.info("De-dup-slug post already exists (id=%s) — repairing: %s", existing_id, title)
                _repair_partial_post(sess, existing_id, job_manager_payload)
                return existing_id

    try:
        resp = sess.post(job_manager_endpoint_direct, json=job_manager_payload, timeout=PUBLISH_TIMEOUT)
        if resp.status_code == 201:
            logger.info("Posted to WP Job Manager (wp-json): %s", title)
            return resp.json().get("id")
        logger.warning("WP Job Manager (wp-json) returned %s for %r — body: %s",
                       resp.status_code, title, (resp.text or "")[:200])
    except Exception as e:
        logger.warning("WP Job Manager (wp-json) post exception for %r: %s", title, e)
        existing_id = _find_job_listing_by_slug(sess, job_manager_payload.get("slug") or slug)
        if existing_id:
            logger.info("Post exists after wp-json exception (id=%s) — repairing: %s", existing_id, title)
            _repair_partial_post(sess, existing_id, job_manager_payload)
            return existing_id

    # No regular-post fallback: creating one produces an "Uncategorized" blog
    # post at a bare /slug/ URL, absent from /jobs/ search and job-categories,
    # with none of the WPJM meta — a worse outcome than simply skipping this
    # job for this run (it will very likely post fine on the next scheduled
    # run, e.g. once the underlying validation error or transient host issue
    # clears). See migrate_uncategorized_jobs.py for cleaning up any that
    # already exist from before this fallback was removed.
    logger.error("Giving up on posting %r as a job_listing after all retries; skipping "
                 "(NOT falling back to a regular post) — last error body: %s", title, last_body)
    return None

# -------------------------
# Simple AI classification
# -------------------------
SENIORITY_KEYWORDS = {
    "senior": ["senior", "lead", "principal", "sr.", "staff"],
    "mid": ["mid", "experienced"],
    "junior": ["junior", "jr.", "entry", "associate", "graduate", "fresher", "freshers",
               "off campus", "off-campus", "campus hiring", "campus drive",
               "trainee", "no experience required", "0-1 years", "0-2 years"]
}
# Role keyword sets for classify_job(). Kept in sync with the daily
# categorise-live-jobs.yml workflow so a freshly-scraped job and the live
# re-categorisation pass agree on the same job-category slug (no churn).
# Phrases are intentionally specific ("java developer", not bare "java") so a
# description that merely *mentions* a language doesn't mis-file the role; the
# broad "software" catch-all + the guaranteed default below cover the long tail.
ROLE_KEYWORDS = {
    "genai": ["genai", "generative ai", "agentic ai", "ai engineer", "llm", "large language model", "rag", "prompt engineer", "forward deployed engineer"],
    "data_engineering": ["data engineer", "data engineering", "etl", "elt", "airflow", "dbt", "spark", "data pipeline", "data warehouse", "analytics engineer"],
    "data": ["data scientist", "machine learning", "ml engineer", "applied scientist", "research scientist", "computer vision", "nlp", "data analyst", "business intelligence", "bi engineer", "bi developer"],
    "security": ["cybersecurity", "security engineer", "security analyst", "application security", "appsec", "soc analyst", "penetration tester", "product security", "infosec", "privacy engineer"],
    "devops": ["devops", "site reliability", "sre", "platform engineer", "infrastructure engineer", "cloud engineer", "cloud architect", "solutions architect", "solution architect", "delivery solutions architect", "resident solutions architect", "kubernetes", "terraform", "ci/cd"],
    "fullstack": ["full stack", "full-stack", "fullstack"],
    "backend": ["backend", "back-end", "back end", "api engineer", "server-side", "java developer", "python developer", "golang developer", "node.js developer", "ruby developer", "php developer"],
    "frontend": ["frontend", "front-end", "front end", "react developer", "angular developer", "vue developer", "javascript developer", "typescript developer", "ui engineer", "shopify developer"],
    "mobile": ["ios developer", "android developer", "mobile developer", "react native", "flutter developer", "swift developer", "kotlin developer"],
    "qa": ["qa engineer", "qa analyst", "qa manager", "quality assurance", "quality engineer", "software test engineer", "test engineer", "sdet", "qa automation", "test automation", "automation tester", "development test"],
    "mechanical": ["mechanical engineer", "mechanical engineering", "robotics engineer", "aerospace engineer", "automotive engineer", "solidworks", "autocad", "hvac", "thermal engineering"],
    "electrical": ["electrical engineer", "electrical engineering", "electronics engineer", "control systems engineer", "circuit design", "pcb design", "power systems"],
    "civil": ["civil engineer", "civil engineering", "structural engineer", "construction engineer", "civil structural"],
    "manufacturing": ["manufacturing engineer", "production engineer", "production engineering", "industrial engineer", "chemical engineer", "process engineer", "maintenance engineer", "methodes maintenance", "assembly", "six sigma", "lean manufacturing"],
    "hardware": ["hardware engineer", "embedded software engineer", "embedded systems", "firmware engineer", "firmware", "fpga", "asic"],
    "design": ["ux designer", "ui designer", "ui/ux designer", "ux/ui designer", "product designer", "interaction designer", "visual designer", "graphic designer", "web designer", "ux researcher", "design lead", "figma"],
    "engineering_management": ["engineering manager", "engineering management", "head of engineering", "director of engineering", "engineering director", "vp of engineering", "vp engineering"],
    "project_management": ["project manager", "project management", "programme manager", "program manager", "program management", "programme management", "technical program manager", "technical programme manager", "technical product manager", "product manager", "product owner", "scrum master", "pmp", "pmo", "delivery manager", "delivery lead"],
    "software": ["software engineer", "software developer", "software architect", "web developer", "web engineer", "application developer", "application engineer", "aem engineer", "gtm engineer", "sap consultant", "s/4hana", "developer", "programmer"],
}

# Tie-break order for classify_job(): most-specific role first, the broad
# "software" catch-all last. When two roles score equally the earlier one wins,
# so "Backend Developer" files under Backend rather than the generic Software
# Engineering bucket, and "Engineering Manager" beats Project Management.
ROLE_PRIORITY = [
    "genai", "data_engineering", "data", "security", "devops",
    "engineering_management", "fullstack", "backend", "frontend", "mobile", "qa",
    "mechanical", "electrical", "civil", "manufacturing", "hardware", "design",
    "project_management", "software",
]

# A role must score at least this much to be assigned; below it the job falls
# through to the default category instead of a wrong specific one.
MIN_ROLE_SCORE = 3

# WP Job Manager job-type term IDs (from /wp-json/wp/v2/job-types)
_JOB_TYPE_IDS = {
    "full_time": 2, "full-time": 2, "fulltime": 2, "permanent": 2, "full time": 2,
    "part_time": 3, "part-time": 3, "parttime": 3, "part time": 3,
    "contract": 248, "contractor": 248, "fixed_term": 248, "fixed-term": 248,
    "freelance": 5, "freelancer": 5,
    "internship": 6, "intern": 6, "graduate": 6, "trainee": 6, "apprenticeship": 6,
    "temporary": 4, "temp": 4, "seasonal": 4,
    "remote": 51,
}

def _job_type_id(job: Dict) -> int:
    """Return WP Job Manager job-type term ID from job data. Defaults to Full Time (2)."""
    raw = job.get("raw") or {}
    for field in ("job_type", "employment_type", "contractType", "contract_type",
                  "jobType", "type", "employment", "contract"):
        val = str(raw.get(field) or job.get(field) or "").lower().replace("_", "-").strip()
        if val in _JOB_TYPE_IDS:
            return _JOB_TYPE_IDS[val]
    # Keyword scan of title + first 300 chars of description
    txt = ((job.get("title") or "") + " " + (job.get("description") or "")[:300]).lower()
    if "internship" in txt or " intern " in txt or "trainee" in txt:
        return 6
    if "contract" in txt and "permanent" not in txt:
        return 248
    if "freelance" in txt:
        return 5
    if "part-time" in txt or "part time" in txt:
        return 3
    if "temporary" in txt or " temp " in txt:
        return 4
    return 2  # default: Full Time

# ── Canonical job-category taxonomy ─────────────────────────────────────────
# (name, slug) for every role classify_job() can produce. The names and slugs
# MATCH the live techjobs360.com job_listing_category terms, so the scraper, the
# backfill, the migrate script and the daily live re-categorisation all file jobs
# under the SAME existing categories — no duplicate/parallel terms get created.
#
# "other" is the default catch-all ("Other Tech", an established 400+ job
# category) so that every imported/scraped job is categorised by default and
# nothing is ever left "Uncategorized". Where the site had two overlapping
# categories we keep the established one (DevOps & SRE over Cloud & DevOps,
# Cybersecurity over Security & Compliance, UI/UX Design over Product & Design)
# and let the live workflow merge the duplicates in.
ROLE_CATEGORIES = {
    # role_key:                 (display name,              existing site slug)
    "genai":                    ("GenAI & LLM",            "genai"),
    "data_engineering":         ("Data Engineering",       "data-engineering"),
    "data":                     ("Data & AI",              "data-ai"),
    "security":                 ("Cybersecurity",          "cybersecurity"),
    "devops":                   ("DevOps & SRE",           "devops-sre"),
    "fullstack":                ("Full Stack Development", "full-stack-development"),
    "backend":                  ("Backend Development",    "backend-development"),
    "frontend":                 ("Frontend Development",   "frontend-development"),
    "mobile":                   ("Mobile Development",     "mobile-development"),
    "qa":                       ("QA & Testing",           "qa-testing"),
    "mechanical":               ("Mechanical Engineering", "mechanical-engineering"),
    "electrical":               ("Electrical Engineering", "electrical-engineering"),
    "civil":                    ("Civil Engineering",      "civil-engineering"),
    "manufacturing":            ("Manufacturing Engineering", "manufacturing-engineering"),
    "hardware":                 ("Hardware Engineering",   "hardware-engineering"),
    "design":                   ("UI/UX Design",           "ui-ux-design"),
    "engineering_management":   ("Engineering Management", "engineering-management"),
    "project_management":       ("Project Management",     "project-management"),
    "software":                 ("Software Engineering",   "software-engineering"),
    "other":                    ("Other Tech",             "other-tech"),
}

# Default ("catch-all") category for jobs that match no specific role above
# MIN_ROLE_SCORE. Override via env if you prefer a different bucket label.
DEFAULT_JOB_CATEGORY_NAME = os.environ.get("DEFAULT_JOB_CATEGORY_NAME", ROLE_CATEGORIES["other"][0])
DEFAULT_JOB_CATEGORY_SLUG = os.environ.get("DEFAULT_JOB_CATEGORY_SLUG", ROLE_CATEGORIES["other"][1])

# Backward-compatible views derived from the single source of truth above.
ROLE_CATEGORY_LABELS = {key: name for key, (name, _slug) in ROLE_CATEGORIES.items()}
ROLE_CATEGORY_LABELS["other"] = DEFAULT_JOB_CATEGORY_NAME
ROLE_CATEGORY_SLUGS = {key: slug for key, (_name, slug) in ROLE_CATEGORIES.items()}
ROLE_CATEGORY_SLUGS["other"] = DEFAULT_JOB_CATEGORY_SLUG

# Experience-level "job-categories" terms. Unlike role (one per job) a listing
# can match several of these — an off-campus drive is also entry-level — so
# seniority_category_terms() returns a LIST of (name, slug) pairs. The slugs are
# fixed and human-friendly so the homepage's "Fresher Jobs" / "Off-Campus" tags
# can deep-link straight to the archive (e.g. /?job_listing_category=fresher).
# These sections used to sit empty because only ROLE_CATEGORY_LABELS was ever
# assigned; the scraper detected seniority but never filed it as a category.
FRESHER_KEYWORDS = (
    "fresher", "freshers", "fresh graduate", "fresh graduates", "recent graduate",
    "entry level", "entry-level", "graduate trainee", "graduate engineer trainee",
    "trainee", "no experience required", "no experience needed",
    "0-1 year", "0-2 year", "0 to 1 year", "0 to 2 year",
)
OFF_CAMPUS_KEYWORDS = (
    "off campus", "off-campus", "offcampus", "campus drive", "campus hiring",
    "campus recruitment", "campus placement", "campus placements", "pool campus",
)

def seniority_category_terms(title: str, description: str, seniority: str = "") -> List[Tuple[str, str]]:
    """Return (name, slug) job-category terms for a listing's experience level.

    A job can land in more than one (off-campus drives are also entry-level).
    Returns [] for mid/senior/unspecified roles so an experienced listing is
    never force-filed under a fresher category.
    """
    txt = f"{title or ''} {description or ''}".lower()
    terms: List[Tuple[str, str]] = []
    is_off_campus = any(k in txt for k in OFF_CAMPUS_KEYWORDS)
    is_fresher = is_off_campus or seniority == "junior" or any(k in txt for k in FRESHER_KEYWORDS)
    if is_off_campus:
        terms.append(("Off-Campus Drive", "off-campus"))
    if is_fresher:
        terms.append(("Fresher & Entry-Level", "fresher"))
    return terms

# Cache of label -> WP term ID for the "job-categories" taxonomy, populated
# at runtime since term IDs aren't known ahead of time (unlike _JOB_TYPE_IDS,
# which were read once from the live site's /wp-json/wp/v2/job-types).
_JOB_CATEGORY_CACHE: Dict[str, Optional[int]] = {}
_JOB_CATEGORY_ENDPOINT_MISSING = False

def _get_or_create_job_category_id(label: str, slug: Optional[str] = None) -> Optional[int]:
    """Look up (or create) a WP Job Manager job-categories term by name, caching the result.

    Pass an explicit ``slug`` to control the archive URL (e.g. "fresher" so the
    homepage can link to /?job_listing_category=fresher); otherwise it is derived
    from the label. Returns None — without raising — if the "Job Categories" addon
    isn't active on the site (the /wp-json/wp/v2/job-categories endpoint 404s) so
    posting never breaks on this.
    """
    global _JOB_CATEGORY_ENDPOINT_MISSING
    if _JOB_CATEGORY_ENDPOINT_MISSING or label in _JOB_CATEGORY_CACHE:
        return _JOB_CATEGORY_CACHE.get(label)

    endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/job-categories"
    slug = slug or slugify(label)
    sess = wp_session()
    try:
        resp = sess.get(endpoint, params={"slug": slug}, timeout=15)
        if resp.status_code == 404:
            logger.warning("job-categories endpoint missing (Job Categories addon not active?); skipping category assignment")
            _JOB_CATEGORY_ENDPOINT_MISSING = True
            return None
        resp.raise_for_status()
        existing = resp.json()
        if existing:
            term_id = existing[0]["id"]
            _JOB_CATEGORY_CACHE[label] = term_id
            return term_id

        resp = sess.post(endpoint, json={"name": label, "slug": slug}, timeout=15)
        if resp.status_code == 201:
            term_id = resp.json()["id"]
            _JOB_CATEGORY_CACHE[label] = term_id
            return term_id
        logger.warning("Could not create job-categories term %r: %s %s", label, resp.status_code, (resp.text or "")[:200])
    except Exception as e:
        logger.warning("job-categories lookup/create failed for %r: %s", label, e)

    _JOB_CATEGORY_CACHE[label] = None
    return None


# ── Parent grouping for the category menu (UI/UX) ───────────────────────────
# Umbrella parents that nest the canonical leaf categories, so the site's
# Job-Categories menu reads as a clean two-level tree instead of a flat list of
# ~20. Parent (name, slug) -> [child slugs]. The "Other Tech" catch-all and the
# seniority tags (fresher / off-campus) stay top-level on purpose.
CATEGORY_GROUPS = {
    ("Software", "software"): [
        "backend-development", "frontend-development", "full-stack-development",
        "mobile-development", "software-engineering",
    ],
    ("Data, AI & ML", "data-ai-ml"): [
        "data-ai", "data-engineering", "genai",
    ],
    ("Cloud & Security", "cloud-security"): [
        "devops-sre", "cybersecurity",
    ],
    ("Core Engineering", "core-engineering"): [
        "mechanical-engineering", "electrical-engineering", "civil-engineering",
        "manufacturing-engineering", "hardware-engineering",
    ],
    ("Design & QA", "design-qa"): [
        "ui-ux-design", "qa-testing",
    ],
    ("Management", "management"): [
        "project-management", "engineering-management",
    ],
}
# child slug -> (parent name, parent slug)
CHILD_TO_PARENT = {c: p for p, kids in CATEGORY_GROUPS.items() for c in kids}


def ensure_category_hierarchy(session=None) -> int:
    """Create the umbrella parent categories and nest each canonical leaf under
    its parent, turning the flat Job-Categories list into a clean two-level menu.

    Idempotent and best-effort (safe to run on every scrape). Returns the number
    of parent links applied; 0 if nothing was needed or the endpoint is missing.
    """
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return 0
    if _should_skip_with_guard("cat_hierarchy", 22):
        logger.debug("category hierarchy guard: ran recently, skipping")
        return 0
    sess = session or wp_session()
    base = WP_URL.rstrip("/") + "/wp-json/wp/v2/job-categories"
    write = WP_URL.rstrip("/") + "/?rest_route=/wp/v2/job-categories"  # WAF-safe fallback

    terms: Dict[str, Dict] = {}
    page = 1
    try:
        while True:
            r = sess.get(base, params={"per_page": 100, "page": page, "hide_empty": "false",
                                       "_fields": "id,slug,parent"}, timeout=30)
            if r.status_code == 404:
                logger.warning("job-categories endpoint missing; skipping hierarchy setup")
                return 0
            if r.status_code == 400:  # past the last page
                break
            r.raise_for_status()
            batch = r.json()
            if not batch:
                break
            for t in batch:
                if t.get("slug"):
                    terms[t["slug"]] = {"id": t["id"], "parent": t.get("parent") or 0}
            if len(batch) < 100:
                break
            page += 1
    except Exception as e:
        logger.warning("hierarchy: failed to list categories: %s", e)
        return 0

    def _create(name, slug):
        for url in (base, write):  # plain first, WAF-safe fallback
            try:
                r = sess.post(url, json={"name": name, "slug": slug}, timeout=20)
                if r.status_code in (200, 201):
                    return r.json().get("id")
            except Exception:
                continue
        return None

    def _set_parent(term_id, parent_id):
        for url in (f"{base}/{term_id}", f"{write}/{term_id}"):
            try:
                r = sess.post(url, json={"parent": parent_id}, timeout=20)
                if r.status_code in (200, 201):
                    return True
            except Exception:
                continue
        return False

    # 1) ensure each umbrella parent exists
    parent_ids: Dict[str, int] = {}
    for (pname, pslug), _kids in CATEGORY_GROUPS.items():
        if pslug in terms:
            parent_ids[pslug] = terms[pslug]["id"]
        else:
            pid = _create(pname, pslug)
            if pid:
                parent_ids[pslug] = pid
                terms[pslug] = {"id": pid, "parent": 0}
                logger.info("hierarchy: created parent %s", pslug)

    # 2) nest each existing leaf under its parent (skip if already correct)
    linked = 0
    for (pname, pslug), kids in CATEGORY_GROUPS.items():
        pid = parent_ids.get(pslug)
        if not pid:
            continue
        for cslug in kids:
            t = terms.get(cslug)
            if not t or t["id"] == pid or t.get("parent") == pid:
                continue
            if _set_parent(t["id"], pid):
                linked += 1
                logger.info("hierarchy: nested %s under %s", cslug, pslug)
    logger.info("hierarchy: %d parent link(s) applied", linked)
    return linked


# ── Location taxonomy (job_listing_region) ──────────────────────────────────
# The scraper used to file NO location term on jobs (only a visual badge), so new
# listings were invisible to location browsing. We now assign a job_listing_region
# term to every job — the country when we can read it from the location string,
# else Remote/Global, else the continent being processed — and nest countries
# under their continent for a clean two-level location menu.
REMOTE_REGION = ("remote-global", "Remote/Global")  # (slug, name)

# Continent region slug -> display name (top-level parents).
REGION_CONTINENTS = {
    "asia": "Asia",
    "europe": "Europe",
    "north-america": "North America",
    "latin-america": "Latin America",
    "africa": "Africa",
    "oceania": "Oceania",
}
# scraper continent_id -> continent region slug (fallback when no country matches).
CONTINENT_ID_TO_REGION = {
    "asia": "asia", "europe": "europe", "north_america": "north-america",
    "south_america": "latin-america", "africa": "africa", "oceania": "oceania",
}
# country region slug -> (display name, continent slug, match keywords). Keywords
# are matched whole-word against the folded location string (country names +
# major cities + common variants), so "London, UK" -> united-kingdom etc.
REGION_COUNTRIES = {
    "india":          ("India", "asia", ["india", "bengaluru", "bangalore", "mumbai", "delhi", "new delhi", "noida", "gurgaon", "gurugram", "pune", "hyderabad", "kolkata", "ahmedabad", "kochi", "chennai", "karnataka", "maharashtra", "telangana"]),
    "china":          ("China", "asia", ["china", "beijing", "shanghai", "shenzhen"]),
    "japan":          ("Japan", "asia", ["japan", "tokyo", "osaka"]),
    "south-korea":    ("South Korea", "asia", ["south korea", "korea", "seoul"]),
    "singapore":      ("Singapore", "asia", ["singapore"]),
    "uae":            ("UAE", "asia", ["uae", "united arab emirates", "dubai", "abu dhabi"]),
    "united-kingdom": ("United Kingdom", "europe", ["united kingdom", "uk", "england", "london", "manchester", "scotland", "wales", "birmingham", "edinburgh"]),
    "germany":        ("Germany", "europe", ["germany", "deutschland", "berlin", "munich", "munchen", "hamburg", "frankfurt", "cologne"]),
    "france":         ("France", "europe", ["france", "paris", "lyon", "toulouse"]),
    "netherlands":    ("Netherlands", "europe", ["netherlands", "amsterdam", "rotterdam", "holland", "the hague", "utrecht"]),
    "spain":          ("Spain", "europe", ["spain", "madrid", "barcelona", "valencia"]),
    "ireland":        ("Ireland", "europe", ["ireland", "dublin", "cork"]),
    "united-states":  ("United States", "north-america", ["united states", "usa", "u s a", "u s", "america", "san francisco", "new york", "seattle", "austin", "boston", "los angeles", "chicago", "denver", "california", "texas", "remote us"]),
    "canada":         ("Canada", "north-america", ["canada", "toronto", "vancouver", "montreal", "ontario", "ottawa"]),
    "mexico":         ("Mexico", "north-america", ["mexico", "mexico city", "guadalajara", "monterrey"]),
    "brazil":         ("Brazil", "latin-america", ["brazil", "brasil", "sao paulo", "rio de janeiro", "belo horizonte"]),
    "argentina":      ("Argentina", "latin-america", ["argentina", "buenos aires", "cordoba"]),
    "colombia":       ("Colombia", "latin-america", ["colombia", "bogota", "medellin"]),
    "south-africa":   ("South Africa", "africa", ["south africa", "cape town", "johannesburg", "pretoria", "durban"]),
    "nigeria":        ("Nigeria", "africa", ["nigeria", "lagos", "abuja"]),
    "egypt":          ("Egypt", "africa", ["egypt", "cairo"]),
    "kenya":          ("Kenya", "africa", ["kenya", "nairobi"]),
    "morocco":        ("Morocco", "africa", ["morocco", "casablanca", "rabat"]),
    "australia":      ("Australia", "oceania", ["australia", "sydney", "melbourne", "brisbane", "perth", "canberra"]),
}
# continent slug -> [country slugs] (for the location menu hierarchy).
REGION_GROUPS: Dict[str, List[str]] = {}
for _cslug, (_n, _cont, _kw) in REGION_COUNTRIES.items():
    REGION_GROUPS.setdefault(_cont, []).append(_cslug)

_JOB_REGION_CACHE: Dict[str, Optional[int]] = {}
_JOB_REGION_ENDPOINT_MISSING = False


def classify_region(location: str, continent_id: str = "", is_remote: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """Return (region_slug, region_name) for a job. Country match wins (most
    specific), else Remote/Global for remote roles, else the continent processed.
    Returns (None, None) only when nothing at all can be inferred."""
    loc = _fold(location)
    if loc:
        for slug, (name, _cont, kws) in REGION_COUNTRIES.items():
            for kw in kws:
                if re.search(r"\b" + re.escape(kw) + r"\b", loc):
                    return slug, name
    if is_remote or (loc and any(w in loc for w in ("remote", "work from home", "wfh", "anywhere"))):
        return REMOTE_REGION
    cont_slug = CONTINENT_ID_TO_REGION.get(continent_id or "")
    if cont_slug:
        return cont_slug, REGION_CONTINENTS[cont_slug]
    return None, None


def _get_or_create_region_id(name: str, slug: Optional[str] = None) -> Optional[int]:
    """Look up (or create) a WP Job Manager job_listing_region term, cached.
    Returns None (without raising) if the Regions addon/endpoint is absent."""
    global _JOB_REGION_ENDPOINT_MISSING
    if _JOB_REGION_ENDPOINT_MISSING or name in _JOB_REGION_CACHE:
        return _JOB_REGION_CACHE.get(name)
    endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/job_listing_region"
    slug = slug or slugify(name)
    sess = wp_session()
    try:
        resp = sess.get(endpoint, params={"slug": slug}, timeout=15)
        if resp.status_code == 404:
            logger.warning("job_listing_region endpoint missing (Regions addon not active?); skipping region assignment")
            _JOB_REGION_ENDPOINT_MISSING = True
            return None
        resp.raise_for_status()
        existing = resp.json()
        if existing:
            _JOB_REGION_CACHE[name] = existing[0]["id"]
            return existing[0]["id"]
        resp = sess.post(endpoint, json={"name": name, "slug": slug}, timeout=15)
        if resp.status_code == 201:
            _JOB_REGION_CACHE[name] = resp.json()["id"]
            return _JOB_REGION_CACHE[name]
        logger.warning("Could not create job_listing_region %r: %s %s", name, resp.status_code, (resp.text or "")[:200])
    except Exception as e:
        logger.warning("job_listing_region lookup/create failed for %r: %s", name, e)
    _JOB_REGION_CACHE[name] = None
    return None


def ensure_region_hierarchy(session=None) -> int:
    """Create the continent parents and nest each country region under its
    continent, for a clean two-level location menu. Idempotent / best-effort."""
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return 0
    if _should_skip_with_guard("region_hierarchy", 22):
        logger.debug("region hierarchy guard: ran recently, skipping")
        return 0
    sess = session or wp_session()
    base = WP_URL.rstrip("/") + "/wp-json/wp/v2/job_listing_region"
    write = WP_URL.rstrip("/") + "/?rest_route=/wp/v2/job_listing_region"

    terms: Dict[str, Dict] = {}
    page = 1
    try:
        while True:
            r = sess.get(base, params={"per_page": 100, "page": page, "hide_empty": "false",
                                       "_fields": "id,slug,parent"}, timeout=30)
            if r.status_code == 404:
                logger.warning("job_listing_region endpoint missing; skipping region hierarchy")
                return 0
            if r.status_code == 400:
                break
            r.raise_for_status()
            batch = r.json()
            if not batch:
                break
            for t in batch:
                if t.get("slug"):
                    terms[t["slug"]] = {"id": t["id"], "parent": t.get("parent") or 0}
            if len(batch) < 100:
                break
            page += 1
    except Exception as e:
        logger.warning("region hierarchy: failed to list regions: %s", e)
        return 0

    def _create(name, slug):
        for url in (base, write):
            try:
                r = sess.post(url, json={"name": name, "slug": slug}, timeout=20)
                if r.status_code in (200, 201):
                    return r.json().get("id")
            except Exception:
                continue
        return None

    def _set_parent(term_id, parent_id):
        for url in (f"{base}/{term_id}", f"{write}/{term_id}"):
            try:
                r = sess.post(url, json={"parent": parent_id}, timeout=20)
                if r.status_code in (200, 201):
                    return True
            except Exception:
                continue
        return False

    parent_ids: Dict[str, int] = {}
    for cslug, cname in REGION_CONTINENTS.items():
        if cslug in terms:
            parent_ids[cslug] = terms[cslug]["id"]
        else:
            pid = _create(cname, cslug)
            if pid:
                parent_ids[cslug] = pid
                terms[cslug] = {"id": pid, "parent": 0}
                logger.info("region hierarchy: created continent %s", cslug)

    linked = 0
    for cslug, country_slugs in REGION_GROUPS.items():
        pid = parent_ids.get(cslug)
        if not pid:
            continue
        for country in country_slugs:
            t = terms.get(country)
            if not t or t["id"] == pid or t.get("parent") == pid:
                continue
            if _set_parent(t["id"], pid):
                linked += 1
                logger.info("region hierarchy: nested %s under %s", country, cslug)
    logger.info("region hierarchy: %d parent link(s) applied", linked)
    return linked


def _fold(value: str) -> str:
    """Lowercase + strip accents so keyword matching is robust to ASCII variants
    (e.g. "méthodes" -> "methodes") and to stray whitespace."""
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", value).strip().lower()


def _word_in_text(keyword: str, text: str) -> bool:
    """Whole-word containment check (text must already be lowercased).

    A plain `keyword in text` substring check false-positives on short
    seniority keywords like "lead" or "mid" matching inside unrelated words
    ("leading", "middle") — e.g. a company blurb saying "a leading provider"
    was enough to mislabel an unrelated listing "Senior".
    """
    return re.search(r'(?<![a-z0-9])' + re.escape(keyword) + r'(?![a-z0-9])', text) is not None


def classify_job(title: str, description: str) -> Dict:
    """Classify a job into a role + seniority for WP job-category assignment.

    Role detection is *scored*, not first-match: a keyword hit in the TITLE
    counts much more than one in the body, multi-word phrases count more than
    single words, and equal scores break toward the more specific role
    (ROLE_PRIORITY). role="other" is only returned when nothing clears
    MIN_ROLE_SCORE — and "other" still maps to a real default category, so every
    job ends up categorised.
    """
    title_l = _fold(title)
    body_l = _fold(description)[:3000]
    txt = f"{title_l} {body_l}"

    seniority = "unspecified"
    for level, kws in SENIORITY_KEYWORDS.items():
        if any(_word_in_text(k, txt) for k in kws):
            seniority = level
            break

    best_role, best_score, best_priority = "other", 0, len(ROLE_PRIORITY) + 1
    for role_key, kws in ROLE_KEYWORDS.items():
        score = 0
        for kw in kws:
            kw = kw.lower()
            if kw in title_l:
                score += 6 if " " in kw else 3
            if kw in body_l:
                score += 1
        if score == 0:
            continue
        priority = ROLE_PRIORITY.index(role_key) if role_key in ROLE_PRIORITY else len(ROLE_PRIORITY)
        if score > best_score or (score == best_score and priority < best_priority):
            best_role, best_score, best_priority = role_key, score, priority

    role = best_role if best_score >= MIN_ROLE_SCORE else "other"

    remote = "remote" if "remote" in txt or "work from home" in txt else "onsite"
    skills = []
    for r, kws in ROLE_KEYWORDS.items():
        for k in kws:
            if k in txt and k not in skills:
                skills.append(k)
    return {"seniority": seniority, "role": role, "work_type": remote, "skills": skills[:6]}


def _annualise_salary(value, period) -> Optional[float]:
    """Normalise a JSearch salary figure to an annual amount.

    The "Salary disclosed" smart filter (and any future salary-range facet) needs
    a single comparable number; JSearch reports pay in whatever period the source
    used (hour/day/week/month/year). Returns None for missing/zero/garbage values
    so callers can simply skip writing the meta when there's nothing to store.
    """
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v <= 0:
        return None
    mult = {
        "hour": 40 * 52, "hourly": 40 * 52,
        "day": 5 * 52, "daily": 5 * 52,
        "week": 52, "weekly": 52,
        "month": 12, "monthly": 12,
        "year": 1, "yearly": 1, "annum": 1, "annual": 1,
    }
    # Skip unknown/blank periods rather than assuming yearly: storing an hourly
    # raw amount as if it were annual writes incomparable units into the salary
    # meta, and the original raw figure isn't persisted to repair it later.
    p = str(period or "").strip().lower()
    if p not in mult:
        return None
    return round(v * mult[p], 2)

# -------------------------
# Main orchestration
# -------------------------
def pick_continent_by_weekday(continents: List[str]) -> Optional[str]:
    """Pick a continent based on current weekday.

    Args:
        continents: List of continent IDs (strings like 'asia', 'europe', etc.)

    Returns:
        Continent ID to process, or None if list is empty
    """
    weekday = datetime.utcnow().weekday()
    # Updated mapping: Rotate through 6 major continents (skip Antarctica)
    # Sunday (6) now maps to Asia instead of Antarctica for better job coverage
    mapping = {0:"asia",1:"europe",2:"north_america",3:"south_america",4:"africa",5:"oceania",6:"asia"}
    target = mapping.get(weekday)
    # continents is now a list of strings, not dicts
    if target in continents:
        return target
    return continents[0] if continents else None

def validate_recent_meta(hours_back: int = 72) -> None:
    """
    Scan posts created in the last N hours and fix corrupt _company_name /
    _job_location meta fields. WP Automation Pro sometimes stores the entire
    scraped page text in these fields; we extract the real values from the
    tj360-quick-facts HTML chips instead.
    """
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return
    if _should_skip_with_guard("validate_meta", 8):
        logger.debug("validate_recent_meta guard: ran recently, skipping")
        return
    cutoff = (datetime.utcnow() - timedelta(hours=hours_back)).strftime("%Y-%m-%dT%H:%M:%S")
    sess = wp_session()
    fixed = 0
    page = 1
    while True:
        resp = sess.get(
            WP_URL.rstrip("/") + "/wp-json/wp/v2/job-listings",
            params={"per_page": 100, "page": page, "context": "edit",
                    "status": "publish,draft", "after": cutoff},
            timeout=30
        )
        if resp.status_code != 200 or not resp.json():
            break
        posts = resp.json()
        for p in posts:
            meta     = p.get("meta") or {}
            company  = meta.get("_company_name", "") or ""
            location = meta.get("_job_location", "")  or ""
            if len(company) <= 100 and len(location) <= 100:
                continue
            raw = p["content"].get("raw", "")
            new_meta: Dict = {}
            m = re.search(r'Company:\s*</strong>\s*([^<\n]{1,120})', raw)
            if m and len(company) > 100:
                new_meta["_company_name"] = m.group(1).strip()
            m = re.search(r'Location:\s*</strong>\s*([^<\n]{1,120})', raw)
            if m and len(location) > 100:
                new_meta["_job_location"] = m.group(1).strip()
            if not new_meta:
                continue
            r = sess.post(
                WP_URL.rstrip("/") + f"/wp-json/wp/v2/job-listings/{p['id']}",
                json={"meta": new_meta}, timeout=30
            )
            if r.status_code == 200:
                fixed += 1
                logger.debug("Meta guard fixed post %d: %s", p["id"], new_meta)
        if len(posts) < 100:
            break
        page += 1
    if fixed:
        logger.info("Meta guard: corrected %d posts with corrupt company/location meta", fixed)


def main():
    config = load_config()
    dedup = load_dedup()
    dedup_cfg = config.get("dedup", {}) or {}
    max_age = int(dedup_cfg.get("max_age_days") or 0)
    dedup = prune_dedup(dedup, max_age)
    orig_len = len(dedup)

    # Guard: fix any corrupt _company_name / _job_location added by WP Automation Pro
    validate_recent_meta(hours_back=72)

    # Keep the Job-Categories and Location menus tidy: ensure umbrella parents
    # exist and leaves/countries are nested (best-effort, never blocks scraping).
    try:
        ensure_category_hierarchy()
    except Exception as e:
        logger.warning("category hierarchy setup skipped: %s", e)
    try:
        ensure_region_hierarchy()
    except Exception as e:
        logger.warning("region hierarchy setup skipped: %s", e)

    # PERFORMANCE OPTIMIZATION: Create hash set for O(1) dedup lookups
    # Instead of O(n) linear search for every job, use O(1) set lookup
    dedup_hashes: Set[str] = {d.get("hash") for d in dedup if d.get("hash")}
    # Persistent cross-run content fingerprints. The old per-run semantic_seen
    # set was rebuilt from scratch each invocation, so the same job posted by
    # a different source on a later run always slipped through — that's the
    # bug behind the "-4/-5/-9" slug-suffixed duplicates on the homepage.
    dedup_fingerprints: Set[str] = {d.get("fingerprint") for d in dedup if d.get("fingerprint")}

    sources_cfg = config.get("sources", {}) or {}
    continents_cfg = config.get("continents", {}) or {}
    posting_cfg = config.get("posting", {}) or {}

    # Convert sources dict to list format for compatibility
    sources_list = []
    for source_name, source_config in sources_cfg.items():
        if isinstance(source_config, dict) and source_config.get("enabled", False):
            source_config["type"] = source_name
            sources_list.append(source_config)
    sources_cfg = sources_list

    # -------------------------
    # Determine which continents to process
    # -------------------------
    # Get list of continent IDs (keys like "asia", "europe", ...)
    continents = [cid for cid, cdata in continents_cfg.items()
                  if isinstance(cdata, dict) and cdata.get("enabled", False)]

    # If PROCESS_CONTINENT is set (GitHub secret), restrict to that one name
    if PROCESS_CONTINENT:
        continents = [c for c in continents if c == PROCESS_CONTINENT]

    # AUTO_ROTATE setting:
    # - From environment (AUTO_ROTATE_ENV)
    # - Or from config.yaml: auto_rotate: true/false
    auto_rotate_cfg = config.get("auto_rotate", False)
    if (AUTO_ROTATE_ENV or auto_rotate_cfg) and not PROCESS_CONTINENT:
        # pick_continent_by_weekday expects a list of ids, returns one like "asia"
        pick = pick_continent_by_weekday(continents)
        if pick and pick in continents:
            continents = [pick]
            logger.info("AUTO_ROTATE enabled -> processing continent: %s", pick)
        else:
            logger.info(
                "AUTO_ROTATE pick %r not in configured continents; processing all continents",
                pick,
            )

    logger.info("Will process continents: %s", ", ".join(continents) or "none")

    total_new = 0
    max_results = int(posting_cfg.get("max_results_per_run") or 0)
    # Cross-run content dedup is handled by dedup_fingerprints (built above from
    # posted_jobs.json). The old per-run semantic_seen (title+company only,
    # alphanumeric normalisation) is kept as a lightweight within-run guard so
    # legacy entries that predate the fingerprint field still short-circuit;
    # the fingerprint set is the authoritative check.
    semantic_seen: Set[str] = set()
    for entry in dedup:
        t_norm = re.sub(r'[^a-z0-9]', '', (entry.get("title") or "").lower())
        c_norm = re.sub(r'[^a-z0-9]', '', (entry.get("company") or "").lower())
        if t_norm and c_norm:
            semantic_seen.add(f"{t_norm}::{c_norm}")

    # India-specific terms ("fresher", "off campus") are meaningless without a
    # location filter — JSearch returns global results otherwise — so these
    # queries are pinned to India explicitly.
    INDIA_TARGETED_QUERIES = {
        "fresher jobs", "off campus drive", "entry level software engineer",
        "graduate engineer trainee", "campus hiring",
    }

    for cont_id in continents:
        cont_data = continents_cfg.get(cont_id, {})
        cont_name = cont_id.replace("_", " ").title()
        queries = cont_data.get("queries", [])

        logger.info("== Continent: %s (%s) ==", cont_name, cont_id)

        # Apify actors run once per continent, not once per query. Each
        # run-sync call blocks for tens of seconds to a few minutes (actor
        # cold start + real scrape time), and continents have 30-40+ queries
        # -- calling Apify per query turned a normal ~15 minute scraper run
        # into one that was still running after 20+ minutes with zero posts
        # published (observed directly: run 32717903009, cancelled). A single
        # broad call per continent keeps the two Apify sources' cost and
        # runtime bounded regardless of how many queries a continent lists.
        apify_done_this_continent = False

        # Process each query for this continent
        for query in queries:
            logger.info("Searching: %s", query)
            jsearch_location = "India" if query in INDIA_TARGETED_QUERIES else None

            candidate_jobs: List[Dict] = []

            # iterate over configured sources in order
            for src in sources_cfg:
                stype = src.get("type")
                try:
                    if stype == "jsearch":
                        candidate_jobs += _tag_source(query_jsearch(query, location=jsearch_location, per_page=src.get("limit", 20)), stype)
                    elif stype == "remotive":
                        candidate_jobs += _tag_source(query_remotive(query, limit=src.get("limit", 60)), stype)
                    elif stype == "remoteok":
                        candidate_jobs += _tag_source(query_remoteok(query, limit=src.get("limit", 80)), stype)
                    elif stype == "weworkremotely":
                        candidate_jobs += _tag_source(parse_weworkremotely(query, limit=src.get("limit", 40)), stype)
                    elif stype == "arbeitnow":
                        candidate_jobs += _tag_source(query_arbeitnow(query, limit=src.get("limit", 50)), stype)
                    elif stype == "jobicy":
                        candidate_jobs += _tag_source(query_jobicy(query, limit=src.get("limit", 50)), stype)
                    elif stype == "himalayas":
                        candidate_jobs += _tag_source(query_himalayas(query, limit=src.get("limit", 40)), stype)
                    elif stype == "themuse":
                        candidate_jobs += _tag_source(query_themuse(query, limit=src.get("limit", 100)), stype)
                    elif stype == "adzuna":
                        for country_code in src.get("countries", ["us"]):
                            candidate_jobs += _tag_source(query_adzuna(
                                query,
                                limit=src.get("limit", 30),
                                country_code=country_code,
                                max_days_old=14,
                                sort_by="relevance"
                            ), f"adzuna:{country_code}")
                    elif stype == "reed":
                        candidate_jobs += _tag_source(query_reed(query, limit=src.get("limit", 25)), stype)
                    elif stype == "apify_indeed":
                        if not apify_done_this_continent:
                            candidate_jobs += _tag_source(query_apify_indeed("software engineer", limit=src.get("limit", 30)), stype)
                    elif stype == "apify_linkedin":
                        if not apify_done_this_continent:
                            candidate_jobs += _tag_source(query_apify_linkedin("software engineer", limit=src.get("limit", 10)), stype)
                    elif stype == "indeed":
                        if src.get("enabled_html", False):
                            candidate_jobs += _tag_source(parse_indeed(query, limit=src.get("limit", 30)), stype)
                    elif stype == "linkedin":
                        if src.get("enabled_html", False):
                            candidate_jobs += _tag_source(parse_linkedin(query, limit=src.get("limit", 20)), stype)
                    else:
                        logger.debug("Unknown source type in config: %s", stype)
                except Exception as e:
                    logger.warning("Source %s failed for query=%r: %s", stype, query, e)

                # polite pause per source
                time.sleep(0.5 + random.random())

            apify_done_this_continent = True

            # Decode HTML entities (e.g. "&amp;" -> "&") some source APIs leave
            # encoded, before quality filtering, dedup, and posting see these
            # fields. Loop until stable (capped): several feeds double-encode
            # ("&amp;amp;"), and a single pass left one level behind — those
            # titles then published with a literal "&amp;" (208 affected per
            # the 2026-07-18 quality report).
            for job in candidate_jobs:
                for field in ("title", "company", "location"):
                    value = job.get(field)
                    if value:
                        for _ in range(3):
                            decoded = html.unescape(value)
                            if decoded == value:
                                break
                            value = decoded
                        job[field] = value

            # Resolve UK postcodes to readable city names, then normalise legacy
            # city spellings (Bangalore -> Bengaluru) before quality filter
            for job in candidate_jobs:
                if job.get("location"):
                    job["location"] = normalize_city_name(resolve_uk_postcode(job["location"]))

            # Apply quality filter
            if QUALITY_FILTER_ENABLED:
                quality_jobs, rejected_jobs = filter_jobs(candidate_jobs)
                logger.info("Quality filter: %d accepted, %d rejected", len(quality_jobs), len(rejected_jobs))
                candidate_jobs = quality_jobs

            # process results
            for job in candidate_jobs:
                hkey = (job.get("id") or job.get("url") or job.get("title") or "")
                if not hkey:
                    continue

                jhash = hashlib.sha1(str(hkey).encode("utf-8")).hexdigest()
                # PERFORMANCE: O(1) set lookup instead of O(n) linear search
                if jhash in dedup_hashes:
                    continue

                # Content fingerprint: normalized (company, title, location) triple.
                # Stable across sources and across scraper runs — persisted in
                # posted_jobs.json (see dedup_fingerprints above) so a job posted
                # yesterday from source A is caught today when source B serves it
                # under a different URL. Blank fingerprints (no title/company)
                # fall through to the per-run semantic guard below.
                jfp = job_fingerprint(
                    job.get("title") or "",
                    job.get("company") or "",
                    job.get("location") or "",
                )
                if jfp and jfp in dedup_fingerprints:
                    logger.debug("Fingerprint dedup skip: %s @ %s (%s)",
                                 job.get("title"), job.get("company"), job.get("location"))
                    continue

                # Legacy within-run semantic guard (title+company only). Retained
                # so entries in posted_jobs.json that predate the fingerprint
                # field still short-circuit new duplicates in the same run.
                title_norm = re.sub(r'[^a-z0-9]', '', (job.get("title") or "").lower())
                company_norm = re.sub(r'[^a-z0-9]', '', (job.get("company") or "").lower())
                semantic_key = f"{title_norm}::{company_norm}"
                if semantic_key and semantic_key in semantic_seen:
                    logger.debug("Semantic dedup skip: %s @ %s", job.get("title"), job.get("company"))
                    continue
                if semantic_key:
                    semantic_seen.add(semantic_key)

                # Classification
                cls = classify_job(job.get("title") or "", job.get("description") or "")
                job["_classification"] = cls

                # Logo, with a generated branded card as guaranteed fallback.
                # A job with no featured image at all is a guaranteed
                # Instagram-share failure (Instagram's API hard-rejects any
                # post without an image) -- confirmed against 3,509 real
                # attempts, 0 successes, 100% "image/video is required"
                # errors. A tiny stretched favicon is barely better than
                # nothing, so anything under 128px either dimension also
                # falls back to the generated card rather than being used
                # as-is.
                raw = job.get("raw") or {}
                domain = raw.get("company_domain") or raw.get("company_website") or (slugify(job.get("company") or "").replace("-", "") + ".com")
                logo_bytes = fetch_logo(domain) if domain else None
                image_bytes = None
                image_fmt = "png"
                try:
                    if logo_bytes:
                        img = Image.open(BytesIO(logo_bytes))
                        if min(img.size) >= 128:
                            img.thumbnail((600, 600))
                            out = BytesIO()
                            fmt = img.format or "PNG"
                            img.save(out, format=fmt)
                            image_bytes = out.getvalue()
                            image_fmt = fmt.lower()
                    if not image_bytes:
                        image_bytes = generate_job_card(
                            job.get("title") or "", job.get("company") or "", job.get("location") or "")
                        image_fmt = "png"
                except Exception as e:
                    logger.debug("Logo processing error: %s", e)
                    try:
                        image_bytes = generate_job_card(
                            job.get("title") or "", job.get("company") or "", job.get("location") or "")
                        image_fmt = "png"
                    except Exception as e2:
                        logger.debug("Fallback card generation also failed: %s", e2)

                if image_bytes:
                    filename = f"{slugify(job.get('company') or 'company')}-{jhash[:8]}.{image_fmt}"
                    media_id = upload_media_to_wp(image_bytes, filename)
                    if media_id:
                        job["_featured_media_id"] = media_id
                    logger.info("Image: source=%s bytes=%d media_id=%s for %r",
                                "logo" if (logo_bytes and image_fmt != "png") else "card",
                                len(image_bytes), media_id, (job.get("title") or "")[:50])

                if max_results and total_new >= max_results:
                    logger.info("Reached max_results_per_run limit (%d); stopping.", max_results)
                    break

                # Post to WP.
                # Draft-first flow when we have an image (always, now that the
                # branded card is a guaranteed fallback): create as draft ->
                # attach the featured image -> publish. The social auto-posters
                # (FSPoster + channel poster) fire on the draft->publish
                # transition, so the image is guaranteed present at share time.
                # Without this, publishing first races the image attach and
                # Instagram shares fail with "an image/video is required".
                job["_fingerprint"] = jfp
                want_draft_first = bool(job.get("_featured_media_id"))
                post_id = post_to_wp(
                    job, cont_id, "", posting_cfg,
                    status_override="draft" if want_draft_first else None,
                )
                if post_id:
                    if job.get("_featured_media_id"):
                        set_featured_media(post_id, job["_featured_media_id"])
                    if want_draft_first:
                        # Image is attached; now go live -> fires social shares.
                        if not publish_post(post_id):
                            # Fall back to a direct publish attempt so a listing
                            # is never left stuck as a draft.
                            publish_post(post_id)
                    total_new += 1
                    dedup.append({
                        "hash": jhash,
                        "fingerprint": jfp,
                        "title": job.get("title"),
                        "company": job.get("company"),
                        "location": job.get("location"),
                        "url": job.get("url"),
                        "first_seen": int(time.time())
                    })
                    # PERFORMANCE: Also add to hash set for future O(1) lookups
                    dedup_hashes.add(jhash)
                    if jfp:
                        dedup_fingerprints.add(jfp)
                    # Rate-limit WP posts. Each publish request can hold a PHP
                    # worker for tens of seconds on the live server (the
                    # channel-poster still fires inline notification calls —
                    # see docs/incident-2026-07 and the Jul 10/12 outages,
                    # both of which coincided with publish bursts). At ~1s
                    # spacing those requests stack up and exhaust the host's
                    # small worker pool → LiteSpeed 503 for every visitor.
                    # 8-10s spacing keeps concurrent publish work at a level
                    # the shared host survives.
                    time.sleep(8.0 + random.random() * 2.0)
                else:
                    logger.debug("Posting failed; not adding to dedup: %s", job.get("title"))

            # pause between queries
            time.sleep(1 + random.random())

            if max_results and total_new >= max_results:
                break  # stop processing further queries for this continent

        if max_results and total_new >= max_results:
            logger.info("Global max_results_per_run (%d) reached; stopping all continents.", max_results)
            break  # stop processing further continents

    # persist dedup
    if len(dedup) != orig_len:
        save_dedup(dedup)
        logger.info("Saved dedup file with %d entries.", len(dedup))
    else:
        logger.info("No changes to dedup file.")

    logger.info("Run complete. New jobs posted: %d", total_new)


if __name__ == "__main__":
    main()
