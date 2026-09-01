# What actually runs

Every script in this repo is reachable from a GitHub Actions workflow. If a
script is not listed here, it should not exist — one-off scripts belong in a
branch, not in `main`.

## Scheduled (these run on their own)

| Workflow | Schedule (UTC) | Runs |
| --- | --- | --- |
| `scrape_jobs.yml` | `30 0 * * *` | `collect_and_publish.py`, `discover_ats_boards.py` |
| `retire_closed_jobs.yml` | `0 3 * * *` | `expire_closed_jobs.py` |
| `company_logos.yml` | `10 1 * * *` | `company_logos.py` |
| `daily_bot.yml` | `0 4 * * *` | `daily_news_bot.py` |
| `techjobs360_autopilot.yml` | `30 0,12 * * *` | `techjobs360_pipeline.py`, `techjobs360_blog_engine.py`, `gsc_auto_sentinel.py` |

## Manual only (`workflow_dispatch`, no cron)

`deploy_seo_fixes.yml`, `fix_apply_urls.yml`,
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

## Before claiming something is broken

Check it, don't infer it. A text scrape of the homepage reports the
lazy-loader's grey SVG placeholder as a "broken image" — the real source is in
`data-src` and loads fine.

    curl -s https://www.techjobs360.com/ | grep -o 'data-src="[^"]*"' | head
    curl -s -o /dev/null -w '%{http_code}\n' <that-url>
    curl -s 'https://www.techjobs360.com/wp-json/wp/v2/job-listings?per_page=100&_fields=id,featured_media'

Verified 2026-09-01: 100/100 live listings have a logo assigned, all logo
files return 200, homepage has no dead links.
