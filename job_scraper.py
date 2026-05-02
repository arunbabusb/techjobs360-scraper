#!/usr/bin/env python3
"""
TechJobs360 Job Scraper — v2
- Bulk sources (RemoteOK, Arbeitnow, Jobicy, Himalayas) fetched ONCE per run, not per query
- Query sources (Remotive, JSearch, Adzuna, Reed) called per query with rate limiting
- Quality filter tuned: description optional, short descriptions allowed
- Within-run dedup prevents same job being posted from multiple queries
- max_results_per_run enforced
- Source name tracked on every job post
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
from slugify import slugify
from datetime import datetime, timedelta

# -------------------------
# Logging
# -------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("techjobs360")

# -------------------------
# Paths & environment
# -------------------------
BASE_DIR   = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config.yaml"
DEDUP_PATH  = BASE_DIR / "posted_jobs.json"

WP_URL                 = os.environ.get("WP_URL")
WP_USERNAME            = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD        = os.environ.get("WP_APP_PASSWORD")
JSEARCH_API_KEY        = os.environ.get("JSEARCH_API_KEY")
JSEARCH_OPENWEBNINJA_KEY = os.environ.get("JSEARCH_OPENWEBNINJA_KEY")
ADZUNA_APP_ID          = os.environ.get("ADZUNA_APP_ID")
ADZUNA_APP_KEY         = os.environ.get("ADZUNA_APP_KEY")
REED_API_KEY           = os.environ.get("REED_API_KEY")
PROCESS_CONTINENT      = os.environ.get("PROCESS_CONTINENT")
AUTO_ROTATE_ENV        = os.environ.get("AUTO_ROTATE", "false").lower() in ("1", "true", "yes")

REQUESTS_TIMEOUT = 25
USER_AGENT = "TechJobs360Scraper/2.0 (+https://techjobs360.com)"

if WP_URL and not (WP_URL.startswith("http://") or WP_URL.startswith("https://")):
    logger.warning("WP_URL missing scheme — WordPress posting disabled. Set to https://techjobs360.com")
    WP_URL = None

# -------------------------
# Config & dedup helpers
# -------------------------
def load_config() -> Dict:
    if not CONFIG_PATH.exists():
        logger.error("Missing config.yaml")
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
    out = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                out.append({"hash": item, "first_seen": 0})
            elif isinstance(item, dict):
                h = item.get("hash")
                if not h:
                    key = (item.get("url") or "") + (item.get("title") or "")
                    h = hashlib.sha1(key.encode()).hexdigest()
                out.append({"hash": h, "first_seen": int(item.get("first_seen") or 0)})
    return out

def save_dedup(entries: List[Dict]):
    try:
        with open(DEDUP_PATH, "w", encoding="utf-8") as fh:
            json.dump(entries, fh, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning("Failed saving dedup file: %s", e)

def prune_dedup(dedup: List[Dict], max_age_days: int) -> List[Dict]:
    if not max_age_days:
        return dedup
    cutoff = int((datetime.utcnow() - timedelta(days=max_age_days)).timestamp())
    kept = [e for e in dedup if int(e.get("first_seen") or 0) >= cutoff]
    removed = len(dedup) - len(kept)
    if removed:
        logger.info("Pruned %d old dedup entries", removed)
    return kept

def job_hash(job: Dict) -> str:
    key = str(job.get("id") or job.get("url") or f"{job.get('title','')}-{job.get('company','')}")
    return hashlib.sha1(key.encode()).hexdigest()

# -------------------------
# HTTP with retries
# -------------------------
def http_get(url: str, **kwargs) -> requests.Response:
    headers = kwargs.pop("headers", {}) or {}
    headers.setdefault("User-Agent", USER_AGENT)
    for attempt in range(1, 5):
        try:
            return requests.get(url, timeout=REQUESTS_TIMEOUT, headers=headers, **kwargs)
        except Exception as e:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt + random.random())
    raise RuntimeError("unreachable")

def http_post(url: str, **kwargs) -> requests.Response:
    headers = kwargs.pop("headers", {}) or {}
    headers.setdefault("User-Agent", USER_AGENT)
    for attempt in range(1, 4):
        try:
            return requests.post(url, timeout=REQUESTS_TIMEOUT, headers=headers, **kwargs)
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt + random.random())
    raise RuntimeError("unreachable")

# -------------------------
# Job quality check
# -------------------------
GARBAGE_TITLE_PREFIXES = (
    "hi ", "hi!", "hey ", "hey,", "hello ", "dear ", "dear,",
    "http://", "https://", "i'd love", "i'd love", "i am a ", "i am an ",
    "please find", "please see", "thank you", "following up",
    "just wanted", "sounds good", "great,", "great!", "unfortunately",
    "interested in applying", "applying for", "looking forward",
    "i hope", "we noticed", "as discussed", "regarding the",
)

LOCATION_ONLY_TITLES = {
    "berlin", "amsterdam", "london", "paris", "tokyo", "sydney", "mumbai",
    "bangalore", "bengaluru", "new york", "san francisco", "toronto",
    "singapore", "dubai", "hong kong", "seoul", "cape town", "nairobi",
    "lagos", "cairo", "amsterdam, the netherlands", "berlin, germany",
}

def is_valid_job(job: Dict) -> tuple:
    title = (job.get("title") or "").strip()
    company = (job.get("company") or "").strip()
    url = (job.get("url") or "").strip()

    if not title:
        return False, "missing title"
    if len(title) < 8:
        return False, f"title too short: {title!r}"

    tl = title.lower()
    for prefix in GARBAGE_TITLE_PREFIXES:
        if tl.startswith(prefix):
            return False, f"garbage title pattern: {title[:50]}"
    if tl in LOCATION_ONLY_TITLES:
        return False, f"title is just a location: {title}"

    if not company:
        return False, "missing company"
    if not url:
        return False, "missing url"

    # Basic spam check
    spam = ["make money online", "get rich quick", "mlm", "pyramid scheme",
            "click here", "$$$", "easy money", "passive income scam"]
    combined = f"{title} {company}".lower()
    for kw in spam:
        if kw in combined:
            return False, f"spam keyword: {kw}"

    return True, "ok"

# -------------------------
# Source functions
# -------------------------

def fetch_remotive(query: str, limit: int = 60) -> List[Dict]:
    try:
        resp = http_get("https://remotive.com/api/remote-jobs", params={"search": query, "limit": limit})
        if resp.status_code != 200:
            return []
        return [
            {"id": j.get("id"), "title": j.get("title", ""), "company": j.get("company_name", ""),
             "location": j.get("candidate_required_location", "Remote"),
             "description": j.get("description", ""), "url": j.get("url", ""), "_source": "remotive"}
            for j in resp.json().get("jobs", [])[:limit]
        ]
    except Exception as e:
        logger.warning("Remotive error for %r: %s", query, e)
        return []

def fetch_remoteok(limit: int = 100) -> List[Dict]:
    """Fetch all RemoteOK jobs once — caller filters by keyword."""
    try:
        resp = http_get("https://remoteok.com/api")
        if resp.status_code != 200:
            return []
        data = resp.json()
        if not isinstance(data, list):
            return []
        jobs = []
        for item in data:
            if not item.get("id"):
                continue
            jobs.append({
                "id": item.get("id"), "title": item.get("position", ""),
                "company": item.get("company", ""),
                "location": item.get("location", "Remote"),
                "description": item.get("description", ""),
                "url": item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('id')}",
                "_source": "remoteok"
            })
            if len(jobs) >= limit:
                break
        return jobs
    except Exception as e:
        logger.warning("RemoteOK error: %s", e)
        return []

def fetch_arbeitnow(limit: int = 100) -> List[Dict]:
    """Fetch all Arbeitnow jobs once — caller filters by keyword."""
    try:
        resp = http_get("https://arbeitnow.com/api/job-board-api")
        if resp.status_code != 200:
            return []
        return [
            {"id": j.get("slug"), "title": j.get("title", ""), "company": j.get("company_name", ""),
             "location": j.get("location", "Remote"), "description": j.get("description", ""),
             "url": j.get("url", ""), "_source": "arbeitnow"}
            for j in resp.json().get("data", [])[:limit]
        ]
    except Exception as e:
        logger.warning("Arbeitnow error: %s", e)
        return []

def fetch_jobicy(limit: int = 50) -> List[Dict]:
    """Fetch Jobicy jobs once — caller filters by keyword."""
    try:
        resp = http_get("https://jobicy.com/api/v2/remote-jobs", params={"count": limit})
        if resp.status_code != 200:
            return []
        return [
            {"id": j.get("id"), "title": j.get("jobTitle", ""), "company": j.get("companyName", ""),
             "location": j.get("jobGeo", "Remote"), "description": j.get("jobDescription", ""),
             "url": j.get("url", ""), "_source": "jobicy"}
            for j in resp.json().get("jobs", [])
        ]
    except Exception as e:
        logger.warning("Jobicy error: %s", e)
        return []

def fetch_himalayas(query: str, limit: int = 40) -> List[Dict]:
    try:
        params = {"limit": limit}
        if query:
            params["q"] = query
        resp = http_get("https://himalayas.app/jobs/api", params=params)
        if resp.status_code != 200:
            return []
        return [
            {"id": j.get("id"), "title": j.get("title", ""),
             "company": j.get("companyName") or (j.get("company") or {}).get("name", ""),
             "location": j.get("locationRestrictions") or "Remote",
             "description": j.get("description", ""),
             "url": f"https://himalayas.app/jobs/{j.get('slug', j.get('id', ''))}",
             "_source": "himalayas"}
            for j in resp.json().get("jobs", [])[:limit]
        ]
    except Exception as e:
        logger.warning("Himalayas error for %r: %s", query, e)
        return []

def fetch_jsearch(query: str, limit: int = 20) -> List[Dict]:
    if not JSEARCH_API_KEY and not JSEARCH_OPENWEBNINJA_KEY:
        return []
    endpoints = []
    if JSEARCH_API_KEY:
        endpoints.append(("https://jsearch.p.rapidapi.com/search",
                          {"X-RapidAPI-Key": JSEARCH_API_KEY, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}))
    if JSEARCH_OPENWEBNINJA_KEY:
        endpoints.append(("https://api.openwebninja.com/jsearch/search",
                          {"x-api-key": JSEARCH_OPENWEBNINJA_KEY}))
    for url, headers in endpoints:
        try:
            num_pages = max(1, (limit + 9) // 10)
            resp = http_get(url, headers=headers, params={"query": query, "page": 1, "num_pages": num_pages})
            if resp.status_code == 200:
                return [
                    {"id": j.get("job_id"), "title": j.get("job_title", ""),
                     "company": j.get("employer_name", ""),
                     "location": j.get("job_city") or j.get("job_country", ""),
                     "description": j.get("job_description", ""),
                     "url": j.get("job_apply_link") or j.get("job_google_link", ""),
                     "_source": "jsearch"}
                    for j in resp.json().get("data", [])[:limit]
                ]
            elif resp.status_code == 429:
                logger.warning("JSearch rate limited")
        except Exception as e:
            logger.warning("JSearch error: %s", e)
    return []

def fetch_adzuna(query: str, countries: List[str], limit: int = 20) -> List[Dict]:
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        return []
    jobs = []
    for country in countries:
        try:
            resp = http_get(
                f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                params={"app_id": ADZUNA_APP_ID, "app_key": ADZUNA_APP_KEY,
                        "results_per_page": limit, "what": query, "max_days_old": 14,
                        "content-type": "application/json"}
            )
            if resp.status_code != 200:
                logger.debug("Adzuna %s returned %s", country, resp.status_code)
                continue
            for j in resp.json().get("results", []):
                co = j.get("company", {})
                loc = j.get("location", {})
                jobs.append({
                    "id": j.get("id"),
                    "title": j.get("title", ""),
                    "company": co.get("display_name", "") if isinstance(co, dict) else str(co),
                    "location": loc.get("display_name", "") if isinstance(loc, dict) else str(loc),
                    "description": j.get("description", ""),
                    "url": j.get("redirect_url", ""),
                    "_source": f"adzuna_{country}"
                })
        except Exception as e:
            logger.warning("Adzuna %s error: %s", country, e)
        time.sleep(0.3)
    return jobs

def fetch_reed(query: str, limit: int = 25) -> List[Dict]:
    if not REED_API_KEY:
        return []
    try:
        resp = http_get("https://www.reed.co.uk/api/1.0/search",
                        params={"keywords": query, "resultsToTake": min(limit, 100)},
                        auth=(REED_API_KEY, ""))
        if resp.status_code != 200:
            return []
        return [
            {"id": j.get("jobId"), "title": j.get("jobTitle", ""),
             "company": j.get("employerName", ""),
             "location": j.get("locationName", ""),
             "description": j.get("jobDescription") or j.get("jobExcerpt", ""),
             "url": j.get("jobUrl", ""), "_source": "reed"}
            for j in resp.json().get("results", [])[:limit]
        ]
    except Exception as e:
        logger.warning("Reed error: %s", e)
        return []

# -------------------------
# Filter bulk jobs by query keyword
# -------------------------
def keyword_matches(job: Dict, query: str) -> bool:
    if not query:
        return True
    q = query.lower()
    haystack = f"{job.get('title','')} {job.get('company','')} {job.get('description','')[:200]}".lower()
    # Match any word in the query
    words = [w for w in q.split() if len(w) > 2]
    return any(w in haystack for w in words) if words else True

# -------------------------
# Logo fetch
# -------------------------
def fetch_logo_media_id(company: str) -> Optional[int]:
    if not company or not WP_URL:
        return None
    domain = slugify(company).replace("-", "") + ".com"
    try:
        resp = http_get(f"https://logo.clearbit.com/{domain}")
        if resp.status_code != 200 or "image" not in resp.headers.get("content-type", ""):
            return None
        from PIL import Image
        from io import BytesIO
        img = Image.open(BytesIO(resp.content))
        img.thumbnail((300, 300))
        out = BytesIO()
        img.save(out, format="PNG")
        filename = f"{slugify(company)}-logo.png"
        r2 = http_post(
            WP_URL.rstrip("/") + "/wp-json/wp/v2/media",
            auth=(WP_USERNAME, WP_APP_PASSWORD),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            data=out.getvalue()
        )
        if r2.status_code == 201:
            return r2.json().get("id")
    except Exception:
        pass
    return None

# -------------------------
# Post to WordPress
# -------------------------
def post_to_wp(job: Dict, continent_id: str, posting_cfg: Dict) -> Optional[int]:
    if not (WP_URL and WP_USERNAME and WP_APP_PASSWORD):
        return None

    title    = (job.get("title") or "Job").strip()
    company  = (job.get("company") or "").strip()
    location = (job.get("location") or "Remote").strip()
    apply_url = (job.get("url") or "").strip()
    source   = job.get("_source", "unknown")
    desc     = job.get("description") or ""

    content = f"<p><strong>Company:</strong> {company}</p>"
    if location:
        content += f"<p><strong>Location:</strong> {location}</p>"
    if continent_id:
        content += f"<p><strong>Region:</strong> {continent_id.replace('_',' ').title()}</p>"
    content += f"<p><strong>Source:</strong> {source}</p>"
    if apply_url:
        content += f'<p><a href="{apply_url}" target="_blank" rel="noopener noreferrer"><strong>Apply Now →</strong></a></p>'
    content += "<hr/>" + desc

    payload = {
        "title": title,
        "content": content,
        "slug": slugify(f"{title}-{company}")[:180],
        "status": posting_cfg.get("post_status", "publish"),
        "meta": {
            "_company_name": company,
            "_job_location": location,
            "_application": apply_url,
            "_job_expires": "",
            "_filled": "0",
        }
    }
    if job.get("_featured_media_id"):
        payload["featured_media"] = job["_featured_media_id"]

    endpoint = WP_URL.rstrip("/") + "/wp-json/wp/v2/job_listing"
    try:
        resp = http_post(endpoint, auth=(WP_USERNAME, WP_APP_PASSWORD), json=payload)
        if resp.status_code == 201:
            return resp.json().get("id")
        # Fallback to regular posts
        if resp.status_code not in (200, 201):
            logger.debug("job_listing endpoint returned %s, trying posts fallback", resp.status_code)
            fallback = WP_URL.rstrip("/") + "/wp-json/wp/v2/posts"
            r2 = http_post(fallback, auth=(WP_USERNAME, WP_APP_PASSWORD),
                           json={k: v for k, v in payload.items() if k != "meta"})
            if r2.status_code == 201:
                return r2.json().get("id")
    except Exception as e:
        logger.error("WP post failed for %r: %s", title, e)
    return None

# -------------------------
# Classification
# -------------------------
_SENIORITY = {"senior": ["senior","sr.","lead","principal","staff","architect"],
               "junior": ["junior","jr.","entry","associate","graduate","intern"],
               "mid": ["mid","midlevel","mid-level"]}
_ROLES = {"backend": ["backend","java","golang","python","ruby","php","node","django","spring"],
           "frontend": ["frontend","react","angular","vue","javascript","typescript","css","nextjs"],
           "fullstack": ["fullstack","full stack","full-stack"],
           "data": ["data scientist","data engineer","machine learning","ml","ai","analytics","spark"],
           "devops": ["devops","sre","infrastructure","kubernetes","k8s","docker","terraform","aws","azure","gcp"],
           "mobile": ["ios","android","mobile","flutter","react native","swift","kotlin"],
           "qa": ["qa","quality assurance","test engineer","selenium","cypress","automation"]}

def classify_job(title: str, desc: str) -> Dict:
    txt = f"{title} {desc[:500]}".lower()
    seniority = next((lvl for lvl, kws in _SENIORITY.items() if any(k in txt for k in kws)), "mid")
    role = next((r for r, kws in _ROLES.items() if any(k in txt for k in kws)), "engineering")
    remote = "remote" if ("remote" in txt or "work from home" in txt) else "onsite"
    return {"seniority": seniority, "role": role, "work_type": remote}

# -------------------------
# Continent rotation
# -------------------------
def pick_continent(continents: List[str]) -> Optional[str]:
    day = datetime.utcnow().weekday()
    mapping = {0:"asia",1:"europe",2:"north_america",3:"south_america",4:"africa",5:"oceania",6:"asia"}
    target = mapping.get(day)
    return target if target in continents else (continents[0] if continents else None)

# -------------------------
# Main
# -------------------------
def main():
    config       = load_config()
    dedup        = load_dedup()
    dedup_cfg    = config.get("dedup", {}) or {}
    posting_cfg  = config.get("posting", {}) or {}
    sources_cfg  = config.get("sources", {}) or {}
    continents_cfg = config.get("continents", {}) or {}

    max_results  = int(posting_cfg.get("max_results_per_run") or 100)
    max_age      = int(dedup_cfg.get("max_age_days") or 60)

    dedup = prune_dedup(dedup, max_age)
    dedup_hashes: Set[str] = {d["hash"] for d in dedup if d.get("hash")}
    orig_len = len(dedup)

    def src_enabled(name: str) -> bool:
        return bool((sources_cfg.get(name) or {}).get("enabled", False))

    def src_limit(name: str, default: int) -> int:
        return int((sources_cfg.get(name) or {}).get("limit", default))

    # -------------------------
    # Determine continents
    # -------------------------
    continents = [c for c, d in continents_cfg.items()
                  if isinstance(d, dict) and d.get("enabled", False)]

    if PROCESS_CONTINENT:
        continents = [c for c in continents if c == PROCESS_CONTINENT]

    auto_rotate = AUTO_ROTATE_ENV or config.get("auto_rotate", False)
    if auto_rotate and not PROCESS_CONTINENT:
        pick = pick_continent(continents)
        if pick:
            continents = [pick]
            logger.info("AUTO_ROTATE → continent: %s", pick)

    logger.info("Processing continents: %s", ", ".join(continents) or "none")
    logger.info("Max results this run: %d", max_results)

    total_new = 0

    for cont_id in continents:
        if total_new >= max_results:
            logger.info("Reached max_results_per_run (%d), stopping.", max_results)
            break

        cont_data = continents_cfg.get(cont_id, {})
        queries   = cont_data.get("queries", [])
        logger.info("=== Continent: %s | %d queries ===", cont_id.upper(), len(queries))

        # ----------------------------------------
        # STEP 1: Fetch bulk sources ONCE per continent
        # ----------------------------------------
        bulk_cache: Dict[str, List[Dict]] = {}

        if src_enabled("remoteok"):
            logger.info("Fetching RemoteOK (bulk)...")
            bulk_cache["remoteok"] = fetch_remoteok(limit=src_limit("remoteok", 100))
            logger.info("  RemoteOK: %d jobs cached", len(bulk_cache["remoteok"]))
            time.sleep(1)

        if src_enabled("arbeitnow"):
            logger.info("Fetching Arbeitnow (bulk)...")
            bulk_cache["arbeitnow"] = fetch_arbeitnow(limit=src_limit("arbeitnow", 100))
            logger.info("  Arbeitnow: %d jobs cached", len(bulk_cache["arbeitnow"]))
            time.sleep(1)

        if src_enabled("jobicy"):
            logger.info("Fetching Jobicy (bulk)...")
            bulk_cache["jobicy"] = fetch_jobicy(limit=src_limit("jobicy", 100))
            logger.info("  Jobicy: %d jobs cached", len(bulk_cache["jobicy"]))
            time.sleep(1)

        # ----------------------------------------
        # STEP 2: Per-query processing
        # ----------------------------------------
        for query in queries:
            if total_new >= max_results:
                break

            logger.info("--- Query: %r ---", query)
            candidates: List[Dict] = []

            # Query-based sources
            if src_enabled("remotive"):
                jobs = fetch_remotive(query, limit=src_limit("remotive", 60))
                candidates += jobs
                logger.debug("  remotive: %d", len(jobs))
                time.sleep(0.5 + random.random() * 0.5)

            if src_enabled("himalayas"):
                jobs = fetch_himalayas(query, limit=src_limit("himalayas", 40))
                candidates += jobs
                logger.debug("  himalayas: %d", len(jobs))
                time.sleep(0.5 + random.random() * 0.5)

            if src_enabled("jsearch"):
                jobs = fetch_jsearch(query, limit=src_limit("jsearch", 20))
                candidates += jobs
                logger.debug("  jsearch: %d", len(jobs))
                time.sleep(1 + random.random())

            if src_enabled("adzuna"):
                az_cfg = sources_cfg.get("adzuna", {})
                countries = az_cfg.get("countries", ["us"])
                jobs = fetch_adzuna(query, countries=countries, limit=src_limit("adzuna", 20))
                candidates += jobs
                logger.debug("  adzuna: %d", len(jobs))
                time.sleep(1)

            if src_enabled("reed"):
                jobs = fetch_reed(query, limit=src_limit("reed", 25))
                candidates += jobs
                logger.debug("  reed: %d", len(jobs))
                time.sleep(0.5)

            # Filter bulk cache by this query's keywords
            for src_name, bulk_jobs in bulk_cache.items():
                matched = [j for j in bulk_jobs if keyword_matches(j, query)]
                candidates += matched
                logger.debug("  %s (bulk filter): %d/%d", src_name, len(matched), len(bulk_jobs))

            logger.info("  Total candidates: %d", len(candidates))

            # ----------------------------------------
            # STEP 3: Validate, dedup, post
            # ----------------------------------------
            accepted = rejected = skipped = 0
            for job in candidates:
                if total_new >= max_results:
                    break

                valid, reason = is_valid_job(job)
                if not valid:
                    rejected += 1
                    logger.debug("  REJECT [%s]: %s", reason, job.get("title", "")[:50])
                    continue

                h = job_hash(job)
                if h in dedup_hashes:
                    skipped += 1
                    continue

                # Try logo upload (non-blocking)
                try:
                    media_id = fetch_logo_media_id(job.get("company", ""))
                    if media_id:
                        job["_featured_media_id"] = media_id
                except Exception:
                    pass

                post_id = post_to_wp(job, cont_id, posting_cfg)
                if post_id:
                    total_new += 1
                    accepted += 1
                    dedup_hashes.add(h)
                    dedup.append({
                        "hash": h,
                        "title": job.get("title"),
                        "company": job.get("company"),
                        "url": job.get("url"),
                        "source": job.get("_source"),
                        "first_seen": int(time.time())
                    })
                    logger.info("  POSTED [%s] %s @ %s", job.get("_source","?"),
                                job.get("title","")[:50], job.get("company","")[:30])
                else:
                    logger.debug("  WP post failed: %s", job.get("title","")[:50])

            logger.info("  Query done: +%d posted | %d rejected | %d already seen",
                        accepted, rejected, skipped)
            time.sleep(1 + random.random())

    # ----------------------------------------
    # Save dedup
    # ----------------------------------------
    if len(dedup) != orig_len:
        save_dedup(dedup)
        logger.info("Saved dedup with %d entries (+%d new)", len(dedup), len(dedup) - orig_len)

    logger.info("=" * 50)
    logger.info("RUN COMPLETE — Total new jobs posted: %d / %d max", total_new, max_results)
    logger.info("=" * 50)


if __name__ == "__main__":
    main()
