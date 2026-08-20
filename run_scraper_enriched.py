#!/usr/bin/env python3
"""
Runtime enhancements for the TechJobs360 scraper.

This wrapper keeps the existing scraper entrypoint intact while adding:
- broader global engineering/tech search queries
- better role classification for engineering families
"""

from typing import Dict

import job_scraper as scraper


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
