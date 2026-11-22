# TechJobs360 (techjobs360.com): guide for AI assistants

Owner: Arun Babu (Hosur, India), non-coder. Explain in plain English with short
steps. He approves changes by merging pull requests.

## What this repo does
Python scripts, run by GitHub Actions, that run the WordPress job site
techjobs360.com (JobScout theme + WP Job Manager):
- `techjobs360_pipeline.py`, `collect_and_publish.py`, `ats_scraper.py` import jobs
  as WP Job Manager listings only (never as blog posts)
- `remote_ai_jobs.py` Worldwide Remote Jobs (Mercor, Alignerr; referral links in
  `ai_platforms.json`)
- `career_articles.py` one career article a day (Gemini) under Career Guide
- `real_logos.py`, `company_logos.py` company logos
- `site_ops.py` site fixes installed as Code Snippets (SITE_FIXES), cache purge
- `legal_pages.py` policy pages; contact email is always hello@techjobs360.com

## Rules
1. Never put passwords, keys or tokens in code. Secrets live in GitHub secrets
   (TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD, GEMINI_API_KEY, ...).
2. Anything that changes the live site defaults to a dry run; apply only with the
   explicit flag. Back up what you replace.
3. Referral links must stay labelled as referral links. Do not invent jobs,
   salaries or statistics.
4. Be gentle with the shared host: small batches, pauses between writes.
5. Free tools only. Keep Python 3.11 compatible.
6. Small, focused pull requests with a plain-English description.
