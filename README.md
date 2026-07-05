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

## Repository Layout
- Root: the scraper, backfill/maintenance scripts, and the WP snippet files/workflows actively use.
- `docs/guides/`: historical deployment notes, fix write-ups, and setup guides (reference only, not read by any script).
- `docs/legacy-css/`: superseded CSS snapshots and preview pages kept for reference; the CSS actually applied to the site lives in `apply_css.py`.
- `techjobs360-job-board-pro/`: the standalone WP Job Board Pro plugin.

## Security Notes
- No secrets are committed to this repo — WordPress and API credentials are read from environment variables / GitHub Actions secrets only (see `.env.example`, `SETUP_SECRETS.md` in `docs/guides/`).
- Any one-off WordPress deploy script that gates access with a hardcoded token must never be committed — write it locally, run it, then delete it without committing. (A prior script of this kind, `deploy-speed-fix.php`, has been removed from this repo.)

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
2. Deploy **`techjobs360-homepage-chips-fix.php`** (Code Snippets / mu-plugins),
   then purge the page cache. The homepage quick-filter chips were all wired to a
   misaligned list of keyword searches (clicking "Bengaluru" ran a *Python* search,
   "Fresher" ran *React*, etc.); the snippet rewrites every chip on the front page
   to the right destination — city chips to location searches, **Fresher** /
   **Off-Campus** to `/?job_listing_category=fresher` / `=off-campus`, **Remote
   India** to `/?job_listing_region=india`, and the skill chips to their matching
   keyword. Point any matching nav-menu items at the same URLs by hand — the
   snippet only rewrites the front page.
3. Deploy **`techjobs360-location-filter.php`** (Code Snippets / mu-plugins),
   then purge the page cache. Every scraped job already carries a
   `job_listing_region` term, but the only way to reach it was a static
   homepage link to its taxonomy archive — the job search page itself had no
   way to filter by location. This snippet adds a "Location" dropdown to the
   `[jobs]` search form (continents with countries nested underneath); picking
   a continent also matches jobs tagged with countries nested under it.
4. Deploy **`techjobs360-location-sidebar.php`** (Code Snippets / mu-plugins),
   then purge the page cache. Adds a "Location" section (continent > country)
   to the `/jobs/` page's existing sidebar, next to "Category" and "Job Type" —
   each link goes to that region's `/?job_listing_region={slug}` taxonomy
   archive (the same destinations the homepage chips already use), so visitors
   browsing `/jobs/` can discover those archives instead of only reaching them
   via the homepage. This is separate from `techjobs360-location-filter.php`'s
   search-form dropdown (which filters the `/jobs/` results themselves); the
   two can be deployed together.

   Steps 3 and 4 can also be deployed automatically by running the **Deploy
   TechJobs360 PHP Snippets** workflow (Actions tab) instead of pasting them in
   by hand — it installs/activates each file as its own plugin via the WP
   Plugins REST API (`deploy_php_snippets.py`), and re-running it after an edit
   redeploys only the files whose `Version` header changed. Still purge the
   page cache afterward.

## Listing Quality Fixes (header badges, descriptions)

Three bugs in the per-job header card and description were fixed in
`job_scraper.py` and `run_scraper_enriched.py`:
- the location/region badge could name the wrong continent instead of the
  job's actual location,
- badges could visually fuse together (e.g. "KarnatakaSeniorAfrica") because
  they weren't separated by whitespace,
- a company blurb containing a word like "leading" could false-match the
  "lead" seniority keyword and mislabel a listing "Senior",
- JSearch occasionally serves one company's "About Us" boilerplate on a
  different company's job; a leading paragraph that doesn't name the actual
  employer is now stripped.

These fixes apply automatically to new jobs. To correct the existing
backlog, run the **Backfill Listing Badges & Description Fixes** workflow
(Actions tab) — dry-run first, then with `execute = true`. Note: it cannot
upgrade already-published short/truncated JSearch descriptions to the full
text (that requires the original JSearch job_id, which isn't stored on
already-published posts) — only newly scraped jobs get the full description.

## Compliance Notes
This project strictly avoids scraping or publishing any personal, sensitive, or user-identifiable data. Only open employment/listing information is processed, with full attribution and deletion of expired content.
