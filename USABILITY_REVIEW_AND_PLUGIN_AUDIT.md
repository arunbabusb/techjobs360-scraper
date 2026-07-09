# TechJobs360.com — Usability Review & Plugin Audit (July 2026)

**Date:** 2026-07-09 · **Scope:** live review of www.techjobs360.com (homepage, /jobs/, single job page), plugin inventory via REST API + asset probing, cross-checked against this repo's deploy scripts.

---

## 1. How the site works today (verified live)

- **Stack:** WordPress on LiteSpeed (QUIC.cloud), theme **Astra**, job board **WP Job Manager**, front end rendered by the custom **TechJobs360 Job Board Pro** plugin, faceted search by **TechJobs360 Smart Filters** (`tjf-*` UI confirmed on `/jobs/`).
- **Content:** ~22,466 active jobs / 10,215 companies fed by the Python scraper in this repo; jobs auto-posted to social channels (FS Poster + TJ360 Channel Poster) and pinged to Google (TJ360 Auto Indexer).
- **Pages verified working (HTTP 200):** `/jobs/`, `/job/<slug>/`, `/cv-builder/`, `/tech-salary-calculator/`, `/in-hand-salary-calculator/`, `/blog/`, `/about/`, `/contact/`, `/privacy-policy/`.
- **Caching healthy:** `x-litespeed-cache-control: public,max-age=604800` served on the front page; AdSense (`ca-pub-8459363476525914`) loads on home and jobs pages without content-blocking modals.

### What's already good
- Clear information architecture: Browse Jobs / Jobs by Role / Jobs by Location / Career Tools, keyword+location search with quick-filter chips, stats bar, latest-jobs cards with salary/type/experience badges, top-companies section.
- Job cards and homepage sections are server-rendered (crawlable, no skeleton flash) since Job Board Pro.
- All legal/info pages exist; no pop-ups or intrusive interstitials observed.

---

## 2. Usability issues found (evidence-based, priority order)

### P1 — Broken/malformed category links (double slash)
Category links on the homepage/jobs page render as
`https://www.techjobs360.com//jobs/?search_category=devops-sre&tjf_cat=devops-sre`
(double slash after the domain — 10 occurrences on `/jobs/` alone). Every such URL is a
separate cache entry and a duplicate URL for SEO. The `?search_category=` +
`tjf_cat` link builder (live Smart Filters/theme code — this pattern does not exist in the
repo copy) is concatenating `home_url()` with a leading-slash path. Fix the string
concatenation and redeploy.

### P1 — Inconsistent apply flow on listing cards
On `/jobs/`, some cards link to internal pages (`/job/<slug>/`, 120 links) while others
link **directly out to Adzuna** (`adzuna.in/land/...`, `adzuna.com.au/details/...` — 46
external links). Users clicking two visually identical cards get completely different
experiences, and direct-exit links lose the related-jobs/alerts/save features of the
internal page. If direct linking is an Adzuna API requirement, at minimum add an
external-link icon + `rel="nofollow sponsored"` so the behavior is predictable.

### P2 — Single job page gaps
Verified on `/job/tier-iii-service-desk-engineer/`:
- **No salary** shown (no "Not disclosed" fallback either) — the #1 data point candidates want.
- **Placeholder SVG** where the company logo should be (logo pipeline exists in repo: `backfill_company_logos.py` — run/extend it).
- **No breadcrumbs** anywhere on the site. Rank Math ships a breadcrumb function; hook it into Astra (`astra_entry_content_before`) — one snippet, big orientation win.

### P2 — "Other Tech" is the biggest category
5,097 jobs (≈23%) sit in the catch-all category, so a fifth of inventory is
effectively unbrowsable by role. Improve `backfill_job_categories.py` keyword rules and
re-run `migrate_uncategorized_jobs.py`.

### P2 — Band-aid layering on the homepage
The "Navigation & Category Routing Fix" plugin (chips-fix v3.0.0) rewrites broken theme
links **in an output buffer on every page view**. It works, but it's CPU on every request
and breaks silently whenever the theme markup changes. The durable fix is already built:
replace the old homepage blocks with Job Board Pro's `[tj360_home]` shortcodes, then
delete chips-fix.

