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
import sys
import json
import time
import logging
import hashlib
import random
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.parse import quote, urljoin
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

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("techjobs360")

# Validate WP_URL has proper scheme
if WP_URL and not (WP_URL.startswith("http://") or WP_URL.startswith("https://")):
    logger.warning("WP_URL is set but missing http:// or https:// scheme. Current value: %s", WP_URL)
    logger.warning("WordPress posting will be disabled. Please set WP_URL to a valid URL like https://techjobs360.com")
    WP_URL = None  # Disable WordPress posting if URL is invalid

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


# ---------------------------
# Greenhouse ATS (no API key — direct company job boards)
# Pulls real listings from 50+ top tech companies
# ---------------------------
GREENHOUSE_COMPANIES = [
    "shopify", "airbnb", "lyft", "discord", "figma", "notion", "airtable",
    "brex", "plaid", "chime", "carta", "lattice", "rippling", "gusto",
    "zendesk", "datadog", "mongodb", "elastic", "hashicorp", "cloudflare",
    "gitlab", "asana", "miro", "segment", "amplitude", "dropbox", "pinterest",
    "doordash", "robinhood", "instacart", "faire", "udemy", "duolingo",
    "bumble", "ramp", "mercury", "deel", "postman", "dbt-labs", "supabase",
    "netlify", "vercel", "render", "fly-io", "grafana", "sentry",
    "planetscale", "neon", "hasura", "prisma", "redpanda", "temporal",
    "cockroachdb", "clickhouse", "materialize", "starburst", "databricks",
    "confluent", "imply", "airbyte", "fivetran", "dremio", "hightouch",
    "census-data", "elementary-data", "metabase", "hex", "mode", "preset",
    "lightdash", "cube", "atlan", "metaphor", "selectstar",
]

def query_greenhouse(companies: Optional[List[str]] = None, limit_per_company: int = 8) -> List[Dict]:
    """Pull jobs directly from Greenhouse ATS boards for top tech companies."""
    companies = companies or GREENHOUSE_COMPANIES
    jobs = []
    for company in companies:
        try:
            url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
            resp = http_request("GET", url)
            if resp.status_code != 200:
                continue
            data = resp.json()
            count = 0
            for item in data.get("jobs", []):
                if count >= limit_per_company:
                    break
                loc = item.get("location", {})
                location = loc.get("name", "") if isinstance(loc, dict) else str(loc)
                jobs.append({
                    "id": f"gh-{company}-{item.get('id')}",
                    "title": item.get("title", ""),
                    "company": item.get("company", {}).get("name", company.replace("-", " ").title())
                              if isinstance(item.get("company"), dict) else company.replace("-", " ").title(),
                    "location": location,
                    "description": item.get("content", ""),
                    "url": item.get("absolute_url", ""),
                    "raw": item,
                })
                count += 1
            if count:
                logger.info("Greenhouse %s: %d jobs", company, count)
            time.sleep(0.2)
        except Exception as e:
            logger.debug("Greenhouse %s failed: %s", company, e)
    logger.info("Greenhouse total: %d jobs from %d companies", len(jobs), len(companies))
    return jobs


# ---------------------------
# Lever ATS (no API key — direct company job boards)
# Pulls real listings from 40+ top tech companies / startups
# ---------------------------
LEVER_COMPANIES = [
    "netflix", "reddit", "canva", "openai", "anthropic", "cohere", "mistral",
    "perplexity", "huggingface", "stability", "together-ai", "modal",
    "scale-ai", "labelbox", "weights-biases", "determined-ai",
    "retool", "linear", "loom", "descript", "captions", "superhuman",
    "coda", "craft", "mem", "reflect", "obsidian", "roam",
    "stripe", "square", "adyen", "checkout", "bolt", "marqeta", "lithic",
    "modern-treasury", "column", "unit", "treasury-prime",
    "figma", "framer", "webflow", "bubble", "glide", "softr",
    "github", "jetbrains", "sourcegraph", "tabnine", "codeium",
    "clickup", "height", "plane", "basecamp", "twist",
    "mattermost", "lark", "pumble", "around", "gather-town",
]

