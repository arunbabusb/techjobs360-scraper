# TechJobs360 Scraper

## Overview
Automated Python scraper for posting tech jobs to a WordPress job board (WP Job Manager).

### Job Sources

Six sources are enabled by default, each queried directly against its own
free, public JSON API and each returning full job descriptions:

- Remotive
- RemoteOK
- Arbeitnow
- Jobicy
- Himalayas
- The Muse

Excerpt-only APIs (Adzuna, Reed) are not used — they only ever returned
~500-character truncated snippets with no full-description endpoint.

The quality filter (`job_quality_filter.py`) additionally rejects any listing
whose description reads as a truncated excerpt (ends in an ellipsis, or is
too short to be a standalone posting) regardless of which source it came
from, so a source that starts truncating gets caught automatically.

#### Optional paid source: JSearch (disabled by default)

`jsearch` (RapidAPI JSearch / OpenWeb Ninja marketplace connector,
`jsearch.p.rapidapi.com`) is wired into `job_scraper.py` and `config.yaml`
but **disabled by default** — it's metered/paid, unlike the six free sources
above. Unlike Adzuna/Reed, JSearch's `/search` endpoint's `job_description`
field is the full description text scraped from the original job posting,
not a short excerpt (per JSearch's own API documentation on RapidAPI); when
run via `run_scraper_enriched.py` (the entrypoint the workflow uses), any
JSearch job about to be published whose description is still short also gets
a `/job-details` lookup to fill in the full text, highlights, skills,
benefits and salary before it's posted. `job_quality_filter.py`'s
ellipsis/too-short truncation guard applies to `jsearch` jobs exactly the
same as every other source, as a safety net.

To turn it on:
1. Get a RapidAPI key for JSearch (or an OpenWeb Ninja key) — this is a paid,
   metered API.
2. Add it as a GitHub Actions secret named `JSEARCH_API_KEY` (or
   `JSEARCH_OPENWEBNINJA_KEY`) in this repo's Settings → Secrets → Actions.
3. In `config.yaml`, set `sources.jsearch.enabled: true`.

Without both of those, `jsearch` is skipped entirely and the scraper runs on
the six free sources only — it will never silently start spending money.

## Scraping Policy and Compliance Steps
- **Privacy**: Only public job info is processed—title, company, location, logo, description, source, expiry. No personal or sensitive data is ever collected/posted.
- **Renewal/Expiry**: Jobs are regularly checked for expiry based on either posting date or provided deadlines, and expired jobs are removed.
- **Deduplication**: Each job is checked for duplicates by job ID and by title/company combo; previously posted jobs are never re-added.
- **Logo Accessibility**: Logos are uploaded with descriptive alt text (company/name) for accessibility.
- **Source Attribution**: All posts add explicit source attribution to the original publisher.

## Usage
- Set WP credentials in environment (`WP_URL`, `WP_USERNAME`, `WP_APP_PASSWORD`).
- Run `run_scraper_enriched.py` (Python 3) with scheduler/cron — this is the
  entrypoint used by `.github/workflows/scraper.yml`.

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
- some sources occasionally serve one company's "About Us" boilerplate on a
  different company's job; a leading paragraph that doesn't name the actual
  employer is now stripped.

These fixes apply automatically to new jobs. To correct the existing
backlog, run the **Backfill Listing Badges & Description Fixes** workflow
(Actions tab) — dry-run first, then with `execute = true`.

Thousands of already-published listings predate the source cleanup above and
carry a truncated Adzuna/Reed excerpt as their description. Those can't be
upgraded in place (the excerpt sources never returned full text) — run the
**Cleanup Junk Job Listings** workflow with `purge_truncated = true` (dry-run
first) to remove them from the site.

## Compliance Notes
This project strictly avoids scraping or publishing any personal, sensitive, or user-identifiable data. Only open employment/listing information is processed, with full attribution and deletion of expired content.
