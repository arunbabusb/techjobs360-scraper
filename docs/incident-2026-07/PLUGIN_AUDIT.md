# Live plugin audit — 2026-07-09 (post-outage)

Source: read-only inventory run
(https://github.com/arunbabusb/techjobs360-scraper/actions/runs/28983867884)
against the live site: 34 plugins installed, 11 active.

Speed context: LiteSpeed page cache is working (first hit `miss` ≈3.6s,
second hit `hit` ≈1s incl. network). The post-outage slowness is a cold
cache — every page pays one slow uncached render before being cached for
7 days. It re-warms on its own; enabling LiteSpeed Cache → Crawler speeds
that up.

## KEEP (active, earning their place)

| Plugin | Why |
|---|---|
| wp-job-manager 2.4.5 | The job board itself |
| litespeed-cache 7.8.1 | Page cache — the single biggest speed factor |
| techjobs360-job-board-pro 1.1.0 | Homepage, cards, single-job, perf module (purge debounce) |
| techjobs360-channel-poster 2.3.0 | Fixed notifier (wp-cron, non-blocking) |
| ad-inserter 2.8.17 | Ad revenue |
| techjobs360-location-sidebar 1.0.0 | Location nav on /jobs/ (fine to retire later once smart-filters is confirmed as the primary filter UI) |

## REACTIVATE (currently inactive, but things depend on them)

| Plugin | Why it must be on |
|---|---|
| techjobs360-smart-filters | Registers the `_tj_*` meta the scraper writes on every job. While inactive, smart-filter meta on newly posted jobs is silently dropped, and the /jobs/ faceted search is gone. |
| wp-job-manager-locations (Regions) | Provides the `job_listing_region` taxonomy that the scraper (`ensure_region_hierarchy`) and Job Board Pro (`TJ360P_TAX_REGION`) use. While inactive, region assignment on new jobs fails. |
| seo-by-rank-math (+ rank-math-pro if licensed, + rankmath-job-fix) | Sitemaps, meta, JobPosting schema fixes — the site's Google traffic depends on it. Only leave off if it was deactivated deliberately. |

## DELETE (junk, duplicates, superseded) — all inactive unless marked

| Plugin | Reason |
|---|---|
| techjobs360-channel-poster 2.2.0 (single-file "Scraper Companion") | Old copy superseded by the active 2.3.0 folder plugin |
| techjobs360locationfilter 2.0.0 **(ACTIVE)** | Live-only variant; duplicates smart-filters + location-sidebar. Deactivate → delete once smart-filters is back on |
| tj360-job-intelligence-pro 2.0.1 **(ACTIVE)** | Live-only WP-side automation; prime suspect for the "external pipeline" junk/prompt-leak job posts the quality filter had to catch. Deactivate, watch for a day, delete |
| tj360-automation-pro 9.0.0 | WP-side automation suite — redundant with the GitHub Actions scraper, junk-content risk |
| tj360-premium-scraper 1.0.0 | Same |
| tj360-india-sources 1.0.0 | Same |
| tj360-source-manager 1.0.2 | Same |
| tj360-source-audit 1.0.0 | Same |
| tj360-growth-suite 1.0.0 | Same family |
| techjobs360homepagechipsfix 3.0.0 | Superseded by Job Board Pro server-rendered homepage |
| techjobs360seoenhancer 2.3.0 | Overlaps Rank Math; keep exactly one SEO stack |
| techjobs360-google-seo 1.0.0 | Same |
| techjobs360-accessibility-95 1.0.0 | One-off fix plugin, superseded by Job Board Pro markup |
| wp-full-stripe-free 8.5.0 | No payments sold on the site |
| integromat-connector 1.6.6 | Delete unless a Make.com scenario actually uses it |
| insert-headers-and-footers (WPCode) 2.3.7 | Delete unless snippets are stored in it — check WPCode's snippet list first |

## YOUR CALL (functional trade-offs)

| Plugin | Trade-off |
|---|---|
| fs-poster 8.0.2 **(ACTIVE)** + fsposter-wjm-bridge 1.6.0 (inactive) | Social auto-share (FB/X/LinkedIn…). It hooks every publish (~900/day). If your social channels matter, keep BOTH and activate the bridge (without it, job_listings aren't shared). If you don't actively use it, deactivate — it's per-publish load |
| perfmatters 2.5.9 (inactive) | Paid perf plugin. Reactivating adds JS defer/delay on top of Job Board Pro's perf module (see performance.php notes for the required exclusions). If unlicensed/unused, delete |
| easy-mcp-ai 1.7.7 **(ACTIVE)** | AI connector exposing site data over REST. Keep only if you actively use it; otherwise deactivate/delete |
| wp-job-manager-resumes 2.2.0 **(ACTIVE)** | Keep only if you accept candidate resumes; otherwise deactivate/delete |
| techjobs360-auto-indexer 1.0.0 (inactive) | Keep (reactivate) only if configured with a Google Indexing API service account; otherwise delete |
| wpjm-extra-fields 1.3.0 (inactive) | Delete unless its custom fields hold data you still render |

Net effect if the delete list is applied: 34 → ~17 plugins, one scraper
pipeline (GitHub Actions), one SEO stack, one filter UI — and no WP-side
automation left to post junk jobs behind the scraper's back.
