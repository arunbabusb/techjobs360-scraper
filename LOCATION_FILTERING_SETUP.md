# Location & Category Filtering — Setup (≈10 min in wp-admin)

**Problem this fixes:** clicking a location (e.g. *Bengaluru*) or a category on the
site doesn't show those jobs — the front end just runs a keyword search over
everything. After this, `/find-jobs/?city=bengaluru` lists **every** Bengaluru
job, and category / country / remote / type links actually filter.

## What ships in this repo

| File | Role |
|---|---|
| `techjobs360-job-filters.php` | WordPress plugin: the `[tj_job_search]` landing shortcode + makes the job archive honour `?city`/`?country`/`?remote`/`?job_listing_category`/`?job_listing_type`. Registers the `_tj_*` meta for REST. |
| `job_scraper.py` | Now stores `_tj_job_city`, `_tj_job_country`, `_tj_workplace_type`, `_tj_remote_scope`, `_remote_position` on every new job. |
| `backfill_location_meta.py` + **Backfill Location Meta** Action | Fills that meta in for the **existing** backlog so country/city pages aren't empty. |

How matching works: city/country use the clean `_tj_*` meta, **with a
`_job_location` LIKE fallback** — so city pages work on old jobs even before you
run the backfill. The backfill mainly powers the **country** chips (India/USA/UK)
and exact city matches across the whole archive.

## Steps

1. **Install the plugin.** Zip `techjobs360-job-filters.php` (Plugins → Add New →
   Upload), activate it. *(Or drop the file in `wp-content/plugins/techjobs360-job-filters/` and activate.)*

2. **Create the landing page.** Pages → Add New → title **“Find Jobs”** (this
   gives slug `find-jobs`). In the content add a single shortcode block:

   ```
   [tj_job_search]
   ```

   Publish.

3. **Flush permalinks.** Settings → Permalinks → **Save Changes** (no edits
   needed — this just refreshes routing/pagination).

4. **Point your links at the page.** Update Appearance → Menus and any homepage
   location/category buttons to these URLs (replace the broken
   `/?job_listing_type=…` root links the audit flagged):

   | Link | URL |
   |---|---|
   | Jobs in Bengaluru | `/find-jobs/?city=bengaluru` |
   | Jobs in Hyderabad | `/find-jobs/?city=hyderabad` |
   | Jobs in India | `/find-jobs/?country=IN` |
   | Remote jobs | `/find-jobs/?remote=1` |
   | Data & AI jobs | `/find-jobs/?category=<category-slug>` |
   | Full-time jobs | `/find-jobs/?type=full-time` |
   | Fresher jobs | `/find-jobs/?category=fresher` |

   Find a category's exact slug under **Job Listings → Categories**. You can
   combine params, e.g. `/find-jobs/?country=IN&remote=1&category=data-ai`.

5. **(Recommended) Backfill existing jobs.** GitHub → Actions → **Backfill
   Location Meta** → Run with **execute = false** first, read the dry-run log,
   then run again with **execute = true**. This makes the country chips and exact
   city matches cover the whole archive. *(The plugin must be active first — it
   registers the meta keys.)*

6. **Verify.** Visit `/find-jobs/?city=bengaluru` — you should see a “Jobs in
   Bengaluru” heading with a count and the list piled up, with working
   pagination and the quick-filter chips at the top.

## Supported URL params (`[tj_job_search]` and the job archive)

| Param | Example | Matches |
|---|---|---|
| `city` | `?city=bengaluru` | `_tj_job_city` exact **or** `_job_location` contains it |
| `country` | `?country=IN` | `_tj_job_country` (ISO-3166 alpha-2) |
| `remote` | `?remote=1` | `_remote_position = 1` |
| `category` | `?category=data-ai` | `job_listing_category` taxonomy |
| `type` | `?type=full-time` | `job_listing_type` taxonomy |
| `q` | `?q=python` | keyword (title/content) |

Expired listings (past `_job_expires`) are excluded automatically.

## Notes / limits

- The plugin also hooks `pre_get_posts`, so if your `/jobs/` page is a real WP
  Job Manager **archive**, these same params filter it too. If `/jobs/` is built
  with the `[jobs]` shortcode (AJAX), use the `/find-jobs/` landing page for
  reliable filtering — that path doesn't depend on the theme's search form.
- City coverage is the high-frequency hubs (Indian metros + major global
  cities). Add more in `_CITY_CANON` in `job_scraper.py` (and re-run the
  backfill) as needed.
