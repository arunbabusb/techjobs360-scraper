#!/usr/bin/env python3
"""
Runtime enhancements for the TechJobs360 scraper.

This wrapper keeps the existing scraper entrypoint intact while adding:
- JSearch full-description enrichment via /job-details
- JSearch highlights, skills, benefits, and salary sections
- broader global engineering/tech search queries
- better role classification for engineering families
"""

import html
import random
import re
import time
from typing import Dict, List, Optional

from bs4 import BeautifulSoup

import job_scraper as scraper


FULL_DESCRIPTION_TARGET_CHARS = 1200

EXTRA_ENGINEERING_QUERIES = [
    "embedded software engineer",
    "systems engineer",
    "network engineer",
    "cybersecurity engineer",
    "electronics engineer",
    "robotics engineer",
    "control systems engineer",
    "industrial engineer",
    "chemical engineer",
    "engineering manager",
]

ROLE_KEYWORD_EXTENSIONS = {
    "devops": ["systems engineer", "network engineer"],
    "security": ["cybersecurity", "security engineer"],
    "mechanical": ["robotics engineer", "aerospace engineer", "automotive engineer"],
    "electrical": ["electronics engineer", "control systems engineer"],
    "manufacturing": ["chemical engineer"],
    "hardware": ["embedded software engineer"],
    "project_management": ["engineering manager"],
}

_original_load_config = scraper.load_config


def _html_text_length(value: str) -> int:
    if not value:
        return 0
    if re.search(r"<[a-zA-Z]", value):
        return len(BeautifulSoup(value, "html.parser").get_text(" ", strip=True))
    return len(value.strip())


def _append_html_list_section(parts: List[str], heading: str, values) -> None:
    if not values:
        return
    if isinstance(values, str):
        values = [line.strip(" -\t") for line in re.split(r"\n+", values) if line.strip(" -\t")]
    if not isinstance(values, list):
        return
    items = [str(value).strip() for value in values if str(value).strip()]
    if not items:
        return
    rendered = "".join(f"<li>{html.escape(item)}</li>" for item in items[:12])
    parts.append(f"<h3>{html.escape(heading)}</h3><ul>{rendered}</ul>")


def _format_salary_range(item: Dict) -> str:
    min_salary = item.get("job_min_salary")
    max_salary = item.get("job_max_salary")
    currency = item.get("job_salary_currency") or item.get("salary_currency") or ""
    period = item.get("job_salary_period") or item.get("salary_period") or ""

    if min_salary in (None, "") and max_salary in (None, ""):
        return ""

    def _fmt(value) -> str:
        try:
            return f"{float(value):,.0f}"
        except Exception:
            return str(value)

    prefix = f"{currency} " if currency else ""
    suffix = f" per {str(period).lower()}" if period else ""
    if min_salary not in (None, "") and max_salary not in (None, ""):
        return f"{prefix}{_fmt(min_salary)} - {_fmt(max_salary)}{suffix}"
    value = min_salary if min_salary not in (None, "") else max_salary
    label = "from" if min_salary not in (None, "") else "up to"
    return f"{label} {prefix}{_fmt(value)}{suffix}"


def _build_jsearch_description(item: Dict) -> str:
    parts: List[str] = []
    description = item.get("job_description") or item.get("description") or ""
    if description:
        parts.append(description)

    highlights = item.get("job_highlights") or {}
    if isinstance(highlights, dict):
        for heading, values in highlights.items():
            _append_html_list_section(parts, str(heading).replace("_", " ").title(), values)

    _append_html_list_section(parts, "Required Skills", item.get("job_required_skills"))
    _append_html_list_section(parts, "Benefits", item.get("job_benefits"))

    salary = _format_salary_range(item)
    if salary:
        parts.append(f"<h3>Salary</h3><p>{html.escape(salary)}</p>")

    return "\n".join(part for part in parts if part)


