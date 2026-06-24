# Ads not being clipped + every job categorised by default

Two issues addressed in this change.

---

## 1. Robust categorisation mapped to your EXISTING categories

**Problem:** the scraper's classifier used loose first-match keywords and, when a
job didn't match a known role, it filed **no** category at all. Those listings
showed up as **"Uncategorized"** and leaked into unrelated category archives
(e.g. unrelated jobs appearing under `?job_listing_category=mechanical-engineering`).
On top of that the live site had grown to **54 categories**, many of them
duplicates (`DevOps & SRE` + `Cloud & DevOps`, `Cybersecurity` + `Security &
Compliance`, …) or empty legacy terms — confusing to navigate.

**Fix — one canonical taxonomy, mapped to the categories that already exist.**

`job_scraper.py` now holds a single source of truth, `ROLE_CATEGORIES`, whose
names **and slugs exactly match the live `job_listing_category` terms**, so no
duplicate/parallel categories are ever created. The classifier is **scored**
(title hits weigh more than body, multi-word phrases beat single words, ties
break to the more specific role) and **every** job is guaranteed a category —
anything that matches no specific role goes to the established **Other Tech**
catch-all instead of "Uncategorized".

Canonical set (20): Data & AI, Backend Development, DevOps & SRE, Project
Management, Software Engineering, Other Tech, QA & Testing, Full Stack
Development, Frontend Development, Mechanical Engineering, Mobile Development,
Manufacturing Engineering, Hardware Engineering, Civil Engineering, Electrical
Engineering, GenAI & LLM, Engineering Management, Cybersecurity, Data
Engineering, UI/UX Design — plus the experience tags Fresher & Entry-Level and
Off-Campus Drive.

Per your choices, overlapping pairs were consolidated by keeping the established
term: **Cloud & DevOps → DevOps & SRE**, **Security & Compliance → Cybersecurity**,
**Product & Design → UI/UX Design**.

- `backfill_job_categories.py` and `migrate_uncategorized_jobs.py` reuse the same
  classifier + slugs (single source of truth — no drift).
- The daily **Categorise Live WordPress Jobs** workflow uses the *same* canonical
  taxonomy and now (a) files no-role jobs under **Other Tech** and (b) re-files
  jobs that sit on the duplicate/legacy slugs onto the canonical category. Jobs
  already parked in Other Tech are re-checked each run and **promoted** to a
  specific category if one now matches — but never rewritten while they still
  belong there (no churn).

Want a different default bucket? Set env vars before running the scraper:

```bash
DEFAULT_JOB_CATEGORY_NAME="General"   # default: "Other Tech"
DEFAULT_JOB_CATEGORY_SLUG="general"   # default: "other-tech"
```

**To consolidate the existing backlog:** run the **Categorise Live WordPress
Jobs** workflow (GitHub → Actions → Run workflow). It writes in capped batches
(`CATEGORY_WRITE_LIMIT`, default 90/run) to stay polite to the host, so run it a
few times — or let the daily 02:15 UTC schedule work through it over a few days.
As the duplicate categories empty out you can delete/hide them in
**wp-admin → Job Listings → Categories** for a clean menu.

**Two-level menu (parent grouping):** the ~20 categories are now nested under 6
umbrella parents for a clean menu — **Software** (Backend, Frontend, Full Stack,
Mobile, Software Engineering), **Data, AI & ML** (Data & AI, Data Engineering,
GenAI & LLM), **Cloud & Security** (DevOps & SRE, Cybersecurity), **Core
Engineering** (Mechanical, Electrical, Civil, Manufacturing, Hardware), **Design
& QA** (UI/UX Design, QA & Testing), **Management** (Project Management,
Engineering Management). Built by `ensure_category_hierarchy()` (runs at scrape
startup) and the **Apply Category Hierarchy** workflow.

---

## 2. Ads were being hidden/"minimised" — fixed the over-aggressive blocker

**Problem:** `modal-ad-blocker.css` / `modal-ad-blocker.js` were blocking with a
sledgehammer and were hostile to Google AdSense:

- They hid **every `position:fixed` high-z-index `<div>`** — AdSense **anchor**
  and **vignette** ads render exactly that way (`z-index:2147483647`), so they
  were removed.
- They hid anything whose class/id merely contained `overlay`, `modal`, `popup`,
  `ad-container`, `ad-wrapper`, or started with `ad-` — i.e. the site's own
  AdSense slots (the very ones `techjobs360-ad-revenue-fix.php` tries to *show*,
  so the two snippets fought each other).