### P3 — Brand/SEO inconsistencies
- Homepage title: `India's Tech Career Hub — From Freshers to Senior Engineers. – TechJobs360` (stray period before the site-name separator).
- Site tagline says "Tech & Clean Energy Jobs Worldwide" while the title says India-first — pick one positioning and align title/tagline/hero.
- Nav menu items use query URLs (`/?job_listing_region=india`) instead of pretty taxonomy archives — works, but less cacheable and weaker for SEO.

### P3 — Page weight
Homepage HTML alone is **351 KB** with 25 script tags and 10 inline style blocks —
residue of the stacked CSS "fix" layers. Finishing the Job Board Pro takeover (§4) and
deleting the superseded snippets is the cleanup path.

### P3 — Duplicate social posts risk
`techjobs360-channel-poster` exists **twice** on the server: as
`techjobs360-channel-poster/techjobs360-channel-poster.php` (the copy
`deploy_php_snippets.py` manages) **and** as a root single-file
`techjobs360-channel-poster.php`. *Update (authenticated status check,
2026-07-09):* the folder copy is **active v2.3.0** and the root copy is
**inactive v2.2.0** — so no double-posting today; the root copy is stale
clutter to delete.

### P3 — Repo drift: live plugins are ahead of the repo
The same status check showed `techjobs360-job-board-pro` live at **v1.2.1**
(repo: 1.1.0) and `techjobs360-channel-poster` live at **v2.3.0** (repo:
1.1.0), while `techjobs360-smart-filters` is **deliberately deactivated**
live (Job Board Pro ≥1.2 renders the /jobs/ filter UI itself). Running
`deploy_php_snippets.py` naively would have silently *downgraded* the live
site; the script now carries a no-downgrade guard and no longer manages
smart-filters. The live v1.2.1/v2.3.0 sources should eventually be pulled
back into this repo so the repo is the source of truth again.

---

## 3. Plugin audit — keep / delete list

Inventory detected live via `wp-json` namespaces + direct file probes (file present ≠ active; verify active state in **wp-admin → Plugins** before deleting).

### Third-party plugins

| Plugin | Status | Verdict | Why |
|---|---|---|---|
| WP Job Manager | active | ✅ **KEEP** | The job board itself. |
| Rank Math SEO | active | ✅ **KEEP** | Titles, sitemaps, JobPosting schema (with `rankmath-job-fix`). |
| LiteSpeed Cache | active | ✅ **KEEP** | Server is LiteSpeed + QUIC.cloud; cache is working. Never add a second cache plugin. |
| Ad Inserter | active | ✅ **KEEP** | The single ad-management path for AdSense. |
| FS Poster | active | ✅ **KEEP** | Paid social auto-poster, actively used (bridge + templates built June 2026). |
| WPCode (insert-headers-and-footers) | installed | ⚠️ **REVIEW** | Keep **only** if it holds head snippets (AdSense verification / analytics). Migrate any CSS/PHP fix snippets into Job Board Pro, then reassess. Likely home of the unexplained live-only "cache fix" snippet (`x-tj360-cache-fix: v1.1.0` header — not in this repo; document or fold into Job Board Pro). |
| **Easy MCP AI** | active | ❌ **DELETE** | Exposes public MCP/AI control endpoints (`/wp-json/easy-mcp-ai/v1`, `mcp`, `wp-abilities/v1`). Nothing in this repo uses MCP — the scraper uses standard REST with an app password. Pure attack surface with no visitor benefit. |

### Custom TechJobs360 plugins

