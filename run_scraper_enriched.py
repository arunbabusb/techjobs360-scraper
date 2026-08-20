#!/usr/bin/env python3
"""
Runtime enhancements for the TechJobs360 scraper.

This wrapper keeps the existing scraper entrypoint intact while adding:
- JSearch full-description enrichment via /job-details (only runs if
  JSEARCH_API_KEY/JSEARCH_OPENWEBNINJA_KEY is set and the jsearch source is
  enabled in config.yaml; both off by default)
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

def _html_text_length(value: str) -> int:
    if not value:
        return 0
    if re.search(r"<[a-zA-Z]", value):
        return len(BeautifulSoup(value, "html.parser").get_text(" ", strip=True))
    return len(value.strip())


_jsearch_details_rate_limited = False


def _enrich_jsearch_job(job: Dict) -> bool:
    """Fetch the full /job-details record for a JSearch job about to be
    published and merge in the fuller description if it's longer than what
    the /search endpoint already returned. Bounded by posting.max_results_per_run
    (only jobs that actually survive filtering/dedup get enriched), not by
    how many jobs a query happened to return.
    """
    global _jsearch_details_rate_limited
    if not scraper.JSEARCH_API_KEY or _jsearch_details_rate_limited:
        return False
    job_id = job.get("id")
    if not job_id:
        return False
    if _html_text_length(job.get("description") or "") >= FULL_DESCRIPTION_TARGET_CHARS:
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
        detail = items[0]
        description = detail.get("job_description") or detail.get("description") or ""
        if description and _html_text_length(description) > _html_text_length(job.get("description") or ""):
            job["description"] = description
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


_original_load_config = scraper.load_config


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