- The JS ran `querySelectorAll` over ~30 broad selectors **and removed DOM nodes
  every 500 ms forever**, plus a subtree+attribute MutationObserver. On weaker
  phones that constant CPU churn helps trigger Chrome's
  **"This ad used too many resources for your device, so Chrome removed it"**
  intervention — the opposite of the goal.

**Fix (code):** both files were rewritten to be **AdSense-safe and low-overhead**:

- An `isAdSafe()` guard means Google ad nodes (and their containers) are **never**
  touched, and a CSS allow-list force-shows every ad unit.
- Only **named abusive networks** (propellerads, popcash, popads, adsterra,
  popunder…) and **clearly-named content gates / paywalls / newsletter popups**
  are blocked — no broad `[class*="modal/popup/overlay"]` wildcards.
- No more forever-interval: a few bounded passes + a debounced, `childList`-only
  observer. Much less background CPU → fewer "too many resources" removals.

### Action needed to deploy the ad fix (these files are added manually)

1. **CSS:** WordPress → Appearance → Customize → **Additional CSS** — replace any
   old "modal blocker" block with the new `modal-ad-blocker.css`. *(If you don't
   actually run a popunder blocker, you can simply delete the old CSS instead.)*
2. **JS:** if you enqueue `modal-ad-blocker.js` (functions.php / mu-plugin / a
   snippet), replace it with the new version. *(If you're not running it, no
   action.)*
3. **Purge all caches** (LiteSpeed/QUIC.cloud "Purge All" + Perfmatters "Clear
   Used CSS").

### Also recommended in the AdSense dashboard (for "used too many resources")

Chrome's *Heavy Ad Intervention* removes an individual ad creative that uses too
much CPU/network without user interaction. Beyond the code fixes above:

- AdSense → **Ads → By site → Auto ads**: keep ad **density** moderate; avoid
  stacking many large units on one screen.
- Consider turning off the heaviest formats (large **interstitial / vignette**)
  if you see them getting removed often on mobile.
- AdSense → **Brand safety / Blocking controls**: block heavy rich-media / video
  ad categories that commonly trip the limit.

---

## 3. Location: every job now gets a region (was filed nowhere)

**Problem:** the scraper assigned **no** location taxonomy term — location lived
only in post meta + a visual badge — so new jobs were invisible to location
browsing, and the `job_listing_region` taxonomy was a flat mess of 40 terms
(many empty/duplicate).

**Fix (code — automatic):** `classify_region()` reads the **country** from each
job's location string (country names + major cities, whole-word matched), falling
back to **Remote/Global** for remote roles, else the continent being scraped.
`post_to_wp` now assigns a `job_listing_region` term to every job.
`ensure_region_hierarchy()` builds a two-level location menu — continents (Asia,
Europe, North America, Latin America, Africa, Oceania) as parents with countries
nested under them. Runs at scrape startup + via the **Apply Category Hierarchy**
workflow (which now builds both the category and location trees).

---

## 4. Homepage navigation was scrambled (e.g. "Remote India" → "AI ML")

**Problem:** the theme's homepage links were broadly mis-wired:

- Quick-filter chips ran unrelated keyword searches — **"Remote India" →
  `?search_keywords=AI+ML`**, "Fresher Jobs" → `=React`, "Off-Campus" →
  `=DevOps`, "Software Engineer" → `=Cloud`, etc.
- The **"Explore" cards used `?job_category=`**, which WP Job Manager doesn't
  understand (the real query var is `?job_listing_category=`), so they silently
  showed **all** jobs.
- Several links pointed at legacy/empty/merged slugs (`data-science-ai`,
  `full-stack`, `mobile`, `cloud-devops`, `product-design`).

**Fix (code):** `techjobs360-homepage-chips-fix.php` (now **v3.0.0**, "Navigation
& Category Routing Fix") rewrites every broken link server-side to the correct
canonical taxonomy archive (`/?job_listing_category=…`, `/?job_listing_region=…`)
— so "Remote India" goes to `job_listing_region=india`, the Explore cards use the
right query var, and legacy slugs point to the consolidated canonical ones. It
matches relative *and* absolute hrefs and is collision-safe (exact-slug
matching).

### Action needed (this plugin must be deployed — it currently isn't live)

The live HTML still shows the broken hrefs, so the old version isn't active.
Deploy `techjobs360-homepage-chips-fix.php` one of these ways, then **purge the
page cache**:
- **Code Snippets / WPCode:** new PHP snippet → paste the whole file → "Run
  everywhere" → Activate.
- **mu-plugins:** drop the file in `wp-content/mu-plugins/` (auto-active).
- **Child theme:** paste into `functions.php`.

*(The proper long-term fix is to correct these links in the theme template; this
server-side rewrite fixes them for visitors and Google without theme edits.)*