def query_lever(companies: Optional[List[str]] = None, limit_per_company: int = 8) -> List[Dict]:
    """Pull jobs directly from Lever ATS boards for top tech companies."""
    companies = companies or LEVER_COMPANIES
    jobs = []
    for company in companies:
        try:
            url = f"https://api.lever.co/v0/postings/{company}"
            params = {"mode": "json", "limit": limit_per_company}
            resp = http_request("GET", url, params=params)
            if resp.status_code != 200:
                continue
            data = resp.json()
            if not isinstance(data, list):
                continue
            count = 0
            for item in data[:limit_per_company]:
                categories = item.get("categories") or {}
                description = item.get("descriptionPlain") or item.get("description") or ""
                if description and len(description) > 5000:
                    description = description[:5000]
                jobs.append({
                    "id": f"lv-{item.get('id', company + '-' + str(count))}",
                    "title": item.get("text", ""),
                    "company": item.get("company", company.replace("-", " ").title()),
                    "location": categories.get("location", "Remote"),
                    "description": description,
                    "url": item.get("hostedUrl", ""),
                    "raw": item,
                })
                count += 1
            if count:
                logger.info("Lever %s: %d jobs", company, count)
            time.sleep(0.2)
        except Exception as e:
            logger.debug("Lever %s failed: %s", company, e)
    logger.info("Lever total: %d jobs from %d companies", len(jobs), len(companies))
    return jobs


