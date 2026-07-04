# TJ360 Job Intelligence Pro (v2.0.0)

Standalone WordPress plugin that automatically categorizes, standardizes and
enriches **every** job listing that enters techjobs360.com — from the GitHub
scraper, Apify/Make.com webhooks (REST), WP All Import, or manual posting —
so **no job is ever left uncategorized** and every smart filter stays populated.

## What every job comes out with

| Output | Where it goes | Consumed by |
|---|---|---|
| Role category (primary + up to 2 secondary) | `job_listing_category` terms | Category filter, homepage sections |
| Fresher / Off-Campus terms | `job_listing_category` (`fresher`, `off-campus`) | Homepage chips |
| Guaranteed catch-all | `Other Tech` (`other-tech`) when nothing matches | No "Uncategorized" ever |
| Location | `job_listing_region` terms (continent > country, scraper-identical slugs) + `_tj360_country/_tj360_city/_tj360_state` meta | Location filter tree |
| Work mode | `_tj_work_mode` = `remote` \| `hybrid` \| `onsite` | techjobs360-smart-filters.php |
| Seniority | `_tj_seniority` = `fresher` \| `junior` \| `mid` \| `senior` | techjobs360-smart-filters.php |
| Salary | `_tj_salary_min` / `_tj_salary_max` (annualized), `_tj_salary_currency`, `_tj360_salary_band` | Salary facet |
| Employment type | `job_listing_type` term (only if the job has none) | Job type filter |
| Skills | `tj360_skill` taxonomy + `_tj360_skills` JSON meta | Skill pages/filters |
| Dedupe fingerprint | `_tj360_fingerprint`, duplicates flagged `_tj360_duplicate_of` and unpublished | Aggregator hygiene |
| Confidence | `_tj360_confidence` (0-100) + score breakdown | Admin review |

All meta values use **exactly the vocabulary and slugs the live site already
uses** (same as `job_scraper.py` and `techjobs360-smart-filters.php`), so the
plugin enriches the existing filter system instead of creating a parallel one.

## How ingestion works (why jobs were uncategorized before)

`save_post` fires **before** the REST API writes `_job_location` /
`_company_name`, so classifying there sees empty fields for every scraper and
webhook job. This plugin therefore hooks:

1. `rest_after_insert_job_listing` — scraper / Apify / Make.com jobs, after meta is saved
2. `save_post_job_listing` (prio 99) — admin edits and WPJM front-end submissions
3. `pmxi_saved_post` — WP All Import
4. **A 15-minute background sweep** — the safety net that processes anything
   the hooks missed, in 25-job batches guarded by a mutex lock (so an
   unreliable WP-Cron schedule on some hosts can't fire overlapping runs that
   flood the database). This is the guarantee: within 15 minutes of arriving,
   by any route, every job is categorized.

Jobs processed with incomplete inputs are stamped `partial` and retried once
by the sweep after the importer finishes writing meta.

## Install

1. Upload the `tj360-job-intelligence-pro/` folder to `wp-content/plugins/`.
2. Activate **TJ360 Job Intelligence Pro** in wp-admin → Plugins.
3. Open **Intelligence** in the admin menu and click **Reprocess all jobs
   (background)** once — the existing backlog drains in background batches
   (~1,500 jobs/hour, paced deliberately to avoid overloading the database)
   without any request timeouts.

Requires PHP 7.4+, WP Job Manager (`job_listing` post type). Works with or
without the Regions/Categories add-ons active (skips a taxonomy gracefully if
it doesn't exist).

## Tuning

- Dictionaries are in `data/` — categories/keyword weights, skills, cities,
  region slugs, salary currencies/bands.
- After changing rules, bump `TJ360_JIP_ENGINE_VERSION` in the main plugin
  file: the sweep notices the version change and re-enriches every job
  automatically, no manual reprocess needed.
- Filters: `tj360_jip_auto_create_categories` (default `false` — unknown
  categories map to their `fallback` slug instead of creating new terms),
  `tj360_jip_unpublish_duplicates` (default `true`).
- Per-job: every job edit screen has a "TJ360 Intelligence" box showing what
  was detected, plus a "Force re-process on save" checkbox.

## Sending jobs from Make.com / Apify

POST to `wp-json/wp/v2/job-listings` as you do today. Optionally include meta
the engine will use as higher-priority signals:

```json
{
  "title": "Senior Platform Engineer",
  "content": "...full description...",
  "status": "publish",
  "meta": {
    "_company_name": "Acme",
    "_job_location": "Bengaluru, India",
    "_application": "https://acme.com/apply/123",
    "_tj_salary_raw": "₹35-45 LPA",
    "_employment_type": "full-time"
  }
}
```

Nothing is required though — title + description alone are enough for the
engine to classify, and the sweep catches payloads that arrive with no meta.
