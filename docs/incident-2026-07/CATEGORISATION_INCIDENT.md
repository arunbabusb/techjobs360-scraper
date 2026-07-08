# Incident: categorisation mess + deleted tech jobs + broken live plugin (2026-07-05 → 2026-07-08)

## What the site owner saw

"Categorisation is all messed up since ~3 days ago", and by 2026-07-08 the
homepage / jobs archive barely load at all.

## Root causes (three separate problems that compounded)

### 1. The nightly categorise cron permanently deleted real tech jobs

`.github/workflows/categorise-live-jobs.yml` has an "off-target delete" step
meant to remove non-tech listings (Account Executive, Payroll, Marketing…).
Its patterns were matched against **title + first 800 chars of the
description**, and the tech-signal title guard only protected one of the two
pattern lists. Any tech job whose ad body contained boilerplate like
"contact our recruiter" / "our talent acquisition team" / "customer success"
was deleted — with `force=true`, bypassing Trash, i.e. **unrecoverable from
WordPress**.

False-positive rate grew day by day (new scraped sources carry more of that
boilerplate): a handful on Jul 5, ~20 on Jul 6, ~50 of 80 deletions on Jul 7.

**Fix in this PR:** off-target matching is now TITLE-ONLY, a title containing
any tech signal ("engineer", "developer", "data engineer", …) is never
deletable, and deletion is now a reversible move-to-Trash (30-day retention).

### 2. The categorise cron could never keep up, so most jobs sit in wrong categories

The cron capped category writes at 90/day while the scraper adds ~900
jobs/day. Backlog of posts needing a category fix: 2,441 (Jul 4) → 5,354
(Jul 5) → 5,432 (Jul 6) → 5,634 (Jul 7). ~5,400 posts are parked in the
generic "Other Tech" bucket.

**Fix in this PR:** default write limit raised 90 → 1,000/run. After the site
is stable, run the workflow once manually with `write_limit=8000` to clear
the backlog in one shot.

### 3. The deploy pipeline deleted the live Job Board Pro plugin and could not reinstall it