# ---------------------------
# The Muse API (free, tech-focused)
# ---------------------------
def query_themuse(limit: int = 100, categories: Optional[List[str]] = None) -> List[Dict]:
    """Query The Muse public jobs API — good quality tech roles, no key required."""
    categories = categories or [
        "Software Engineer", "Data Science", "DevOps", "Product", "Design",
        "Data & Analytics", "IT & Systems", "QA & Testing",
    ]
    jobs = []
    seen: Set[str] = set()
    for category in categories:
        try:
            url = "https://www.themuse.com/api/public/jobs"
            params = {"category": category, "page": 0, "count": min(limit // len(categories) + 1, 20)}
            resp = http_request("GET", url, params=params)
            if resp.status_code != 200:
                logger.debug("The Muse returned %s for %r", resp.status_code, category)
                continue
            data = resp.json()
            for item in data.get("results", []):
                job_id = str(item.get("id", ""))
                if job_id in seen:
                    continue
                seen.add(job_id)
                company = item.get("company", {})
                company_name = company.get("name", "") if isinstance(company, dict) else str(company)
                locations = item.get("locations", [])
                location = locations[0].get("name", "") if locations else "Remote"
                jobs.append({
                    "id": f"muse-{job_id}",
                    "title": item.get("name", ""),
                    "company": company_name,
                    "location": location,
                    "description": item.get("contents", ""),
                    "url": item.get("refs", {}).get("landing_page", ""),
                    "raw": item,
                })
            time.sleep(0.3)
        except Exception as e:
            logger.warning("The Muse query failed for %r: %s", category, e)
    logger.info("The Muse total: %d jobs", len(jobs))
    return jobs


# ---------------------------
# WeWorkRemotely RSS (replaces fragile HTML scraper)
# Uses official RSS feeds — stable and reliable
# ---------------------------
WWR_RSS_FEEDS = [
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-front-end-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    "https://weworkremotely.com/categories/remote-data-science-ai-jobs.rss",
    "https://weworkremotely.com/categories/remote-design-jobs.rss",
]

def parse_weworkremotely_rss(query: str = "", limit: int = 40) -> List[Dict]:
    """WeWorkRemotely via RSS feeds — reliable alternative to HTML scraping."""
    import xml.etree.ElementTree as ET
    qlow = query.lower()
    jobs = []
    seen_urls: Set[str] = set()
    for feed_url in WWR_RSS_FEEDS:
        try:
            resp = http_request("GET", feed_url)
            if resp.status_code != 200:
                continue
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                link  = (item.findtext("link")  or "").strip()
                desc  = (item.findtext("description") or "").strip()
                region = (item.findtext("{https://weworkremotely.com}region") or "Remote").strip()
                if not title or not link or link in seen_urls:
                    continue
                if qlow and qlow not in title.lower() and qlow not in desc.lower():
                    continue
                seen_urls.add(link)
                # title format is usually "CompanyName: Job Title"
                parts = title.split(":", 1)
                if len(parts) == 2:
                    company, job_title = parts[0].strip(), parts[1].strip()
                else:
                    company, job_title = "", title
                jobs.append({
                    "id": f"wwr-{hashlib.sha1(link.encode()).hexdigest()[:12]}",
                    "title": job_title,
                    "company": company,
                    "location": region,
                    "description": BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)[:3000],
                    "url": link,
                    "raw": {},
                })
                if len(jobs) >= limit:
                    break
        except Exception as e:
            logger.debug("WWR RSS %s failed: %s", feed_url, e)
        if len(jobs) >= limit:
            break
    logger.info("WeWorkRemotely RSS: %d jobs", len(jobs))
    return jobs


# ---------------------------
# GetOnBoard (free JSON API — LATAM + global tech)
# ---------------------------
def query_getonboard(query: str, limit: int = 20) -> List[Dict]:
    """GetOnBoard — tech-focused job board with free public API."""
    try:
        url = "https://www.getonbrd.com/api/v0/jobs"
        params = {"query": query or "", "page": 0, "per_page": min(limit, 10)}
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("GetOnBoard returned %s for %r", resp.status_code, query)
            return []
        data = resp.json()
        jobs = []
        for item in (data.get("data") or []):
            attrs = item.get("attributes") or {}
            company_rel = attrs.get("company") or {}
            company_data = (company_rel.get("data") or {}).get("attributes") or {}
            company_name = company_data.get("name") or attrs.get("company_name") or ""
            jobs.append({
                "id": f"gob-{item.get('id', '')}",
                "title": attrs.get("title", ""),
                "company": company_name,
                "location": attrs.get("remote_zone") or attrs.get("location") or "Remote",
                "description": BeautifulSoup(attrs.get("functions") or attrs.get("description") or "", "html.parser").get_text(" ", strip=True)[:3000],
                "url": attrs.get("applications_url") or f"https://www.getonbrd.com/jobs/{item.get('id','')}",
                "raw": item,
            })
        return jobs
    except Exception as e:
        logger.warning("GetOnBoard failed for %r: %s", query, e)
        return []


# ---------------------------
# Landing.jobs (free JSON API — European tech jobs)
# ---------------------------
def query_landingjobs(query: str, limit: int = 20) -> List[Dict]:
    """Landing.jobs — European tech job board with free public API."""
    try:
        url = "https://landing.jobs/api/v1/jobs"
        params = {"search": query or "", "num_items": min(limit, 50), "page": 1}
        resp = http_request("GET", url, params=params)
        if resp.status_code != 200:
            logger.debug("Landing.jobs returned %s for %r", resp.status_code, query)
            return []
        data = resp.json()
        jobs = []
        for item in (data.get("jobs") or []):
            slug = item.get("slug") or str(item.get("id", ""))
            jobs.append({
                "id": f"lj-{item.get('id', slug)}",
                "title": item.get("title") or "",
                "company": item.get("company_name") or "",
                "location": item.get("city") or item.get("country") or "Remote",
                "description": BeautifulSoup(item.get("description") or "", "html.parser").get_text(" ", strip=True)[:3000],
                "url": f"https://landing.jobs/jobs/{slug}",
                "raw": item,
            })
        return jobs
    except Exception as e:
        logger.warning("Landing.jobs failed for %r: %s", query, e)
        return []


# ---------------------------
# Findwork.dev (free JSON API — requires free API key: FINDWORK_API_KEY)
# Sign up at: https://findwork.dev/  → free tier, 1000 requests/month
# ---------------------------
FINDWORK_API_KEY = os.environ.get("FINDWORK_API_KEY")

def query_findwork(query: str, limit: int = 20) -> List[Dict]:
    """Findwork.dev — developer-focused job board, requires free API key."""
    if not FINDWORK_API_KEY:
        logger.debug("No FINDWORK_API_KEY; skipping findwork")
        return []
    try:
        url = "https://findwork.dev/api/jobs/"
        params = {"search": query or "", "limit": min(limit, 100)}
        headers = {"Authorization": f"Token {FINDWORK_API_KEY}"}
        resp = http_request("GET", url, params=params, headers=headers)
        if resp.status_code != 200:
            logger.debug("Findwork returned %s for %r", resp.status_code, query)
            return []
        data = resp.json()
        jobs = []
        for item in (data.get("results") or []):
            jobs.append({
                "id": f"fw-{item.get('id', '')}",
                "title": item.get("role") or "",
                "company": item.get("company_name") or "",
                "location": item.get("location") or "Remote",
                "description": item.get("text") or "",
                "url": item.get("url") or "",
                "raw": item,
            })
        return jobs
    except Exception as e:
        logger.warning("Findwork failed for %r: %s", query, e)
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
        resp = http_request("POST", endpoint, auth=(WP_USERNAME, WP_APP_PASSWORD), headers=headers, data=image_bytes)
        resp.raise_for_status()
        return resp.json().get("id")
    except Exception as e:
        logger.warning("WP media upload failed: %s", e)
        return None

# -------------------------
# Post to WordPress
# -------------------------
def post_to_wp(job: Dict, continent_id: str, country_code: str, posting_cfg: Dict) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials; cannot post.")
        return None

    # Try WP Job Manager endpoint first, fallback to regular posts
    # IMPORTANT: Use /job_listing (singular, underscore) not /job-listings (plural, hyphen)
    job_manager_endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/job_listing"
    posts_endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/posts"

    title = job.get("title") or "Job"
    company = job.get("company") or ""
    location = job.get("location") or ""
    apply_url = job.get("url") or ""
    slug = slugify(f"{title}-{company}-{location}")[:200]

    # Add continent and country to content instead of tags
    content = f"<p><strong>Company:</strong> {company}</p>"
    content += f"<p><strong>Location:</strong> {location}</p>"
    if continent_id:
        content += f"<p><strong>Region:</strong> {continent_id.replace('_', ' ').title()}</p>"
    if apply_url:
        content += f'<p><strong>Apply:</strong> <a href="{apply_url}" target="_blank" rel="noopener">{apply_url}</a></p>'
    content += "<hr/>" + (job.get("description") or "")

    # WP Job Manager payload
    job_manager_payload = {
        "title": title,
        "content": content,
        "slug": slug,
        "status": posting_cfg.get("post_status", "draft") if posting_cfg else "draft",
        "meta": {
            "_company_name": company,
            "_job_location": location,
            "_application": apply_url,
            "_job_expires": "",
            "_filled": "0"
        }
    }

    # Regular posts payload (fallback) - NO TAGS to avoid 400 errors
    posts_payload = {
        "title": title,
        "content": content,
        "slug": slug,
        "status": posting_cfg.get("post_status", "draft") if posting_cfg else "draft"
    }

    if job.get("_featured_media_id"):
        job_manager_payload["featured_media"] = job.get("_featured_media_id")
        posts_payload["featured_media"] = job.get("_featured_media_id")

    # Try WP Job Manager first
    try:
        resp = http_request("POST", job_manager_endpoint, auth=(WP_USERNAME, WP_APP_PASSWORD), json=job_manager_payload)
        if resp.status_code == 201:
            logger.info("Posted to WP Job Manager: %s", title)
            return resp.json().get("id")
        else:
            logger.debug("WP Job Manager endpoint returned %s, trying regular posts", resp.status_code)
    except Exception as e:
        logger.debug("WP Job Manager post failed: %s, trying regular posts", e)

    # Fallback to regular posts
    try:
        resp = http_request("POST", posts_endpoint, auth=(WP_USERNAME, WP_APP_PASSWORD), json=posts_payload)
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

def main():
    config = load_config()
    dedup = load_dedup()
    dedup_cfg = config.get("dedup", {}) or {}
    max_age = int(dedup_cfg.get("max_age_days") or 0)
    dedup = prune_dedup(dedup, max_age)
    orig_len = len(dedup)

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

    # ---------------------------------------------------------------
    # DIRECT COMPANY SOURCES — run once per scraper run
    # Greenhouse + Lever + The Muse pull from company ATS boards.
    # They don't take search queries; just return all open roles.
    # ---------------------------------------------------------------
    direct_candidates: List[Dict] = []
    for src in sources_cfg:
        stype = src.get("type")
        try:
            if stype == "greenhouse":
                direct_candidates += query_greenhouse(
                    companies=src.get("companies") or None,
                    limit_per_company=src.get("limit_per_company", 8),
                )
            elif stype == "lever":
                direct_candidates += query_lever(
                    companies=src.get("companies") or None,
                    limit_per_company=src.get("limit_per_company", 8),
                )
            elif stype == "themuse":
                direct_candidates += query_themuse(
                    limit=src.get("limit", 100),
                    categories=src.get("categories") or None,
                )
        except Exception as e:
            logger.warning("Direct source %s failed: %s", stype, e)

    if direct_candidates:
        logger.info("Direct company sources: %d total candidates", len(direct_candidates))
        if QUALITY_FILTER_ENABLED:
            direct_candidates, rejected = filter_jobs(direct_candidates)
            logger.info("Quality filter (direct): %d accepted, %d rejected", len(direct_candidates), len(rejected))

        for job in direct_candidates:
            hkey = (job.get("id") or job.get("url") or job.get("title") or "")
            if not hkey:
                continue
            jhash = hashlib.sha1(str(hkey).encode("utf-8")).hexdigest()
            if jhash in dedup_hashes:
                continue
            cls = classify_job(job.get("title") or "", job.get("description") or "")
            job["_classification"] = cls
            raw = job.get("raw") or {}
            domain = raw.get("company_domain") or (slugify(job.get("company") or "").replace("-", "") + ".com")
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
            post_id = post_to_wp(job, "global", "", posting_cfg)
            if post_id:
                total_new += 1
                dedup.append({
                    "hash": jhash,
                    "title": job.get("title"),
                    "company": job.get("company"),
                    "location": job.get("location"),
                    "url": job.get("url"),
                    "first_seen": int(time.time()),
                })
                dedup_hashes.add(jhash)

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
                        candidate_jobs += parse_weworkremotely_rss(query, limit=src.get("limit", 40))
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
                    elif stype == "getonboard":
                        candidate_jobs += query_getonboard(query, limit=src.get("limit", 20))
                    elif stype == "landingjobs":
                        candidate_jobs += query_landingjobs(query, limit=src.get("limit", 20))
                    elif stype == "findwork":
                        candidate_jobs += query_findwork(query, limit=src.get("limit", 20))
                    else:
                        logger.debug("Unknown source type in config: %s", stype)
                except Exception as e:
                    logger.warning("Source %s failed for query=%r: %s", stype, query, e)

                # polite pause per source
                time.sleep(0.5 + random.random())

            # Apply quality filter first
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

                # AI classification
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
