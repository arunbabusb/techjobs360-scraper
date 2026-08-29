"""
Publish a batch of real jobs sourced from Indeed into WordPress.

WHY THIS SCRIPT EXISTS: the scheduled GitHub Actions pipeline (techjobs360_pipeline.py)
has been publishing zero new jobs — its scraping step (LinkedIn/Remotive/Arbeitnow) was
removed at some point and never replaced, leaving generate_rich_seo_job_content() and
publish_job_post() defined but never called. Indeed was chosen as the new source, but
Indeed access here is a Claude session tool (mcp__Indeed__search_jobs /
get_job_details) — it is NOT a public API a headless script can call on its own. So the
"fetch" step has to happen inside a Claude session (this one, or a recurring one — see
the automation options below); this script is the "publish what was fetched" half,
which a person (or a scheduled job with real WP credentials) can run safely on its own.

The INDEED_JOBS list below is a real batch fetched live via the Indeed connector
(India, Bengaluru, software-engineering search) on the date this script was written.
It is not a live API call — refreshing it means fetching a new batch through Indeed
(in a Claude session) and updating this list, or wiring up the recurring-session
automation described at the bottom of this file.

SAFETY: this publishes new, live, public posts. Defaults to --dry-run (report only);
pass --apply to actually publish. Skips any job whose title already exists on the site
so re-running this script is safe and won't create duplicates.

Usage:
    python publish_indeed_jobs.py            # dry run
    python publish_indeed_jobs.py --apply    # actually publish
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request

from techjobs360_pipeline import (
    WP_URL,
    wp_headers,
    log,
    get_or_create_category_ids,
    resolve_job_categories,
    publish_job_post,
)

# Real jobs fetched live via the Indeed connector (search: "software engineer fresher",
# Bengaluru, Karnataka, IN, fulltime) — each apply_url is Indeed's own real, working
# job-view link (a to.indeed.com short link), not a placeholder.
INDEED_JOBS = [
    {
        "title": "Software Developer / Engineer",
        "company": "Reflective Software Tech",
        "location": "Bangalore City, Bengaluru, Karnataka",
        "apply_url": "https://to.indeed.com/aa82tngk6ts7",
        "description": (
            "Role: Software Developer / Engineer. Experience: Fresher to 3 years. "
            "Develop and maintain applications using Java and Spring Boot; design and "
            "develop RESTful APIs and web services; write clean, efficient, reusable "
            "Java code; perform unit testing, debugging, and troubleshooting; "
            "participate in code reviews. Skills: Java 8/11/17+, Spring Boot REST API, "
            "SQL, Microservices, Git/GitHub; AWS, Azure, or CI/CD is a plus."
        ),
    },
    {
        "title": "Member Technical Staff (EDA / Power Estimation)",
        "company": "Siemens",
        "location": "Bengaluru, Karnataka",
        "apply_url": "https://to.indeed.com/aagw9pyw9fwf",
        "description": (
            "Join the Siemens PowerPro core R&D team developing the software engines "
            "that power RTL and gate-level power estimation. Drive the architecture of "
            "new features, build applications to aid power analysis, and develop "
            "high-performance algorithms for simulation and power estimation — an "
            "excellent opportunity for freshers and early-career engineers. "
            "Requirements: B.Tech/M.Tech in CS, EE, or a related discipline; strong "
            "foundations in C++, STL, data structures, and algorithms; basic digital "
            "design knowledge (Verilog/VHDL) is a plus; 0+ years experience welcome."
        ),
    },
    {
        "title": "Software Engineer — GE Healthcare Programs",
        "company": "NextGen Infotech",
        "location": "Bengaluru, Karnataka",
        "apply_url": "https://to.indeed.com/aa8jngsgn8dx",
        "description": (
            "Design and program modules/features for GE HealthCare's medical "
            "technology platforms. Collaborate with system engineers and frontend/"
            "software developers; apply Lean/Agile/XP and CI practices; maintain code "
            "quality through unit testing and automation; own individual module "
            "design. Requirements: bachelor's in CS or a STEM major with 2+ years "
            "experience; C++ on Linux, shell scripting; strong debugging skills; "
            "Linux OS/networking familiarity and basic Java/Python are a plus."
        ),
    },
]


def title_exists(title):
    """Best-effort duplicate check: does a published post with this exact title
    already exist? Keeps re-runs of this script from creating duplicate jobs."""
    q = urllib.parse.quote(title)
    req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts?search={q}&per_page=10&_fields=id,title")
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            existing = json.loads(res.read())
    except Exception as e:
        log(f"  [WARN] Duplicate check failed ({e}); proceeding without it.")
        return False
    return any(p.get('title', {}).get('rendered', '').strip().lower() == title.strip().lower() for p in existing)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--apply', action='store_true', help='Actually publish (default: dry run).')
    args = parser.parse_args()

    mode = "APPLY (publishing live)" if args.apply else "DRY RUN (no posts will be created)"
    log(f"Mode: {mode}")

    cat_map = get_or_create_category_ids()
    log(f"Loaded {len(cat_map)} categories.")

    published, skipped_dupe, skipped_thin, failed = 0, 0, 0, 0
    for job in INDEED_JOBS:
        if title_exists(job['title']):
            log(f"  [SKIP] '{job['title']}' — a post with this title already exists.")
            skipped_dupe += 1
            continue

        if not args.apply:
            log(f"  [DRY RUN] Would publish: '{job['title']}' at {job['company']} -> {job['apply_url']}")
            published += 1
            continue

        cat_map = cat_map or get_or_create_category_ids()
        result = publish_job_post(job, cat_map)
        if result:
            published += 1
        else:
            # publish_job_post() returns False both for a real failure and for the
            # SEO word-count gate — its own log line distinguishes which.
            failed += 1

    log(f"Done. Published: {published}, duplicates skipped: {skipped_dupe}, failed/thin: {failed}.")


if __name__ == "__main__":
    sys.exit(main())
