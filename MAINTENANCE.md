# What actually runs

Every script in this repo is reachable from a GitHub Actions workflow. If a
script is not listed here, it should not exist — one-off scripts belong in a
branch, not in `main`.

## Scheduled (these run on their own)

| Workflow | Schedule (UTC) | Runs |
| --- | --- | --- |
| `scrape_jobs.yml` | `30 0,6,12 * * *` | `techjobs360_pipeline.py` (Apify batch + free employer boards from `ats_companies.json` via `ats_scraper.py`, max `TJ360_ATS_PER_RUN`=4 a run) |
| `retire_closed_jobs.yml` | `0 3 * * *` | `expire_closed_jobs.py` |
| `company_logos.yml` | `10 1 * * *` | `company_logos.py` |
| `article_images.yml` | `40 1 * * *` | `article_cards.py` |
| `daily_bot.yml` | `0 4 * * *` | `daily_news_bot.py` |
| `techjobs360_autopilot.yml` | `17 */2 * * *` (off minute 0, where GitHub drops runs) | `techjobs360_pipeline.py`, `techjobs360_blog_engine.py`, `gsc_auto_sentinel.py` |
| `google_indexing.yml` | `23 6,14 * * *` | `google_indexing.py` (Indexing API: new jobs URL_UPDATED, drafted/expired URL_DELETED; keyless) |
| `site_ops.yml` | `15 2 * * 1` | `site_ops.py report` and `analytics_export.py` → commit `stats/site_stats.json`, `stats/gsc.json`, `stats/ga.json` for the Monday growth review |

Removed 2026-10-18: `jobs_autopilot.yml` ("Autonomous Cloud Scraper & Publisher").
It ran `techjobs360_pipeline.py` a second time (the Autopilot above already does,
every two hours) and then called `techjobs360_push_engine.py`, which does not
exist. It failed all 28 runs between 4 and 18 Oct and never succeeded once.
Push notifications need their own working step before anything is re-added.

## Push notifications (no GitHub step needed)

Job alerts are sent by the site itself: the TJ360 Apify Importer plugin sends one
Webpushr alert a day ("N new jobs on TechJobs360", 10:00 IST, every day, minimum 3
new jobs) to all subscribers. Its "Notification opens" setting is blank, which
means /jobs/. Since 2026-10-19, Code Snippets entry "TJ360 - daily job alert opens
the first job" (#324, `site_ops.py push-fix`) rewrites that alert so a tap opens the
first job named in it; a "See all new jobs" button opens /jobs/. Undo: deactivate
the snippet. Preview without sending: `GET /wp-json/tj360/v1/push-preview` (admin).
The Webpushr plugin's own new-post push is on for posts but skips anything published
through the REST API, so the pipeline's posts never trigger it.
`site_ops.py push-check` (read-only) re-collects all of this into `stats/push_check.json`.

## Apify token: one copy, in GitHub

