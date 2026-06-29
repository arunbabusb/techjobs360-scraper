# TechJobs360 Smart Filters — Research & Deployment Guide

Goal: give TechJobs360 the **best-in-class faceted job search** found on the
world's top boards (Naukri, LinkedIn, Indeed), built natively on the data the
scraper already produces and shipping as a single drop-in WordPress plugin:
**`techjobs360-smart-filters.php`**.

---

## 1. What the best boards actually do (filter teardown)

I studied the search/filter UX of the leading boards. The patterns that make
them feel "smart" — and which this implementation copies — are remarkably
consistent:

### Naukri.com (the gold standard for India tech hiring)
A persistent **left sidebar** of collapsible facet groups, each a list of
checkboxes with a **live count** beside every option:

| Naukri facet            | TechJobs360 equivalent | Source field |
|-------------------------|------------------------|--------------|
| Work mode (WFO/Remote/Hybrid) | **Work mode**     | `_tj_work_mode` meta |
| Experience (slider/buckets)   | **Experience**    | `_tj_seniority` meta |
| Department / Role category    | **Category**      | `job_listing_category` |
| Location (multi-city)         | **Location**      | `job_listing_region` (continent › country) |
| Salary range                  | **Salary disclosed** *(honest variant — see §4)* | `_tj_salary_min` meta |
| Freshness ("Last N days")     | **Date posted**   | core `post_date` |
| Job type / Employment type    | **Job type**      | `job_listing_type` |
| Company / Top companies       | **Company** typeahead | `_company_name` meta |

Plus: multi-select facets, a **"Clear all"**, and the selection reflected in
the URL so a search is shareable.

### LinkedIn Jobs
- Horizontal **filter pills** that open popovers; **active filters shown as
  removable chips**; a prominent **"Reset"**.
- **Date posted**, **Experience level**, **Job type**, **Remote/On-site/Hybrid**,
  **Easy Apply**, **Salary**, **Sort by (Relevance / Most recent)**.

### Indeed
- **Instant (AJAX) refresh** — no full page reload when a filter changes.
- **Date posted**, **Salary estimate**, **Job type**, **Location/Remote**,
  **Experience level**, **Company**, **Education**.
- A **result count** that updates as you filter ("1,240 jobs").

