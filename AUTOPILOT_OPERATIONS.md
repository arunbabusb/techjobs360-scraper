# TechJobs360 — Autopilot Operations (set up July 2026)

The site is configured to run **unattended**. This doc is the single page to
read when coming back to it after months away.

## What runs automatically

| Workflow | Schedule | What it does |
|---|---|---|
| `scraper.yml` | 4×/day (00:30, 06:30, 12:30, 18:30 UTC) | Scrapes jobs from all sources, posts to WordPress, submits new URLs to Google Indexing API + Bing IndexNow. **Health-gated**: skips cleanly if the site returns 5xx instead of hammering a struggling server. |
| `maintenance.yml` | daily 05:20 UTC | **Repairs half-posted listings first** (`repair_half_posted_jobs.py`: fills empty `_company_name`/meta recovered from the post body, trashes retry-duplicate clusters, records their fingerprints in `posted_jobs.json` so the scraper stops re-posting them), then trashes junk/duplicate/foreign listings (reversible, 30-day retention), backfills empty excerpts. Health-gated. |
| `site-health-monitor.yml` | hourly at :15 | Checks the homepage is up + fast, REST is responsive, and the newest job is <36h old. Also verifies the performance snippets are actually ACTIVE (uncached probe) and **self-heals by re-running the snippet deploy** if they regressed (the 2026-07-15 cancelled-run incident silently disabled the Speed Fix for 3 days). On failure **opens a GitHub issue labeled `site-health`** (you get an email). Closes it automatically on recovery. |
| `keepalive.yml` | 1st + 15th monthly | Commits a timestamp and re-enables any workflow GitHub disabled — without this, GitHub kills ALL schedules after 60 days of repo inactivity. |
| "TJ360 Job Retention" snippet (on the site, via WP-Cron) | twice daily | Trashes jobs whose `_job_expires` passed >14 days ago (they're already noindexed + out of the sitemap), permanently deletes trashed jobs >30 days old. Bounded batches (250/phase/run) so the DB stays lean without load spikes. Deployed/updated by `deploy-code-snippets.yml`. |

**If something breaks while you're away, you'll get a GitHub email from the
`site-health` issue.** That's the signal to look; everything else is silent.

## Manual (workflow_dispatch) tools

- `update-pages.yml` — replaces the placeholder About/Contact pages with real
  content (only while they still say "Sample content"; never clobbers
  owner-written copy). Run once with execute=true.
- `cleanup-plugins.yml` — dry-run/execute removal of unnecessary plugins
- `fix-jobs-page-seo.yml` — (re)applies the Jobs-page Rank Math meta fix
- `check-plugin-status.yml` — read-only report of live plugin versions
- `deploy-php-snippets.yml` — deploys repo snippet plugins. **Has a
  no-downgrade guard**: the live site runs newer versions than the repo for
  `techjobs360-job-board-pro` (1.2.1) and `techjobs360-channel-poster`
  (2.3.0), so those are skipped until their live sources are pulled back
  into this repo.

## What was cleaned up (July 2026, from the audit)

- **Deleted from the live site:** Easy MCP AI (public AI-control endpoints,
  unused), root duplicate `techjobs360-channel-poster.php` (stale v2.2.0).
- **Deactivated (kept installed):** `techjobs360-location-sidebar`
  (superseded by Job Board Pro's filter UI; reactivate in one click if the
  /jobs/ page ever misses its location facet).
- Full keep/delete rationale: `USABILITY_REVIEW_AND_PLUGIN_AUDIT.md`.

## Known one-time manual steps (2 minutes each)

0. **`techjobs360-ad-revenue-fix.php` — DO THIS FIRST (issue #124).** Live
   CSS clips every mobile ad to 100px and Perfmatters delay-JS stops most
   SEO visitors from ever firing an ad request — together the reason
   revenue fell while traffic rose. Upload the plugin via wp-admin →
   Plugins → Add New → Upload (zip the single file), activate, then
   LiteSpeed Cache → Purge All. Neither half is deployable via REST.
1. **`techjobs360-url-hygiene.php`** cannot be auto-installed (this WP
   install's REST API only installs plugins from the wordpress.org
   directory). Upload it via **wp-admin → Plugins → Add New → Upload**
   (zip the single file). It collapses double-slash URLs and adds Rank Math
   breadcrumbs on job pages. Low urgency: the server already 301s
   double-slash paths.
2. **JobScout theme** is inactive but its banner image is still hot-linked
   by the homepage. Re-upload the image to the Media Library, repoint, then
   delete the theme.
3. In wp-admin → Plugins, review the inactive `tj360-*` experiments
   (growth-suite, india-sources, premium-scraper, source-audit,
   source-manager, google-seo, seoenhancer, wp-full-stripe) — delete any
   you don't plan to reactivate. Left untouched by automation because their
   purpose couldn't be verified remotely.

## Revenue / traffic notes

- AdSense (`ca-pub-8459363476525914`) serves via Ad Inserter on home + jobs
  pages; job detail pages are clean. No change needed.
- The Jobs page previously told Google it was a duplicate of
  `/job-dashboard/` (stale Rank Math meta) — fixed via
  `fix-jobs-page-seo.yml`. Expect indexing of `/jobs/` to improve over the
  following weeks; watch Search Console.
- Biggest remaining organic lever: shrink the "Other Tech" catch-all
  category (~23% of jobs) by improving `backfill_job_categories.py` rules
  and re-running `migrate-uncategorized.yml`.
