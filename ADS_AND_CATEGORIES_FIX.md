# Ads not being clipped + every job categorised by default

Two issues addressed in this change.

---

## 1. Jobs now get a real category by default (no more "Uncategorized")

**Problem:** the scraper's classifier used loose first-match keywords and, when a
job didn't match a known role, it filed **no** category at all. Those listings
showed up as **"Uncategorized"** and leaked into unrelated category archives
(e.g. unrelated jobs appearing under `?job_listing_category=mechanical-engineering`).

**Fix (code — automatic, no action needed):**

- `job_scraper.py` `classify_job()` is now **scored** (title hits weigh more than
  body hits, multi-word phrases beat single words, ties break to the more
  specific role) and covers far more roles: Software Engineering, Security &
  Compliance, Cloud & DevOps, Data Engineering, GenAI & LLM, Product & Design,
  plus all the existing engineering/dev roles.
- **Every** imported/scraped job is now guaranteed a category. Anything that
  matches no specific role falls back to a default bucket **"Other Jobs"**
  (slug `other-jobs`) instead of being left uncategorised.
- Because `backfill_job_categories.py` and `migrate_uncategorized_jobs.py` reuse
  `job_scraper.py`'s classifier, they inherit this automatically — single source
  of truth.
- The daily **Categorise Live WordPress Jobs** workflow
  (`.github/workflows/categorise-live-jobs.yml`) now also assigns the default
  bucket to existing live jobs that match no role (instead of skipping them), so
  the current backlog stops showing "Uncategorized" too.
- Category **slugs match** what the live site already uses
  (`software-engineering`, `cloud-devops`, `data-ai`, `security-compliance`, …),
  so there is no re-categorisation churn.

Want a different default bucket name? Set env vars before running the scraper:

```bash
DEFAULT_JOB_CATEGORY_NAME="General"   # default: "Other Jobs"
DEFAULT_JOB_CATEGORY_SLUG="general"   # default: "other-jobs"
```

**To clear the existing backlog now:** run the **Categorise Live WordPress Jobs**
workflow (GitHub → Actions). It processes in capped batches per run, so run it a
few times (or let the daily 02:15 UTC schedule work through it).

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
