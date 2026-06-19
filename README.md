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

- **Role** — Backend Development, Data & AI, DevOps & SRE, Mobile Development, … (one per job, from `ROLE_CATEGORY_LABELS`).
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
2. Run `python3 apply_homepage_chips_fix.py` (or trigger the **Apply Homepage
   Chips & Category Card Fix** GitHub Action) to install
   **`techjobs360-homepage-chips-fix.php`** as a live WordPress plugin via the
   REST API — no manual Code Snippets / wp-admin paste needed. Then purge the
   page cache (LiteSpeed / QUIC.cloud) so the cached homepage is regenerated
   with the corrected hrefs. The fix covers two bugs:
   - The homepage quick-filter chips were all wired to a misaligned list of
     keyword searches (clicking "Bengaluru" ran a *Python* search, "Fresher"
     ran *React*, etc.); it rewrites every chip on the front page to the right
     destination — city chips to location searches, **Fresher** /
     **Off-Campus** to `/?job_listing_category=fresher` / `=off-campus`,
     **Remote India** to `/?job_listing_region=india`, and the skill chips to
     their matching keyword.
   - The "Browse by Category" cards used `?job_category=`, a query param WP Job
     Manager has never recognized (the real one is `?job_listing_category=`),
     and most pointed at slugs that were never created as real taxonomy terms
     at all. The fix repoints all 12 cards at real, populated `job-categories`
     terms and fills in each card's "N jobs" badge from the term's live post
     count.

   Point any matching nav-menu items at the same URLs by hand — the fix only
   rewrites the front page.

## Compliance Notes
This project strictly avoids scraping or publishing any personal, sensitive, or user-identifiable data. Only open employment/listing information is processed, with full attribution and deletion of expired content.