`deploy_php_snippets.py` "replaced" a version-mismatched plugin by
deactivate → delete → install. But the core `/wp-json/wp/v2/plugins` REST
endpoint **ignores file uploads** — it can only install by slug from the
wordpress.org directory, so every install of a custom plugin fails with
404 "Plugin not found". On 2026-07-08 10:36 UTC the deploy run deleted live
`techjobs360-job-board-pro` v1.0.0 and then failed to install v1.1.0,
leaving the site without the plugin that renders the homepage
(`[tj360_home]`) — and without the performance fix (PR #115) that stops
publish-time notification calls and cache purges from starving PHP workers.
Result: homepage broken AND the whole site timing out.

**Fix in this PR:** the deploy script never deletes/deactivates an installed
plugin. A version mismatch or missing plugin is reported as requiring a
manual upload, and `python deploy_php_snippets.py --build-zips` writes
ready-to-upload zips to `./plugin-zips/`.

## Live-site recovery steps (manual, in order)

1. wp-admin → Plugins → Add New → Upload Plugin → upload
   `plugin-zips/techjobs360-job-board-pro.zip` (v1.1.0) → Activate.
   This restores the homepage and ships the performance fix.
2. Upload `plugin-zips/techjobs360-channel-poster.zip` (v2.3.0, defers
   notifications to wp-cron). NOTE: the live site runs v2.2.0 which is NOT
   in this repo (updated out-of-band) — before replacing it, copy any
   live-only settings/changes you care about (Plugins → Plugin File Editor).
3. Optionally re-upload `techjobs360-location-filter.zip` and
   `techjobs360-location-sidebar.zip` (also missing from the live site since
   the failed deploy; superseded by smart-filters, so only if you still want
   them).
4. Purge the LiteSpeed cache.
5. Once pages load again: Actions → "Categorise Live WordPress Jobs" →
   Run workflow with `write_limit=8000` to clear the category backlog.

## Recovering the deleted job listings

These were force-deleted (Trash was bypassed), so wp-admin cannot restore
them. Options:

- Host-level backup (HeroXHost/cPanel restore of the `wp_posts` table rows).
- Re-scrape: the source listings are mostly still live. The scraper won't
  re-post them because they're in `posted_jobs.json` (dedup). Removing the
  matching entries (match on title+company) lets the next scheduled run
  re-post them. Generic titles ("Software Engineer") will match multiple
  dedup entries — review before deleting, or accept the odd duplicate (the
  daily maintenance duplicate-sweep now trashes reversibly).
- Accept the loss: job ads expire in days/weeks anyway.

### Confirmed false-positive deletions (real tech jobs, permanently deleted)

From the run logs of workflow "Categorise Live WordPress Jobs"
(runs 28731702827 / 28773203394 / 28845882150):

Jul 5 (run 28731702827):

| WP post id | Title |
|---|---|
| 126297 | Software Engineer .NET Backend Developer |
| 126219 | Software Developer |
| 126206 | Software Developer - Oracle |
| 125636 | Senior Java Developer |
| 125291 | Principal Engineer Electrical Engineering (Power) |
| 125927 | Senior Product Manager (borderline) |
| 125828 | Senior Motion Designer (borderline) |

Jul 6 (run 28773203394):

| WP post id | Title |
|---|---|
| 127687 | PYTHON Developer GIS Azure cloud _2498 |
| 127580 | Senior or Staff Android Software Engineer |
| 127451 | Senior Software Architect |
| 127401 | Lead Platform Engineer |
| 127373 / 127372 / 127371 / 127370 | Platform Engineer (Remote Initially) ×4 |
| 127212 | Java Engineer |
| 127122 | Lead Fullstack Developer |
| 127086 | Software Engineer |
| 126975 | Assistant Test Engineer |
| 126974 | Test Engineer II |
| 126798 | QA Automation Engineer – API & Platform Testing (Go & TypeScript) |
| 126617 | Software Engineer 2 - Fullstack |
| 126616 | Software Engineer III - Fullstack |
| 126614 | MTS 1, Software Engineer - Fullstack |
| 126604 | Senior Java Architect |
| 126374 | Sr Platform Engineer, JavaScript Fmwk |
| 126372 | AI Platform Engineer |

Jul 7 (run 28845882150):

| WP post id | Title |
|---|---|
| 129274 | Senior Data Scientist |
| 129272 | Process Mining Architect |
| 129271 | Competitive Data Eng & Analyst |
| 129270 | Senior Software Engineer |
| 129269 | Software Architect |
| 129267 | Sr. Staff Software Development Engineer, Data Collection |
| 129266 | Senior Snowflake Data & AI Platform Engineer |
| 129264 / 129263 | Senior Analytics Engineer (Data Analytics), Hyderabad ×2 |
| 129262 | Graph Engineer, Data Context Layer |
| 129261 / 129260 | Data Ops Engineer ×2 |
| 129259 / 129258 / 129257 | Staff Data Engineer - Product Engagement (Data Platform Team) Hyderabad ×3 |
| 129256 | IT&D Data Engineering Senior Manager |
| 129255 | Senior Data Engineer (Data Analytics), Hyderabad |
| 129254 | Senior Data Engineer, AVP |
| 129253 / 129252 / 129249 / 129248 | Senior Data Engineer ×4 |
| 129247 | Principal Data Engineer |
| 129246 | GCP Data Engineer |
| 129238 | Senior Manager - AI Transformation |
| 129237 | DevOps SME |
| 129236 | Senior Technical Architect |
| 129235 | Senior Atlassian & DevOps Operations Engineer |
| 129234 | Senior DevOps Engineer |
| 129233 | DevOps Engineer_1917 |
| 129202 | SQL developer with Python expertise |
| 129199 | Assistant Architect-Blockchain (Associate Architect)_2539 |
| 129194 | Senior Technology Delivery - Full-Stack Developer (MERN) - POS 2 |
| 129193 | Module Lead (.Net, Angular Full stack developer) |
| 129192 | Senior Specialist, Senior Azure Full-Stack Developer |
| 129191 | Java Full Stack Developer |
| 129187 | Staff Software Engineer - Python |
| 129185 | Senior Backend Engineer, AVP |
| 129184 | Backend Developer- Python |
| 129178 | AI-FullStack Developer |
| 129177 | Lead Engineer Frontend, VP |
| 129176 | Software Engineer - Python Full Stack |
| 129175 | Technical Lead (front end developer) _2840 |
| 129174 | Software Engineer 3 (Fullstack) |
| 129173 | Java Backend Developer with Kafka - Pune/ Bengaluru |
| 129162 | Workday Reporting Architect (borderline) |
| 128661 | Cloud IAM Engineer II |
| 128649 | Cloud Engineer |
| 127915 | Senior iOS Developer |
| 127860 | Android Graphics Expert |
| 127849 | Android Developer |
| 127815 | Platform Engineer (Remote Initially) |

Jul 4's run (28696907785) deleted only clearly non-tech roles as designed;
Jul 8's run failed before deleting anything (site timed out).
