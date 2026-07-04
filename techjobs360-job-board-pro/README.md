# TechJobs360 Job Board Pro

One plugin that replaces the scattered front-end patches (pro-v9 homepage sections,
the UI-kit CSS plugin, and the Additional-CSS pastes) with a single, fast,
server-rendered suite for the WP Job Manager board on techjobs360.com.

## What it fixes (from the July 2026 live-site audit)

| Live-site problem | What this plugin does instead |
|---|---|
| Homepage "Browse by Category" shows a hardcoded list — most cards say "Explore" because those terms have 0 jobs, while the *actually populated* categories (Software Engineering 2,153, DevOps & SRE 1,930, Data & AI 1,376 …) never appear | `[tj360_categories]` reads the live taxonomy ordered by count. Every card shown has jobs, every card shows its real count |
| Category icons are invisible (`opacity: .15` bug) and one wrench icon repeats for every category | Solid, full-opacity icons; 17 distinct inline SVGs picked by keyword, colour-cycled per card |
| "Latest Jobs" renders 3 jobs + ~2 screens of empty skeleton cards that only fill after delayed JS + an admin-ajax call | All sections are server-rendered and cached in transients. No skeletons, no admin-ajax, no layout shift, jobs visible to crawlers |
| First paint is unstyled/underlined because the optimizer delays every stylesheet | Critical tokens + above-the-fold CSS are **inlined**; the full sheet is small (~18 KB) and system-font only (zero font requests) |
| Three design systems (Astra + pro-v9 + UI kit) fight with `!important`; ~400 KB of CSS | One design system. **Takeover mode** dequeues the legacy `tj360-design` and `techjobs360-ui-kit` styles and the extra Google Fonts request |
| Job cards show only title/company/location/type | Cards add salary (₹ lakhs-aware), Remote/Hybrid/Onsite, seniority, featured badges, logo-with-initials fallback, honest "x hours ago" times, bookmark button |
| Single job page: "By admin" byline, empty grey logo box, dead end after the description | Quick-facts chip bar, expired-job notice, related jobs, share (LinkedIn/WhatsApp/X/copy), save button, sticky mobile Apply bar |
| Nothing brings candidates back | Email **job alerts** (keyword + category, daily digest, one-click signed unsubscribe), saved-jobs page, recently-viewed strip, dark mode |

## Install

1. Zip the folder and upload via **Plugins → Add New → Upload**, or copy
   `techjobs360-job-board-pro/` into `wp-content/plugins/`, then activate.
   (Note: `deploy_php_snippets.py` only handles single-file snippets — this is a
   folder plugin, install it the normal way.)
2. Settings live under **Job Listings → Job Board Pro**.

## Build the homepage

Edit the front page and replace the old pro-v9 blocks with:

```
[tj360_home]
```

or compose sections individually:

```
[tj360_hero] [tj360_categories] [tj360_featured_jobs] [tj360_latest_jobs]
[tj360_companies] [tj360_cta] [tj360_job_alerts]
```

Other shortcodes:

* `[tj360_saved_jobs]` — create a page at `/saved-jobs/` with this on it.
* `[tj360_recently_viewed]` — nice on the jobs page or homepage.
* `[tj360_job_alerts]` — subscribe form; subscribers appear under Job Listings.

## Optimizer settings (important)

* **Perfmatters / LiteSpeed**: exclude the `tj360p-board-pro` style handle from
  "Delay CSS" / "Remove Unused CSS". The inline critical CSS keeps first paint
  correct regardless, but the full sheet should not wait for user interaction.
* Leave **takeover mode** on so the old `tj360-design.css` (295 KB) and UI-kit
  CSS stop loading. Once verified, deactivate the old "TechJobs360 Pro v9"
  front-end styling and the "TechJobs360 UI Kit" plugin entirely.
* Page cache stays fully effective: no per-visitor markup, all personalisation
  (saved jobs, theme, recently viewed) is localStorage on the client.
* On publishing a job the plugin purges the LiteSpeed cache for `/` and `/jobs/`
  automatically.

## Schema note

`enable_schema` is **off** by default because `techjobs360-seo-enhancer.php`
already emits JobPosting JSON-LD. Turn it on only after retiring that snippet —
duplicate JobPosting blocks cause Search Console warnings.

## Coexistence

Compatible with (and does not duplicate) the existing snippets:
`techjobs360-smart-filters.php` (faceted /jobs/ sidebar),
`techjobs360-location-filter.php`, `techjobs360-location-sidebar.php`,
`techjobs360-seo-enhancer.php`, `techjobs360-auto-indexer.php`.
It reads the same taxonomies (`job_listing_category/type/region`) and meta
(`_tj_work_mode`, `_tj_seniority`, `_tj_salary_min/max/currency`,
`_company_name`, `_job_location`, `_job_expires`) that `job_scraper.py` writes.
