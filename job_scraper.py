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
import logging
import hashlib
import random
from pathlib import Path
from typing import Dict, List, Optional, Set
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
                normalized.append({
                    "hash": h,
                    "title": item.get("title"),
                    "company": item.get("company"),
                    "location": item.get("location"),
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
    for attempt in range(1, attempts + 1):
        try:
            headers = kwargs.pop("headers", {}) or {}
            if "User-Agent" not in headers:
                headers["User-Agent"] = USER_AGENT
            return requests.request(method, url, timeout=REQUESTS_TIMEOUT, headers=headers, **kwargs)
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

    Args:
        query: Search query string
        location: Optional location filter
        per_page: Number of results to fetch (default 20)

    Returns:
        List of job dictionaries
    """
    results = []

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
    if not domain:
        return None
    try:
        url = f"https://logo.clearbit.com/{domain}"
        resp = http_request("GET", url)
        if resp.status_code == 200 and "image" in (resp.headers.get("content-type") or ""):
            return resp.content
    except Exception:
        pass
    return None

def upload_media_to_wp(image_bytes: bytes, filename: str) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return None
    endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/media"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    try:
        resp = wp_session().post(endpoint, headers=headers, data=image_bytes, timeout=30)
        resp.raise_for_status()
        return resp.json().get("id")
    except Exception as e:
        logger.warning("WP media upload failed: %s", e)
        return None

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

def clean_description_html(raw: str) -> str:
    """
    Normalize job description for clean rendering.
    - Converts plain-text to <p> paragraphs
    - Upgrades standalone section labels to <h3> headings
    - Strips whole-paragraph <strong> wrappers that cause bold blocks
    - Removes redundant "Job Description:" prefix
    """
    if not raw:
        return ""

    has_tags = bool(re.search(r'<[a-zA-Z]', raw))

    if not has_tags:
        paras = [p.strip() for p in re.split(r'\n{2,}', raw) if p.strip()]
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

    # Upgrade lone section labels inside <p> to <h3>
    for p in soup.find_all('p'):
        txt = p.get_text().strip()
        if _SECTION_HEADING_RE.match(txt):
            h3 = soup.new_tag('h3', attrs={'class': 'tjobs-section-h'})
            h3.string = txt.rstrip(':')
            p.replace_with(h3)

    return str(soup)


# -------------------------
# Salary extraction helpers
# -------------------------
_CURRENCY_SYMBOLS: Dict[str, str] = {
    "USD": "$", "GBP": "£", "EUR": "€", "AUD": "A$", "CAD": "C$",
    "INR": "₹", "SGD": "S$", "NZD": "NZ$", "CHF": "CHF ", "SEK": "SEK ",
    "NOK": "NOK ", "DKK": "DKK ", "JPY": "¥", "BRL": "R$", "ZAR": "R",
}

def _fmt_salary_num(v: float, sym: str) -> str:
    if v >= 1_000:
        return f"{sym}{v/1_000:.0f}K"
    return f"{sym}{v:.0f}"

def _format_salary_range(min_val, max_val, currency: str, period: str) -> str:
    try:
        min_v = float(min_val)
        max_v = float(max_val)
        if min_v <= 0 and max_v <= 0:
            return ""
        sym = _CURRENCY_SYMBOLS.get((currency or "USD").upper(), f"{currency} ")
        period_lower = (period or "").lower()
        if period_lower in ("month", "monthly"):
            min_v *= 12
            max_v *= 12
        elif period_lower in ("hour", "hourly"):
            min_v *= 2_080
            max_v *= 2_080
        if max_v > 0 and min_v != max_v:
            return f"{_fmt_salary_num(min_v, sym)} – {_fmt_salary_num(max_v, sym)}/yr"
        if max_v > 0:
            return f"{_fmt_salary_num(max_v, sym)}/yr"
        return f"{_fmt_salary_num(min_v, sym)}/yr"
    except (ValueError, TypeError):
        return ""

def extract_salary(job: Dict) -> str:
    """Return a formatted salary string from any supported API format, or empty string."""
    raw = job.get("raw") or {}

    # JSearch / RapidAPI
    min_s = raw.get("job_min_salary")
    max_s = raw.get("job_max_salary")
    if min_s or max_s:
        cur = raw.get("job_salary_currency") or "USD"
        per = raw.get("job_salary_period") or "year"
        result = _format_salary_range(min_s or max_s, max_s or min_s, cur, per)
        if result:
            return result

    # Adzuna
    min_s = raw.get("salary_min")
    max_s = raw.get("salary_max")
    if min_s or max_s:
        loc = (job.get("location") or "").lower()
        cur = "GBP" if ("uk" in loc or "london" in loc or "england" in loc) else "USD"
        result = _format_salary_range(min_s or max_s, max_s or min_s, cur, "year")
        if result:
            return result

    # Reed (UK jobs)
    min_s = raw.get("minimumSalary")
    max_s = raw.get("maximumSalary")
    if min_s or max_s:
        result = _format_salary_range(min_s or max_s, max_s or min_s, "GBP", "year")
        if result:
            return result

    # Himalayas
    min_s = raw.get("annualSalaryMin")
    max_s = raw.get("annualSalaryMax")
    if min_s or max_s:
        cur = raw.get("salaryCurrency") or "USD"
        result = _format_salary_range(min_s or max_s, max_s or min_s, cur, "year")
        if result:
            return result

    # Jobicy / Remotive / RemoteOK — free-text salary string
    for field in ("jobSalary", "salary", "salary_range", "compensation"):
        val = raw.get(field)
        if val and isinstance(val, str):
            clean = val.strip()
            if clean and clean.lower() not in ("null", "none", "n/a", "negotiable", "", "0"):
                return clean[:80]

    return ""


# -------------------------
# Post to WordPress
# -------------------------
def post_to_wp(job: Dict, continent_id: str, country_code: str, posting_cfg: Dict) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials; cannot post.")
        return None

    # WP Job Manager registers the REST base as "job-listings" (plural, hyphen).
    # Falls back to standard /posts if the plugin is not active.
    job_manager_endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/job-listings"
    posts_endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/posts"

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
    post_status = posting_cfg.get("post_status", "draft") if posting_cfg else "draft"

    # SEO-friendly slug: title + company, no location (avoids duplicate slugs for remote roles)
    slug = slugify(f"{title}-{company}")[:180]

    # Clean and structure the description HTML
    description_html = clean_description_html(description_raw)

    # Plain-text excerpt for meta description (160 chars, no HTML)
    plain_desc = re.sub(r'<[^>]+>', ' ', description_html)
    plain_desc = re.sub(r'\s+', ' ', plain_desc).strip()
    excerpt = plain_desc[:157].rsplit(' ', 1)[0] + '...' if len(plain_desc) > 157 else plain_desc

    # Extract salary from raw API data
    salary_str = extract_salary(job)

    # Date posted ISO string
    date_posted_iso = datetime.utcnow().strftime("%Y-%m-%d")

    # Employment type for schema
    emp_type_map = {
        "full_time": "FULL_TIME", "full-time": "FULL_TIME", "fulltime": "FULL_TIME",
        "part_time": "PART_TIME", "part-time": "PART_TIME",
        "contract": "CONTRACTOR", "freelance": "CONTRACTOR",
        "internship": "INTERN", "intern": "INTERN",
        "temporary": "TEMPORARY", "temp": "TEMPORARY",
    }
    raw_job_type = str((job.get("raw") or {}).get("employment_type") or (job.get("raw") or {}).get("job_type") or "").lower()
    emp_type = emp_type_map.get(raw_job_type, "FULL_TIME")

    # schema.org JobPosting JSON-LD (Google Jobs / rich results)
    schema: Dict = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": title,
        "description": plain_desc,
        "hiringOrganization": {"@type": "Organization", "name": company},
        "jobLocation": {
            "@type": "Place",
            "address": {"@type": "PostalAddress", "addressLocality": location}
        },
        "datePosted": date_posted_iso,
        "employmentType": emp_type,
        "directApply": True,
    }
    if apply_url:
        schema["url"] = apply_url
    if work_type == "remote":
        schema["jobLocationType"] = "TELECOMMUTE"
        schema["applicantLocationRequirements"] = {"@type": "Country", "name": "Worldwide"}

    # Add baseSalary to schema when raw salary data is available
    _raw = job.get("raw") or {}
    _min_s = _raw.get("job_min_salary") or _raw.get("salary_min") or _raw.get("minimumSalary") or _raw.get("annualSalaryMin")
    _max_s = _raw.get("job_max_salary") or _raw.get("salary_max") or _raw.get("maximumSalary") or _raw.get("annualSalaryMax")
    _sal_cur = (_raw.get("job_salary_currency") or _raw.get("salaryCurrency") or "USD").upper()
    if _min_s and _max_s:
        try:
            schema["baseSalary"] = {
                "@type": "MonetaryAmount",
                "currency": _sal_cur,
                "value": {
                    "@type": "QuantitativeValue",
                    "minValue": float(_min_s),
                    "maxValue": float(_max_s),
                    "unitText": "YEAR",
                }
            }
        except (ValueError, TypeError):
            pass

    # Header card badges
    badges = ""
    if location:
        badges += f'<span class="tjobs-badge tjobs-loc">&#128205; {location}</span>'
    if work_type == "remote":
        badges += '<span class="tjobs-badge tjobs-remote">&#127968; Remote</span>'
    elif work_type == "hybrid":
        badges += '<span class="tjobs-badge tjobs-hybrid">&#128338; Hybrid</span>'
    if seniority and seniority != "unspecified":
        badges += f'<span class="tjobs-badge tjobs-level">{seniority.title()}</span>'
    if salary_str:
        badges += f'<span class="tjobs-badge tjobs-salary">&#128181; {salary_str}</span>'
    if continent_id:
        region_label = continent_id.replace("_", " ").title()
        badges += f'<span class="tjobs-badge tjobs-region">{region_label}</span>'
    badges += f'<span class="tjobs-badge tjobs-fresh">&#128337; Posted Today</span>'

    # Skills tags
    skills_html = ""
    if skills:
        tags = "".join(f'<span class="tjobs-skill">{s}</span>' for s in skills[:8])
        skills_html = f'<div class="tjobs-skills">{tags}</div>'

    # Social share buttons
    share_html = ""
    if apply_url:
        encoded_title = quote(title[:100])
        encoded_url = quote(apply_url)
        li_share = f"https://www.linkedin.com/sharing/share-offsite/?url={encoded_url}"
        x_share = f"https://x.com/intent/post?text={encoded_title}%20-%20{encoded_url}"
        wa_share = f"https://wa.me/?text={encoded_title}%20{encoded_url}"
        share_html = (
            f'<div class="tjobs-share-row">'
            f'<span class="tjobs-share-label">Share:</span>'
            f'<a href="{li_share}" target="_blank" rel="noopener nofollow" class="tjobs-share-btn tjobs-share-li">LinkedIn</a>'
            f'<a href="{x_share}" target="_blank" rel="noopener nofollow" class="tjobs-share-btn tjobs-share-x">X</a>'
            f'<a href="{wa_share}" target="_blank" rel="noopener nofollow" class="tjobs-share-btn tjobs-share-wa">WhatsApp</a>'
            f'</div>'
        )

    # Apply CTA block with prominent button + trust note
    apply_html = ""
    if apply_url:
        company_display = company or "the company"
        apply_html = (
            f'<div class="tjobs-apply-cta">'
            f'<div class="tjobs-apply-top">'
            f'<div>'
            f'<p class="tjobs-apply-heading">Ready to apply?</p>'
            f'<p class="tjobs-apply-msg">View the full job posting on {company_display}\'s website and submit your application directly.</p>'
            f'</div>'
            f'<a href="{apply_url}" target="_blank" rel="noopener nofollow" class="tjobs-apply-btn">'
            f'Apply Now &#8594;'
            f'</a>'
            f'</div>'
            f'{share_html}'
            f'<p class="tjobs-apply-note">&#128274; You apply directly on the employer\'s site. TechJobs360 does not collect personal data.</p>'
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
        '.tjobs-salary{background:#fef3c7;color:#92400e;font-weight:700}'
        '.tjobs-region{background:#e8f0fe;color:#1a73e8}'
        '.tjobs-fresh{background:#f0fdf4;color:#166534}'
        # Skills
        '.tjobs-skills{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 1.75rem}'
        '.tjobs-skill{background:#ecfdf5;color:#065f46;padding:4px 12px;border-radius:20px;'
        'font-size:.78rem;font-weight:600;letter-spacing:.02em}'
        # Description typography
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
        'border-radius:12px;padding:1.5rem 1.75rem;margin:2rem 0 1rem}'
        '.tjobs-apply-top{display:flex;align-items:center;justify-content:space-between;'
        'gap:1rem;flex-wrap:wrap;margin-bottom:1rem}'
        '.tjobs-apply-heading{font-size:1.1rem;font-weight:700;color:#0f172a;margin:0 0 .3rem}'
        '.tjobs-apply-msg{font-size:.88rem;color:#374151;font-weight:400!important;margin:0}'
        '.tjobs-apply-btn{display:inline-block;background:#1a73e8;color:#fff!important;'
        'padding:13px 28px;border-radius:6px;text-decoration:none!important;font-size:.97rem;'
        'font-weight:700;letter-spacing:.02em;white-space:nowrap;flex-shrink:0;'
        'box-shadow:0 2px 8px rgba(26,115,232,.3)}'
        '.tjobs-apply-btn:hover{background:#1558b0!important;color:#fff!important}'
        '.tjobs-apply-note{font-size:.75rem;color:#6b7280;margin:1rem 0 0;font-weight:400!important}'
        # Share buttons
        '.tjobs-share-row{display:flex;align-items:center;flex-wrap:wrap;gap:.5rem;'
        'border-top:1px solid #dbeafe;padding-top:.85rem;margin-top:.85rem}'
        '.tjobs-share-label{font-size:.78rem;font-weight:600;color:#6b7280;margin-right:.25rem}'
        '.tjobs-share-btn{display:inline-flex;align-items:center;gap:.35rem;'
        'padding:.35rem .85rem;border-radius:20px;font-size:.78rem;font-weight:600;'
        'text-decoration:none!important}'
        '.tjobs-share-li{background:#0077b5;color:#fff!important}'
        '.tjobs-share-x{background:#000;color:#fff!important}'
        '.tjobs-share-wa{background:#25d366;color:#fff!important}'
        # tj360-* flex order fix
        '.tj360-job-detail{display:flex!important;flex-direction:column!important}'
        '.tj360-quick-facts{order:1!important}'
        '.tj360-description{order:2!important}'
        '.tj360-apply-box{order:3!important;margin:2rem 0 1rem!important}'
        # Mobile
        '@media(max-width:768px){'
        '.tjobs-header-card{padding:.85rem 1rem}'
        '.tjobs-apply-top{flex-direction:column;align-items:stretch}'
        '.tjobs-apply-btn{display:block;text-align:center;padding:14px;border-radius:8px}'
        '.tj360-apply-btn{display:block!important;text-align:center!important;padding:14px!important}'
        '.tjobs-description{font-size:.93rem;line-height:1.75}'
        '.tjobs-share-row{gap:.4rem}}'
        '</style>'
    )

    content = (
        f'{inline_css}\n'
        f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>\n'
        f'<div class="tjobs-header-card">'
        f'<div class="tjobs-company-name">{company}</div>'
        f'<div class="tjobs-badges">{badges}</div>'
        f'</div>\n'
        f'{skills_html}\n'
        f'<div class="tjobs-description">{description_html}</div>\n'
        f'{apply_html}'
    )

    # Detect employment type → WP Job Manager taxonomy term ID
    job_type_id = _job_type_id(job)

    # Expiry: 90 days from now
    expiry_date = (datetime.utcnow() + timedelta(days=90)).strftime("%Y-%m-%d")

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
            "_job_salary": salary_str,
            "_job_expires": expiry_date,
            "_filled": "0"
        }
    }

    # Regular posts payload (fallback) - NO TAGS to avoid 400 errors
    posts_payload = {
        "title": title,
        "content": content,
        "excerpt": excerpt,
        "slug": slug,
        "status": post_status,
    }

    if job.get("_featured_media_id"):
        job_manager_payload["featured_media"] = job.get("_featured_media_id")
        posts_payload["featured_media"] = job.get("_featured_media_id")

    sess = wp_session()

    # Try WP Job Manager first
    try:
        resp = sess.post(job_manager_endpoint, json=job_manager_payload, timeout=30)
        if resp.status_code == 201:
            logger.info("Posted to WP Job Manager: %s", title)
            return resp.json().get("id")
        else:
            logger.debug("WP Job Manager endpoint returned %s, trying regular posts", resp.status_code)
    except Exception as e:
        logger.debug("WP Job Manager post failed: %s, trying regular posts", e)

    # Fallback to regular posts
    try:
        resp = sess.post(posts_endpoint, json=posts_payload, timeout=30)
        resp.raise_for_status()
        logger.info("Posted to regular WP posts: %s", title)
        return resp.json().get("id")
    except Exception as e:
        logger.error("Failed to post job to WP: %s", e)
        return None

# -------------------------
# Simple AI classification
# -------------------------
SENIORITY_KEYWORDS = {
    "senior": ["senior", "lead", "principal", "sr.", "staff"],
    "mid": ["mid", "experienced"],
    "junior": ["junior", "jr.", "entry", "associate", "graduate"]
}
ROLE_KEYWORDS = {
    "backend": ["backend", "backend engineer", "java", "golang", "python", "ruby", "node"],
    "frontend": ["frontend", "react", "angular", "vue", "javascript", "css", "html"],
    "fullstack": ["full stack", "full-stack", "fullstack"],
    "data": ["data", "data scientist", "data engineer", "ml", "machine learning"],
    "devops": ["devops", "site reliability", "sre", "infrastructure", "ci/cd"],
    "mobile": ["ios", "android", "mobile", "react native", "flutter"],
    "qa": ["qa", "quality assurance", "tester", "automation"]
}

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


def classify_job(title: str, description: str) -> Dict:
    txt = (" ".join([title or "", description or ""])).lower()
    seniority = "unspecified"
    for level, kws in SENIORITY_KEYWORDS.items():
        if any(k in txt for k in kws):
            seniority = level
            break
    role = "other"
    for r, kws in ROLE_KEYWORDS.items():
        if any(k in txt for k in kws):
            role = r
            break
    remote = "remote" if "remote" in txt or "work from home" in txt else "onsite"
    skills = []
    for r, kws in ROLE_KEYWORDS.items():
        for k in kws:
            if k in txt and k not in skills:
                skills.append(k)
    return {"seniority": seniority, "role": role, "work_type": remote, "skills": skills[:6]}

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

    # PERFORMANCE OPTIMIZATION: Create hash set for O(1) dedup lookups
    # Instead of O(n) linear search for every job, use O(1) set lookup
    dedup_hashes: Set[str] = {d.get("hash") for d in dedup if d.get("hash")}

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
    # Semantic dedup: catches same job posted from two different sources in one run
    semantic_seen: Set[str] = set()

    for cont_id in continents:
        cont_data = continents_cfg.get(cont_id, {})
        cont_name = cont_id.replace("_", " ").title()
        queries = cont_data.get("queries", [])

        logger.info("== Continent: %s (%s) ==", cont_name, cont_id)

        # Process each query for this continent
        for query in queries:
            logger.info("Searching: %s", query)

            candidate_jobs: List[Dict] = []

            # iterate over configured sources in order
            for src in sources_cfg:
                stype = src.get("type")
                try:
                    if stype == "jsearch":
                        candidate_jobs += query_jsearch(query, per_page=src.get("limit", 20))
                    elif stype == "remotive":
                        candidate_jobs += query_remotive(query, limit=src.get("limit", 60))
                    elif stype == "remoteok":
                        candidate_jobs += query_remoteok(query, limit=src.get("limit", 80))
                    elif stype == "weworkremotely":
                        candidate_jobs += parse_weworkremotely(query, limit=src.get("limit", 40))
                    elif stype == "arbeitnow":
                        candidate_jobs += query_arbeitnow(query, limit=src.get("limit", 50))
                    elif stype == "jobicy":
                        candidate_jobs += query_jobicy(query, limit=src.get("limit", 50))
                    elif stype == "himalayas":
                        candidate_jobs += query_himalayas(query, limit=src.get("limit", 40))
                    elif stype == "adzuna":
                        for country_code in src.get("countries", ["us"]):
                            candidate_jobs += query_adzuna(
                                query,
                                limit=src.get("limit", 30),
                                country_code=country_code,
                                max_days_old=14,
                                sort_by="relevance"
                            )
                    elif stype == "reed":
                        candidate_jobs += query_reed(query, limit=src.get("limit", 25))
                    elif stype == "indeed":
                        if src.get("enabled_html", False):
                            candidate_jobs += parse_indeed(query, limit=src.get("limit", 30))
                    elif stype == "linkedin":
                        if src.get("enabled_html", False):
                            candidate_jobs += parse_linkedin(query, limit=src.get("limit", 20))
                    else:
                        logger.debug("Unknown source type in config: %s", stype)
                except Exception as e:
                    logger.warning("Source %s failed for query=%r: %s", stype, query, e)

                # polite pause per source
                time.sleep(0.5 + random.random())

            # Resolve UK postcodes to readable city names before quality filter
            for job in candidate_jobs:
                if job.get("location"):
                    job["location"] = resolve_uk_postcode(job["location"])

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

                # Semantic dedup: same title+company from a different source URL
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

                # Logo
                raw = job.get("raw") or {}
                domain = raw.get("company_domain") or raw.get("company_website") or (slugify(job.get("company") or "").replace("-", "") + ".com")
                logo_bytes = fetch_logo(domain) if domain else None
                if logo_bytes:
                    try:
                        img = Image.open(BytesIO(logo_bytes))
                        img.thumbnail((600, 600))
                        out = BytesIO()
                        fmt = img.format or "PNG"
                        img.save(out, format=fmt)
                        filename = f"{slugify(job.get('company') or 'company')}-{jhash[:8]}.{fmt.lower()}"
                        media_id = upload_media_to_wp(out.getvalue(), filename)
                        if media_id:
                            job["_featured_media_id"] = media_id
                    except Exception as e:
                        logger.debug("Logo processing error: %s", e)

                # Post to WP
                post_id = post_to_wp(job, cont_id, "", posting_cfg)
                if post_id:
                    total_new += 1
                    dedup.append({
                        "hash": jhash,
                        "title": job.get("title"),
                        "company": job.get("company"),
                        "location": job.get("location"),
                        "url": job.get("url"),
                        "first_seen": int(time.time())
                    })
                    # PERFORMANCE: Also add to hash set for future O(1) lookups
                    dedup_hashes.add(jhash)
                    # Rate-limit WP posts to avoid hammering the server
                    time.sleep(1.0 + random.random() * 0.5)
                else:
                    logger.debug("Posting failed; not adding to dedup: %s", job.get("title"))

            # pause between queries
            time.sleep(1 + random.random())

    # persist dedup
    if len(dedup) != orig_len:
        save_dedup(dedup)
        logger.info("Saved dedup file with %d entries.", len(dedup))
    else:
        logger.info("No changes to dedup file.")

    logger.info("Run complete. New jobs posted: %d", total_new)


if __name__ == "__main__":
    main()
