# TechJobs360 — Revenue & Social Posting Recovery Plan

**Date:** 2026-06-10 · **Scope:** full review of www.techjobs360.com (live site), FS Poster output, scraper quality

---

## 1. Why ad revenue dropped while traffic grew

All three causes were verified on the **live homepage HTML**:

| # | Problem found on live site | Effect on revenue |
|---|---|---|
| 1 | `adsbygoogle.js` is tagged `type="pmdelayedscript"` — **Perfmatters "Delay JavaScript" delays AdSense** until the visitor scrolls or taps | Visitors who bounce without interacting (most search traffic) generate **zero ad requests**. More traffic ≠ more impressions. |
| 2 | Inline CSS `tj360-ad-control` clips every ad on mobile: `.adsbygoogle { max-height: 100px; overflow: hidden }` | A 250–300px ad renders ~35% visible → **viewability collapses → AdSense lowers bids site-wide**. Partially hidden ads can also trigger policy review. |
| 3 | `.tj-jobs-list .adsbygoogle:nth-child(n+2) { display: none }` hides in-feed ads **after** they are requested | Dead impressions that further drag down CPMs. |

Bonus finding: your **GA4 gtag.js is also delayed**, so Analytics under-reports the very traffic increase you're seeing.

### Fixes shipped in this PR
- **`techjobs360-ad-revenue-fix.php`** (new plugin) — excludes AdSense/GA scripts from Perfmatters delay/defer via official filter hooks, and prints override CSS (late in `<head>`) that un-clips mobile ads and un-hides in-feed ads.
- **`apply_css.py`** — same CSS overrides added to the Additional-CSS deployer as a second deployment path.

### What YOU must do (10 minutes, wp-admin)
1. **Upload & activate** `techjobs360-ad-revenue-fix` plugin (zip provided).
2. Belt-and-braces: **Perfmatters → Assets → JavaScript → Delay Behavior → Exclusions**, add each on its own line: `adsbygoogle`, `googlesyndication.com`, `gtag`, `googletagmanager.com`.
3. **Purge all caches** (LiteSpeed/QUIC.cloud "Purge All" + Perfmatters "Clear Used CSS"). Until you purge, cached pages still serve the broken markup.
4. In **AdSense → Ads → By site**: confirm Auto ads is ON for techjobs360.com and enable **Anchor ads** (top) — high-revenue, policy-safe.
5. Check **AdSense → Policy center** for any "ad serving limit" notice. If one exists, the clipped-ads issue above is the likely cause; it clears after the fix has been live a while.
6. Expect recovery to show within **3–7 days** (AdSense re-learns viewability slowly).

---

## 2. Why social posts looked like gibberish

**Root cause:** FS Poster's `{post_excerpt}` tag reads the `post_excerpt` column straight from the database. Jobs posted before the excerpt fix have an **empty excerpt**, so FS Poster falls back to raw post content — which for scraped jobs **begins with a `<style>` CSS block and JSON-LD schema**. That raw CSS/JSON is exactly the gibberish your followers saw.

### Fixes shipped in this PR
- **FS Poster bridge v1.4.0** (`fsposter-wjm-bridge.php`):
  - generates a clean plain-text **`fsp_summary`** field for every job (CSS/HTML/URLs/emoji stripped, ~240 chars);
  - **backfills empty `post_excerpt`** in the database for all existing jobs (runs on activation + daily), eliminating the gibberish fallback forever;
  - new LinkedIn/Telegram templates that lead with the **role title, company, location**, then the summary — written so a reader instantly understands what the job is, no clarification comments needed.
- **`job_scraper.py`** now sends `fsp_summary`, `fsp_employer`, `fsp_location`, `fsp_apply_url` with every new job.

### What YOU must do (5 minutes)
1. **Upload bridge v1.4.0** (zip provided) replacing the old version, activate it.
2. Open **Settings → FSPoster WJM Bridge → "Sync All Jobs Now"** (one click — backfills every old job).
3. In **FS Poster → Accounts**, open each channel (LinkedIn, Telegram, etc.) → **Post Template** and **rebuild the message using FS Poster's keyword buttons** (Post Title, Post Excerpt, Short URL) — match the layout from the bridge settings page. Do **not** hand-type tags: FS Poster only knows `{post_title}` / `{post_excerpt}` / `{short_link}` (not `{title}` / `{excerpt}`), and custom-field tags must be added via the *Custom Field* keyword button. For Telegram, set parse mode to **Markdown**.
4. Send a test share on one recent job to confirm.

> **Update (bridge v1.6.0):** the recommended templates now use **core post tags only**
> (`{post_title}`, `{post_excerpt}`, `{short_link}`) so a post can never print raw `{…}` text,
> even if the bridge isn't installed. Company/location are an optional enhancement via the
> *Custom Field* keyword. See `SETUP_SECRETS.md` for the exact layouts and a rendered example.

---

## 3. Scraper / job-quality improvements shipped

| Change | File | Why |
|---|---|---|
| **Cross-run duplicate fix** — the title+company dedup was reset every run, so the same job from two sources on different days posted twice (e.g. the duplicate Rippling/Acxiom listings on your homepage). Now seeded from the persisted dedup file. | `job_scraper.py` | duplicate cards looked broken & dilute SEO |
| **German/foreign-language rejection** — catches titles like "Initiativbewerbung (alle Identitäten)" (live on your homepage) and "(m/w/d)" markers, plus a description-level language check | `job_quality_filter.py` | non-English posts confuse readers & advertisers |
| **Duplicate cleanup** — the cleanup workflow now also finds existing duplicates on WordPress (same title+company) and removes the newer copies, keeping the indexed original | `cleanup_junk_jobs.py` | clean up what's already live |
| **Cleaner excerpts** — social summary skips "About the role:" boilerplate, strips URLs/emails | `job_scraper.py` | readable social posts & meta descriptions |

**Run after merging:** GitHub → Actions → **"Cleanup junk jobs"** workflow (dry-run first, then execute) to purge existing duplicates and foreign-language posts.

---

## 4. Found but not fixable from this repo

- **Navigation menu renders twice** on the homepage (theme/builder issue — check Appearance → Menus and your theme's header settings for a duplicate menu widget).
- The "7,265+ Active Jobs" claim on the homepage should be a real count or removed — mismatched claims hurt trust.
- The legacy `tj360-ad-control` CSS snippet lives somewhere in WordPress (WPCode snippet or theme custom code). My plugin overrides it, but you can delete the snippet entirely: look in **Code Snippets / WPCode** for a block containing `tj360-ad-control` and remove the `max-height: 100px` ad rules.