The TJ360 Apify Importer plugin keeps its own copy of the Apify token
(`tj360apify_settings['token']`), and the workflows read the GitHub secret
`APIFY_API_KEY`. When the token changed in Apify around 11 Nov 2026 both went
stale and new-job intake stopped (plugin log: "authentication token is not
valid"). Now only the GitHub secret is updated by hand: `site_ops.py
apify-sync` checks it with Apify and copies it into the plugin, on every
Monday run and on a manual dispatch. `apify-status` (read-only) shows the
plugin's recent log. Neither ever prints the token.

## Manual only (`workflow_dispatch`, no cron)

`pagespeed.yml` (read-only `tools/probe_pagespeed.py`), `seo_cleanup.yml` (`seo_cleanup.py`: probe, job title cleanup, policy redirects, merged-category redirects, off-topic drafts), `dedupe_career_guides.yml`, `deploy_seo_fixes.yml`, `site_ops.yml` (repairs: `fix-locations`, `parent-core`, `single-jobposting`, `fix-salary-claims`; checks: `check-secrets`, `analytics`, `push-check`; `push-fix`), `fix_apply_urls.yml`,
`fix_post_archives.yml`, `organise_menu.yml`, `repair_job_posts.yml`,
`repair_listing_styles.yml`

These are repair tools, run by hand after a specific problem is confirmed.
They do not run on a timer and are not re-breaking anything.

## Libraries (imported, never run directly)

- `apify_source.py`, `ats_scraper.py` — job sources
- `job_listing_publisher.py` — writes a listing to WordPress
- `listing_styles.py` — per-element inline CSS for job bodies. **Required:**
  WP Job Manager runs descriptions through `wp_kses_post()`, which strips
  `<style>` tags and leaves the CSS as visible text. Do not "simplify" this
  into a stylesheet; it will regress.
- `dedupe_job_urls.py`, `fix_snippet_206.py`, `backfill_thin_job_content.py`

## Featured images live in two places

The homepage reads the `job_listing` post type. The `/category/` archives read
ordinary posts. They are separate records, and **nothing in the publishing path
sets a featured image on a post** — so posts arrive with none and the category
archives render headlines with no thumbnails. `company_logos.py` covers both
types and runs nightly to catch each day's new posts.

If thumbnails go missing on an archive again, check the post type first:

    curl -s '.../wp-json/wp/v2/posts?per_page=100&_fields=id,featured_media'
    curl -s '.../wp-json/wp/v2/job-listings?per_page=100&_fields=id,featured_media'

A post's company is read from the `Company:` row of its spec grid, not from its
slug — only 1 of 35 slugs contained the company name.

## Google Discover and large previews

Two things are required together, and either alone does nothing:

1. `max-image-preview:large` in the robots directive — added by snippet 206
   (`tj360_large_image_preview`, deployed with `fix_snippet_206.py`). Without
   it Google caps the preview at a thumbnail regardless of image quality.
2. A featured image **at least 1200px wide** — `company_logos.py` renders
   1200x675 cards for this reason. The earlier 512x512 tiles were below the
   floor, so no post was eligible for a large preview.

After changing `render()`, bump `CARD_REVISION` and run the workflow with
**regenerate** ticked. Regeneration uploads a new media item rather than
editing the one live posts point at, and covers records that already have a
card; the nightly run only ever fills gaps.

Worth being plain about: this makes the site *eligible* for a large preview. It
does not make an aggregator competitive in Discover, which favours original
reporting. The channel that actually fits this site is Google for Jobs, fed by
the `JobPosting` markup in `techjobs360_pipeline.py`.

## Images on editorial posts

`company_logos.py` can only card a record whose company it can read. What it
leaves behind are the editorial posts -- guides, analysis, news -- and
`article_cards.py` covers those, running 30 minutes later.

It tries `image_sourcing.find_image()` first (vendored from the Avoltium
repo: Wikimedia, Openverse, Pexels, filtered to licences that permit use).
For the five articles that needed an image it returned **None every time**,
which is correct: there is no honest photograph of "In-Hand Salary vs CTC in
India 2026", and the alternative to None is a stock photo of a stranger at a
laptop. Sourcing stays because a news post about a real subject may have one.

The fallback is a card typeset from the article's own title. It cannot be
wrong about the subject, needs no licence, and credits nobody falsely --
unlike a generated picture, which put a photograph of a bedroom on Avoltium's
mixed-bed ion exchange article because the model read "bed".

A sourced photo under CC BY or CC BY-SA gets a visible credit appended to the
post body. That is the licence condition, not a nicety.

## Duplicate posts

`publish_career_blog()` POSTed on a fixed slug every autopilot pass until the
slug guard landed, so each evergreen guide reached ten copies. The guard stops
new ones; `dedupe_career_guides.py` drafts the existing copies, and snippet
206's `tj360_redirect_drafted_duplicates()` 301s their URLs to the survivor.

**A trailing number is not evidence of a duplicate.** This site publishes
`technical-support-engineer-1` and `technical-support-engineer-2` as two
different requisitions. The dedupe script works from an explicit slug list and
compares titles; do not replace that with a pattern rule.

## JobPosting markup: snippet 206 owns it now

The live snippet 206 (v8.1.0, edited on the site, not from this repo) prints
the JobPosting block in the head. WP Job Manager core also printed one in the
body, without jobLocation, so every job page carried two different blocks. The
Code Snippets entry "TJ360 - one JobPosting per job page" (from
`site_ops.py single-jobposting`) turns WPJM core's off. **Do not run
`fix_snippet_206.py` / `deploy_seo_fixes.yml` against the live site without
diffing first**: it would replace v8.1.0 with this repo's older version.

## Sitemaps: Rank Math owns them now

Rank Math serves `/sitemap_index.xml`, and robots.txt points there. Snippet 206
disables core's sitemap (`wp_sitemaps_enabled` → false), so `/wp-sitemap.xml`
404s on its own and is 301'd to the Rank Math index. Do not re-point robots.txt
at `wp-sitemap.xml`; that URL no longer serves anything.

## Before claiming something is broken

Check it, don't infer it. A text scrape of the homepage reports the
lazy-loader's grey SVG placeholder as a "broken image" — the real source is in
`data-src` and loads fine.

    curl -s https://www.techjobs360.com/ | grep -o 'data-src="[^"]*"' | head
    curl -s -o /dev/null -w '%{http_code}\n' <that-url>
    curl -s 'https://www.techjobs360.com/wp-json/wp/v2/job-listings?per_page=100&_fields=id,featured_media'

Verified 2026-09-01: 100/100 live listings have a logo assigned, all logo
files return 200, homepage has no dead links.

## Job share pictures (FS Poster)

FS Poster used to upload each job's featured image, often a ~150px company logo that LinkedIn
stretched into a blurry square. Code Snippets entry "TJ360 - job share cards"
(`snippets/job_share_cards.php`, deployed by `site_ops.py share-cards-preview`) draws a sharp
1200x627 card per job in `uploads/tj360-share/` and swaps it into FS Poster's upload list through
the `fsp_schedule_media_list_to_upload` filter, for job listings only. Featured images on the site
are not touched. Switch: `share-cards-live` / `share-cards-off` (option `tj360_share_cards_live`).
Change the drawing: edit the PHP, bump `TJ360_SC_REV`, run `share-cards-preview`.
