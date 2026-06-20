# TechJobs360 Scraper

## Overview
Automated Python scraper for posting tech jobs (from JSearch API) to a WordPress job board (WP Job Manager).

### JSearch API Endpoints

This scraper utilizes **ALL 4 JSearch API endpoints** for comprehensive job data:

1. **Job Search** (`/search`) - Primary endpoint for discovering jobs
   - Searches for jobs based on query, location, and filters
   - Supports pagination for bulk job collection
   - Filters: date_posted, country, employment_type, etc.

2. **Job Details** (`/job-details`) - Enhanced job information
   - Fetches detailed information for specific job IDs
   - Provides comprehensive job descriptions
   - Returns job highlights and requirements

3. **Job Salary** (`/salary`) - Salary estimations
   - Estimates salary ranges for job titles
   - Location-specific salary data
   - Currency-aware salary information

4. **Company Job Salary** (`/company-job-salary`) - Company-specific salary data
   - Salary ranges for specific company + job title combinations
   - More accurate than general salary estimates
   - Helps candidates understand company compensation

### Enhanced Features

✅ **Multi-Endpoint Integration** - Enriches each job with data from multiple API calls
✅ **Salary Information** - Automatically adds salary ranges to job listings
✅ **Job Highlights** - Displays key job requirements and benefits
✅ **Smart Rate Limiting** - Prevents API throttling with intelligent delays
✅ **Error Handling** - Gracefully handles API failures and continues scraping

## Scraping Policy and Compliance Steps
- **Privacy**: Only public job info is processed—title, company, location, logo, description, source, expiry. No personal or sensitive data is ever collected/posted.
- **Renewal/Expiry**: Jobs are regularly checked for expiry based on either posting date or provided deadlines, and expired jobs are removed.
- **Deduplication**: Each job is checked for duplicates by job ID and by title/company combo; previously posted jobs are never re-added.
- **Logo Accessibility**: Logos are uploaded with descriptive alt text (company/name) for accessibility.
- **Source Attribution**: All posts add explicit source attribution (‘Powered by JSearch API’ plus original publisher).

## Attribution
Job data is powered by [JSearch API](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/) and original listing sources.

## Usage
- Set WP/App credentials and RapidAPI key in environment.
- Run `job_scraper.py` (Python 3) with scheduler/cron.

## Job Categories
Every posted job is filed under WP Job Manager `job-categories` terms:

- **Role** — one per job, from `ROLE_CATEGORY_LABELS` in `job_scraper.py`. The
  taxonomy covers the full software + engineering spread:

  | Software & Data | Infra & Ops | Engineering disciplines |
  |---|---|---|
  | Software Engineering, Backend, Frontend, Full Stack, Mobile, Data & AI, Game Development, UI/UX Design, QA & Testing | DevOps & SRE (incl. cloud), Cybersecurity, Systems & Networking | Mechanical, Electrical, Civil, Manufacturing, Hardware, Chemical, Biomedical, Engineering Management, Project Management |

  **How classification works (`classify_job`):** keywords are matched on **word
  boundaries** with **specificity scoring** — the title is scored first (the
  strongest signal), the description only as a fallback, and the highest-scoring
  role wins (ties broken by `ROLE_PRIORITY`). This fixes the old substring bug
  where `"java"` matched inside `"javascript"` (filing every JS job under
  Backend) and `"ml"` matched inside `"html"`. Generic *Software Engineer* /
  *Software Developer* titles that match no specific sub-role get the neutral
  **Software Engineering** category via a low-priority fallback rather than being
  left uncategorised. Roughly 83% of real listings now land in a category by
  title alone (higher at scrape time, when descriptions are available);
  non-tech titles are deliberately left uncategorised rather than force-fit.
  Regression coverage lives in `test_classification.py` (`python3 test_classification.py`, no API keys needed).
- **Experience level** — assigned when a listing is early-career, so the
  homepage's "Fresher Jobs" / "Off-Campus" sections actually fill up:
  - `Fresher & Entry-Level` → slug **`fresher`** → archive `/?job_listing_category=fresher`
  - `Off-Campus Drive` → slug **`off-campus`** → archive `/?job_listing_category=off-campus`

  A job can carry more than one of these (an off-campus drive is also
  entry-level). Detection lives in `seniority_category_terms()` in `job_scraper.py`.

**One-time setup after deploying this change:**
1. Run the **Backfill Job Categories** workflow (Actions tab) — dry-run first,
   then with `execute = true` — to categorise the existing job backlog. New jobs
   are categorised automatically at scrape time.
2. Deploy **`techjobs360-homepage-chips-fix.php`** (Code Snippets / mu-plugins),
   then purge the page cache. The homepage quick-filter chips were all wired to a
   misaligned list of keyword searches (clicking "Bengaluru" ran a *Python* search,
   "Fresher" ran *React*, etc.); the snippet rewrites every chip on the front page
   to the right destination — city chips to location searches, **Fresher** /
   **Off-Campus** to `/?job_listing_category=fresher` / `=off-campus`, **Remote
   India** to `/?job_listing_region=india`, and the skill chips to their matching
   keyword. Point any matching nav-menu items at the same URLs by hand — the
   snippet only rewrites the front page.

## Compliance Notes
This project strictly avoids scraping or publishing any personal, sensitive, or user-identifiable data. Only open employment/listing information is processed, with full attribution and deletion of expired content.
