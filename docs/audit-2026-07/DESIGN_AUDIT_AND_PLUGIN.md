# TechJobs360 — Full Design Review & the Job Board Pro Plugin

**Date:** July 3, 2026
**Method:** The live site's HTML, CSS and delayed assets were snapshotted and
rendered in a real Chromium in *both* states a visitor experiences: **first
paint** (before Perfmatters activates the delayed stylesheets/JS) and **full
CSS** (after interaction). Desktop 1366px and mobile 390px. The uploaded
`techjobs360uikitnevefix.zip` (UI Kit v1.1.0) was reviewed alongside the
`techjobs360-pro-v9` plugin already live on the site.

Screenshots in this folder: `before-*.jpg` = live site today, `after-*.jpg` =
the new plugin's rendered output (same data model, realistic content).

---

## 1. Why the categories are "not visible" — the actual root causes

The homepage "Browse by Category" section fails three separate ways:

1. **Wrong categories are hardcoded.** The cards list Mechanical / Electrical /
   Civil / Manufacturing / Hardware Engineering etc., but the board's real,
   populated categories — visible in the /jobs/ sidebar — are **Other Tech
   (3,771), Software Engineering (2,153), Project Management (2,077), DevOps &
   SRE (1,930), Data & AI (1,376), Backend Development (993)…** Most hardcoded
   cards point at near-empty terms, so they render "Explore" instead of a job
   count. A tech job board whose homepage hides its tech categories.

2. **The icons are invisible by CSS bug.** `tj360-pro-core-css` sets
   `.tj-category-card__icon { opacity: 0.15 }` on the whole icon box. Opacity
   multiplies down to children, so every icon is a 15%-opacity ghost. And the
   icon mapping falls back to the same wrench SVG for almost every category
   (see `before-categories.jpg`).

3. **First paint is unstyled.** Perfmatters delays *every* stylesheet
   (`data-pmdelayedstyle`) until user interaction and its inlined "used CSS"
   contains **zero** `.tj-` rules. Until the visitor touches the page, category
   names render as underlined default links; on mobile this is most of what a
   bounced visitor ever sees.

## 2. Speed: where the time actually goes

* **Three competing design systems.** Astra theme CSS (62 KB inline + main.min),
  pro-v9 (`tj360-pro-core` 43 KB inline **plus** `tj360-design.css` 295 KB!) and
  the UI-kit plugin (74 KB, 2,687 lines) all style the same components with
  escalating `!important`. ~400 KB of CSS for one page, most of it dead weight.
* **The UI kit adds a render-blocking Google Fonts request** (Plus Jakarta
  Sans + Public Sans) while pro-v9 uses Inter — a third font stack visitors pay
  for on every load.
* **"Latest Jobs" is client-rendered.** The HTML ships 3 job cards plus **12
  empty skeleton cards (~2 viewport-heights of blank white)** that fill only
  after the delayed JS finally runs an `admin-ajax` request — the slowest,
  uncacheable path in WordPress (see `before-latest-skeletons.jpg`). Bots and
  most bouncing mobile visitors never see those jobs.
* **Perfmatters delay-all-CSS** trades a fake first paint for a broken one:
  the page reflows completely on first touch.

## 3. Job card & page design drawbacks

**Cards (homepage + /jobs/):**
* Only title / company / location / "FULL TIME" — no salary, no
  Remote/Hybrid, no seniority, although the scraper already writes
  `_tj_salary_min/max/currency`, `_tj_work_mode`, `_tj_seniority` to every job.
* Underlined blue link styling at first paint; grey initials boxes (fine) but
  no real-logo handling; "10 seconds ago / 2 minutes ago" timestamps read as
  scraper noise rather than freshness.
* Featured tiles are half-empty (big whitespace below badges) and duplicate the
  same three jobs shown again directly below in Latest Jobs.

**Single job page (`before-single-job.jpg`):**
* "By admin / July 3, 2026" byline on scraped content.
* Empty grey company box when there is no logo.
* Content-body duplication: company name and location repeated as plain lines,
  "Job Description Job Description Salary:" artifacts, description truncated
  mid-word ("wher…").
* Region chip wrong ("Africa" on a Canadian job) — a scraper tagging bug worth
  a separate look.
* Dead end after Apply: no related jobs, no share, no save; prev/next links go
  to random unrelated jobs.

**Also noticed:** footer still says "Powered by Astra WordPress Theme";
hero tagline says "India's Tech Career Hub" while the visible listings are US
mechanical-engineering jobs (scraper mix, not a plugin issue, but it undercuts
positioning).

## 4. The uploaded UI-kit zip, reviewed

`techjobs360-ui-kit.php` + one 2,687-line CSS file. Honest verdict: it's a
well-organised *patch* (good tokens, dark mode, documented consolidation of six
Additional-CSS pastes) but the wrong tool:

* It's a fourth CSS layer on top of three existing ones — more `!important`
  wars, not fewer. It styles `.tj-*` classes that pro-v9 renders, so the two
  must version-lock forever.
* It re-adds render-blocking Google Fonts via `wp_enqueue_style` on every page.
* It mixes Astra and Neve selectors (the site runs Astra; the "Neve fix"
  sections are dead code).
* Being CSS-only, it cannot fix any of the structural issues above (wrong
  categories, skeleton latest-jobs, admin-ajax, missing badges).

Its good ideas (tokens, category-card readability pass, mobile apply bar,
reduced-motion support) are carried forward into the new plugin.

## 5. The deliverable: `techjobs360-job-board-pro/`

A single self-contained plugin (9 PHP modules, one ~18 KB stylesheet + inline
critical CSS, one dependency-free JS). Modules toggle individually under
**Job Listings → Job Board Pro**. See the plugin README for install and
optimizer-exclusion notes. Highlights:

* **Categories fixed for good** — live taxonomy, ordered by count, real counts
  on every card, 17 distinct icons, visible at first paint (critical CSS is
  inlined), light + dark (`after-home-light.jpg`, `after-home-dark.jpg`,
  `after-mobile.jpg`).
* **Server-rendered homepage** — hero + search, categories, featured, latest,
  top companies (computed from `_company_name`), computed stats, CTA. All
  cached in transients, flushed on job publish, LiteSpeed purge on publish.
* **Richer job cards** — salary (₹ lakhs-aware), work mode, seniority,
  featured, bookmark, logo fallback to tinted initials (`after-job-cards.jpg`).
* **Single job page** — quick-facts chips, expired-job notice, related jobs,
  share row, sticky mobile Apply bar, byline hidden.
* **Candidate retention** — saved jobs, recently viewed, dark mode (all
  localStorage; page cache stays 100% effective), and **email job alerts** with
  a daily digest cron and signed one-click unsubscribe.
* **Performance module** — zero font requests (system stack), emoji/embed/head
  cleanup, WPJM assets only where needed, takeover mode dequeues the legacy
  pro-v9/UI-kit CSS.

## 6. Suggested rollout

1. Install & activate the plugin; keep all modules on (schema off).
2. Edit the homepage: replace the pro-v9 sections with `[tj360_home]`
   (+ `[tj360_job_alerts]` where you want the subscribe box).
3. Perfmatters: exclude the `tj360p-board-pro` handle from delay/UCSS.
4. Verify, then deactivate the old "pro-v9" front-end styling and don't deploy
   the UI-kit zip. Purge LiteSpeed.
5. Create a `/saved-jobs/` page containing `[tj360_saved_jobs]`.
6. Separately: fix the scraper's region tagging (Canadian jobs tagged "Africa")
   and consider weighting Indian tech sources higher so the homepage matches
   the "India's Tech Career Hub" positioning.