def _jsearch_location(item: Dict, fallback_location: Optional[str] = None) -> str:
    explicit = item.get("job_location") or item.get("location")
    if explicit:
        return explicit
    pieces = []
    for key in ("job_city", "job_state", "job_country"):
        value = item.get(key)
        if value and value not in pieces:
            pieces.append(str(value))
    return ", ".join(pieces) or (fallback_location or "")


def _jsearch_apply_url(item: Dict) -> str:
    apply_options = item.get("apply_options")
    if isinstance(apply_options, list):
        for option in apply_options:
            if isinstance(option, dict) and option.get("apply_link"):
                return option["apply_link"]
    return item.get("job_apply_link") or item.get("apply_link") or item.get("url") or item.get("job_google_link") or ""


def _jsearch_job_from_item(item: Dict, fallback_location: Optional[str] = None) -> Dict:
    return {
        "id": item.get("job_id") or item.get("id"),
        "title": item.get("job_title") or item.get("title"),
        "company": item.get("employer_name") or item.get("company"),
        "location": _jsearch_location(item, fallback_location),
        "description": _build_jsearch_description(item),
        "url": _jsearch_apply_url(item),
        "raw": item,
    }


def _merge_jsearch_detail(job: Dict, detail_item: Dict) -> None:
    enriched = _jsearch_job_from_item(detail_item, job.get("location"))
    for field in ("title", "company", "location", "url"):
        if enriched.get(field):
            job[field] = enriched[field]

    if _html_text_length(enriched.get("description") or "") > _html_text_length(job.get("description") or ""):
        job["description"] = enriched["description"]

    raw = {}
    if isinstance(job.get("raw"), dict):
        raw.update(job["raw"])
    raw.update(detail_item)
    job["raw"] = raw


_jsearch_details_rate_limited = False


def _enrich_jsearch_job(job: Dict) -> bool:
    """Fetch the full /job-details record for a single JSearch job and merge
    it in, upgrading the short /search-endpoint snippet to the full
    description, highlights, skills, benefits and salary.

    Called from post_to_wp() (below) on the one job that's actually about to
    be published, rather than on the first few jobs of every search query
    regardless of whether they survive quality filtering and dedup. That
    used to cap enrichment at DEFAULT_JSEARCH_DETAILS_LIMIT (3) jobs per
    query, so most posted jobs kept the truncated search snippet as their
    full description. Tying enrichment to "about to be posted" instead gives
    every published JSearch job a full description while keeping the number
    of /job-details calls bounded by posting.max_results_per_run (which the
    site owner already controls), not by how many jobs a query happened to
    return.
    """
    global _jsearch_details_rate_limited
    if not scraper.JSEARCH_API_KEY or _jsearch_details_rate_limited:
        return False
    job_id = job.get("id")
    if not job_id:
        return False

    raw = job.get("raw") if isinstance(job.get("raw"), dict) else {}
    if raw.get("job_highlights") and _html_text_length(job.get("description") or "") >= FULL_DESCRIPTION_TARGET_CHARS:
        return False

    headers = {
        "X-RapidAPI-Key": scraper.JSEARCH_API_KEY,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        "Accept": "application/json",
    }
    try:
        resp = scraper.http_request(
            "GET",
            "https://jsearch.p.rapidapi.com/job-details",
            headers=headers,
            params={"job_id": job_id, "extended_publisher_details": "false"},
        )
        if resp.status_code == 429:
            scraper.logger.warning("JSearch detail enrichment hit rate limit; keeping search descriptions for the rest of this run")
            _jsearch_details_rate_limited = True
            return False
        if resp.status_code != 200:
            scraper.logger.debug("JSearch details returned %s for job_id=%s", resp.status_code, job_id)
            return False
        items = resp.json().get("data") or []
        if not items:
            return False
        _merge_jsearch_detail(job, items[0])
        time.sleep(0.2 + random.random() * 0.2)
        return True
    except Exception as exc:
        scraper.logger.debug("JSearch detail enrichment failed for job_id=%s: %s", job_id, exc)
        return False


_original_post_to_wp = scraper.post_to_wp