### The cross-board "smart" checklist (all implemented here)
- [x] Faceted sidebar (desktop) that becomes a **drawer** on mobile.
- [x] **Multi-select** facets with **live, cross-filtered counts**.
- [x] **Active-filter chips** with one-click removal + **Clear all**.
- [x] **Instant AJAX** results (reuses WP Job Manager's own AJAX).
- [x] **Sort** control (Relevance / Newest / Oldest).
- [x] **Shareable URL** state (back-button safe).
- [x] **Date-posted / freshness** facet.
- [x] **Company** typeahead.
- [x] Graceful **degradation**: works with JS off; facets with no data hide.
- [x] Dark-mode aware, accessible labels, keyboard-operable.

---

## 2. How it's wired into WP Job Manager (no theme rewrite)

The plugin uses only documented, stable extension points, so a theme update
can't revert it:

1. **`job_manager_job_filters_search_jobs_end`** — renders every facet control
   *inside* WP Job Manager's `<form class="job_filters">`. WPJM serialises that
   whole form into one `form_data` string for its AJAX refresh, so our controls
   ride along automatically — the same mechanism `techjobs360-location-filter.php`
   already relies on.
2. **`job_manager_get_listings`** — reads the submitted facet values and adds
   `tax_query` / `meta_query` / `date_query` / `orderby` clauses to the listings
   query. Purely additive: WPJM's keyword search and built-in filters still apply.
3. **`wp_ajax_(nopriv_)tj360_sf_counts`** — a tiny endpoint returning **live
   facet counts** for the current selection (cached in a short transient). This
   is what makes the numbers update as you filter, Naukri-style.
4. **Front-end JS** (vanilla + jQuery, no build step) — relocates the form into
   a sidebar/results two-column layout, builds the chip bar, runs the mobile
   drawer, keeps the URL in sync, and repaints counts after each refresh.
5. **`register_post_meta`** — registers the `_tj_*` keys for REST so the
   scraper's writes actually persist (see §3).

Everything is namespaced `tj360_sf_` / `TJ360_SF_` and guarded so pages without
the `[jobs]` form cost effectively nothing.

---

## 3. The data layer (how each facet gets populated)

Most facets run on data that already exists (the three WPJM taxonomies +
`post_date` + `_company_name`) and therefore **work the moment the plugin is
activated**. Three facets are backed by new, fast-to-query post meta:

| Meta key            | Values                              | Written by |
|---------------------|-------------------------------------|------------|
| `_tj_work_mode`     | `remote` / `hybrid` / `onsite`      | scraper (new jobs) + backfill (old jobs) |
| `_tj_seniority`     | `fresher` / `junior` / `mid` / `senior` | scraper + backfill |
| `_tj_salary_min`/`_max`/`_currency` | annualised number + currency | scraper only (raw salary isn't stored on old posts) |

- **Going forward:** `job_scraper.py` → `post_to_wp()` now computes and writes
  these on every new listing (reusing the existing `classify_job()` /
  `seniority_category_terms()` logic; salary is annualised from JSearch's raw
  `job_min_salary` / `job_salary_period`).
- **Existing backlog:** `backfill_smart_filter_meta.py` re-derives
  `_tj_work_mode` / `_tj_seniority` from each post's rendered badges + text. Run
  it via the **"Backfill Smart-Filter Meta"** GitHub Action (dry-run first).

> Because `_tj_*` keys are protected (leading underscore), WordPress drops them
> on REST writes unless registered. The plugin's `register_post_meta()` does
> that — so **activate the plugin before running the scraper/backfill**, or the
> meta won't stick.

Any facet whose data isn't present yet simply renders no options and hides
itself — nothing breaks, it just fills in as data arrives.

---

## 4. An honest note on the Salary facet

Salaries on the site span multiple currencies and periods (₹/yr, $/hr, £/mo…).
Bucketing those into shared "0–5 LPA / 5–10 LPA" ranges across currencies would
**mislead** candidates, so instead of a fake range slider the plugin ships a
**"Salary disclosed"** toggle (show only jobs that state pay) and stores an
annualised `_tj_salary_min` for a future, currency-aware range filter. This is
the smart-and-honest choice; flip `TJ360_SF_ENABLE_SALARY` to `false` to hide it.

---

## 5. Deploy

### Step 1 — Install the plugin (pick one), then purge page cache
- **Code Snippets / WPCode:** new PHP snippet → paste all of
  `techjobs360-smart-filters.php` → *Run everywhere* → Activate.
- **mu-plugins:** drop the file in `wp-content/mu-plugins/` (auto-active).
- **Child theme:** paste the code into `functions.php`.

### Step 2 — Confirm the live facets work
Visit `/jobs/`. You should see the sidebar with **Date posted, Job type,
Category, Location, Company** working immediately (these need no new meta).
Selecting options should refresh results instantly and update counts + chips +
the URL.

### Step 3 — Backfill the meta-backed facets
**Prerequisite — configure the repository secrets the backfill authenticates
with.** The **Backfill Smart-Filter Meta** workflow runs
`backfill_smart_filter_meta.py`, which (via `job_scraper.py`) reads these exact
env names for WordPress REST auth — set them under *Settings → Secrets and
variables → Actions* before running:

| Secret | Value |
|--------|-------|
| `WP_URL` | Site URL, e.g. `https://www.techjobs360.com` |
| `WP_USERNAME` | A WordPress user that can edit job listings |
| `WP_APP_PASSWORD` | That user's Application Password |

(These are the same secrets the existing scraper/backfill workflows already use,
so on this repo they're likely set — confirm before proceeding.)

1. Ensure the plugin is active (Step 1) — it registers the `_tj_*` meta for REST,
   without which the writes are silently dropped.
2. Run the **Backfill Smart-Filter Meta** workflow with `execute=false` (dry
   run) and review the log.
3. Re-run with `execute=true`. **Work mode** and **Experience** facets now fill
   in for the whole backlog.

### Step 4 — (Automatic) new jobs
No action needed — the scraper writes the meta on every new post from now on.

---

## 6. Tunables (optional `define()` before the plugin loads)

| Constant                   | Default | Purpose |
|----------------------------|---------|---------|
| `TJ360_SF_LIVE_COUNTS`     | `true`  | Live AJAX facet counts (set `false` to use static term counts only). |
| `TJ360_SF_ENABLE_SALARY`   | `true`  | Show the "Salary disclosed" facet. |
| `TJ360_SF_COUNT_TTL`       | `120`   | Seconds to cache a counts snapshot. |
| `TJ360_SF_TOP_TERMS`       | `200`   | Max terms loaded per taxonomy facet. |

---

## 7. Files in this change

| File | Role |
|------|------|
| `techjobs360-smart-filters.php` | The plugin: faceted UI + query integration + live counts + meta registration. |
| `job_scraper.py` | `post_to_wp()` now writes `_tj_work_mode` / `_tj_seniority` / `_tj_salary_*`; adds `_annualise_salary()`. |
| `backfill_smart_filter_meta.py` | One-off backfill of work-mode/experience meta onto existing jobs. |
| `.github/workflows/backfill-smart-filters.yml` | Manual workflow to run the backfill (dry-run by default). |
| `SMART_FILTERS_GUIDE.md` | This document. |