| Plugin | Status | Verdict | Why |
|---|---|---|---|
| techjobs360-job-board-pro | active | ✅ **KEEP** | The consolidated front end (homepage sections, cards, single-job page, alerts, saved jobs). |
| techjobs360-smart-filters | installed, inactive | ✅ **KEEP (inactive)** | Deliberately deactivated — Job Board Pro ≥1.2 renders the `/jobs/` filter UI itself. Kept installed as a fallback; removed from the deploy script so deploys don't re-activate it. The `//jobs/` double-slash bug (P1) is fixed site-wide by the new URL-hygiene snippet. |
| techjobs360-channel-poster (folder copy) | active | ✅ **KEEP** | Telegram/WhatsApp/Slack/Discord posting; this is the copy `deploy_php_snippets.py` manages. |
| **techjobs360-channel-poster.php (root single-file copy)** | present | ❌ **DELETE** | Duplicate of the above → double-posting risk. |
| techjobs360-auto-indexer | active | ✅ **KEEP** | Google Indexing API pings; no Instant Indexing plugin is installed, so this is the only indexing path. |
| rankmath-job-fix | active | ✅ **KEEP** | Fixes Rank Math schema for job listings. |
| techjobs360-homepage-chips-fix | active | 🔶 **PHASE OUT** | Output-buffer link rewriter on every request. Rebuild the homepage with Job Board Pro's `[tj360_home]`, verify links, then delete. |
| **techjobs360-location-sidebar** | active | 🔶 **DEACTIVATE, delete later** | Superseded by Job Board Pro's filter UI, but it's live-active, so `cleanup_plugins.py` only deactivates it (one-click reversible). Delete once `/jobs/` is confirmed fine without it. Removed from the deploy script's `SNIPPETS` so it doesn't come back. |
| techjobs360-location-filter | not found live | ✅ already gone | Remove from deploy script (same as above). |
| techjobs360-styles (apply_css.py snippet) | not found live | — | If it reappears in wp-admin, delete once Job Board Pro takeover mode is confirmed on. |
| "TechJobs360 Pro v9" styling / "TechJobs360 UI Kit" | check wp-admin | ❌ **DELETE if present** | Job Board Pro's README explicitly says to deactivate both once takeover mode is verified (kills ~400 KB of fighting CSS). |

### Themes

| Theme | Status | Verdict |
|---|---|---|
| Astra | active | ✅ KEEP |
| **JobScout** | inactive, but its `images/banner-image.jpg` is still hot-linked by the live homepage | ❌ Re-upload that image to the Media Library, repoint the reference, then **delete the theme**. Keep one default theme (e.g. Twenty Twenty-Five) as fallback. |

**Net result:** 10–11 active plugins after cleanup — lean for a job board — with exactly one plugin per job: board (WPJM), search (Smart Filters), front end (Job Board Pro), SEO (Rank Math + job fix), cache (LiteSpeed), ads (Ad Inserter), social (FS Poster + Channel Poster), indexing (Auto Indexer).

---

## 4. Roadmap to "best in class" user-friendliness

**Week 1 (fixes, no new features)**
1. Fix the `//jobs/` double-slash in the category link builder; purge LiteSpeed cache.
2. Delete: Easy MCP AI, duplicate channel-poster copy, JobScout theme (after moving the banner image), Pro v9/UI Kit if still present; deactivate location-sidebar.
3. Add breadcrumbs (Rank Math function in an Astra hook).
4. Fix the homepage `<title>` and align India-vs-worldwide positioning across title/tagline/hero.

**Weeks 2–3 (consistency)**
5. Unify listing cards: internal `/job/` page for everything; external Adzuna links only from the Apply button, marked with an external-link icon + `rel="nofollow sponsored"` (verify Adzuna API ToS on required linking).
6. Salary: show a "Salary not disclosed" badge when absent and add a "Has salary" facet to Smart Filters (meta already exists via the scraper).
7. Run `backfill_company_logos.py` and improve `backfill_job_categories.py` rules to shrink "Other Tech" from 5,097 toward <1,000, then `migrate_uncategorized_jobs.py`.

**Week 4 (consolidation)**
8. Rebuild homepage with `[tj360_home]`, verify all chips/cards, delete chips-fix.
9. Move nav menu items from query URLs to taxonomy archive URLs.
10. Surface Job Board Pro's job-alerts signup on `/jobs/` and the single-job page — it's built but under-promoted, and it's the retention feature the site currently lacks.

---

*Method note: plugin inventory was gathered from the public REST index (`/wp-json/` namespaces: rankmath, litespeed, fs-poster, ad-inserter, easy-mcp-ai, wpjm-internal, astra) and direct probes of `wp-content/plugins/<slug>/readme.txt` (200 = present). File presence was confirmed for every "present/active" row above; deletion should still be double-checked against the Plugins screen since an inactive file probe can't distinguish active from deactivated.*