def post_to_wp(job: Dict, continent_id: str, country_code: str, posting_cfg: Dict):
    if job.get("source") == "jsearch" and _html_text_length(job.get("description") or "") < FULL_DESCRIPTION_TARGET_CHARS:
        if _enrich_jsearch_job(job):
            scraper.logger.info("JSearch detail enrichment upgraded description for %r", job.get("title"))
    return _original_post_to_wp(job, continent_id, country_code, posting_cfg)


def query_jsearch(query: str, location: Optional[str] = None, per_page: int = 20) -> List[Dict]:
    results: List[Dict] = []

    if scraper.JSEARCH_API_KEY:
        try:
            headers = {
                "X-RapidAPI-Key": scraper.JSEARCH_API_KEY,
                "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
                "Accept": "application/json",
            }
            num_pages = max(1, (per_page + 9) // 10)
            params = {"query": query or "", "location": location or "", "page": 1, "num_pages": num_pages}
            resp = scraper.http_request("GET", "https://jsearch.p.rapidapi.com/search", headers=headers, params=params)
            if resp.status_code == 200:
                results = [_jsearch_job_from_item(item, location) for item in resp.json().get("data", [])]
                scraper.logger.info("RapidAPI JSearch returned %d jobs", len(results))
                return results
            if resp.status_code == 429:
                scraper.logger.warning("RapidAPI rate limit (429), trying OpenWeb Ninja fallback")
            else:
                scraper.logger.warning("RapidAPI returned %s, trying OpenWeb Ninja fallback", resp.status_code)
        except Exception as exc:
            scraper.logger.warning("RapidAPI JSearch failed: %s, trying OpenWeb Ninja fallback", exc)

    if scraper.JSEARCH_OPENWEBNINJA_KEY:
        try:
            headers = {"x-api-key": scraper.JSEARCH_OPENWEBNINJA_KEY, "Accept": "application/json"}
            params = {"query": query or "", "location": location or "", "page": 1, "num_pages": 1}
            resp = scraper.http_request("GET", "https://api.openwebninja.com/jsearch/search", headers=headers, params=params)
            if resp.status_code == 200:
                results = [_jsearch_job_from_item(item, location) for item in resp.json().get("data", [])]
                scraper.logger.info("OpenWeb Ninja JSearch returned %d jobs", len(results))
                return results
            scraper.logger.warning("OpenWeb Ninja returned %s", resp.status_code)
        except Exception as exc:
            scraper.logger.warning("OpenWeb Ninja JSearch failed: %s", exc)

    if not scraper.JSEARCH_API_KEY and not scraper.JSEARCH_OPENWEBNINJA_KEY:
        scraper.logger.debug("No JSearch API keys set; skipping jsearch")
    return results


def load_config_with_global_engineering_queries() -> Dict:
    config = _original_load_config()

    for continent in (config.get("continents") or {}).values():
        if not isinstance(continent, dict):
            continue
        queries = continent.setdefault("queries", [])
        for query in EXTRA_ENGINEERING_QUERIES:
            if query not in queries:
                queries.append(query)

    classification_roles = ((config.get("classification") or {}).get("roles") or {})
    for role, keywords in ROLE_KEYWORD_EXTENSIONS.items():
        role_keywords = classification_roles.setdefault(role, [])
        for keyword in keywords:
            if keyword not in role_keywords:
                role_keywords.append(keyword)
    return config


def install_runtime_enhancements() -> None:
    scraper.query_jsearch = query_jsearch
    scraper.load_config = load_config_with_global_engineering_queries
    scraper.post_to_wp = post_to_wp
    for role, keywords in ROLE_KEYWORD_EXTENSIONS.items():
        role_keywords = scraper.ROLE_KEYWORDS.setdefault(role, [])
        for keyword in keywords:
            if keyword not in role_keywords:
                role_keywords.append(keyword)


def main() -> None:
    install_runtime_enhancements()
    scraper.main()


if __name__ == "__main__":
    main()
