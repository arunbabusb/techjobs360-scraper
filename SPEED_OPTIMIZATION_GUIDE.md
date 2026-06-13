# TechJobs360 — Speed Optimization Guide (PageSpeed 90+)

Goal: push **mobile + desktop PageSpeed to 90+** without breaking the Astra theme,
the dark-mode toggle, WP Job Manager, or — most importantly — **AdSense revenue**.

This guide has three parts:

1. **Install the mu-plugin** — automated, safe wins that need zero dashboard work.
2. **Tune the tools you already own** (Perfmatters + LiteSpeed Cache + QUIC.cloud) —
   this is where the *biggest* gains live. The key is a strict **ownership split** so
   the two optimizers never fight each other.
3. **Measure** before/after and **roll back** if anything looks off.

---

## The honest part: ads vs. score

Google AdSense is the single biggest thing holding mobile PageSpeed down. Loaded
eagerly, the AdSense script adds main-thread work and network cost that no amount of
other tuning fully erases. You chose **"eager first ad, lazy-load the rest"** — so:

- the **above-the-fold ad still loads instantly** (bounced visitors see + count an ad →
  revenue protected), and
- everything below the fold is rendered lazily so it stops costing you on first paint.

Realistic outcome with this strategy (estimates — verify with the checker):

| Strategy in use | Mobile | Desktop |
|---|---|---|
| Eager first ad, lazy-render the rest (your choice) | **85–90** | **92–97** |
| + Guest Mode + optional ad-lazy/delay levers (below) | **90–96** | **96–99** |

If a hard mobile-90 is mandatory and you accept a small revenue risk, the optional
**lazy-ads** and **delay-with-fallback** levers in Step 2E close the last few points.

---

## Part 1 — Install the mu-plugin (5 minutes, no dashboard)

`techjobs360-speed-optimizer.php` does the safe gap-filling that the big tools don't:
ad/font **preconnect**, **ad-slot CLS reservation**, **LCP image fix** (logo/first image
loads eager + high priority instead of being lazy-loaded), **async image decoding**, and
**content-visibility** lazy-rendering of below-the-fold job cards & ads. It **never**
minifies, combines, defers, or delays any JavaScript, so ads are untouched.

**Option A — drop-in (simplest):**
1. In cPanel → File Manager, go to `wp-content/`. Create a `mu-plugins` folder if it
   isn't there.
2. Upload `techjobs360-speed-optimizer.php` into `wp-content/mu-plugins/`.
3. Done — mu-plugins auto-activate. Purge cache (LiteSpeed/QUIC → Purge All).

**Option B — one-time installer:**
1. Upload **both** `deploy-speed-optimize.php` and `techjobs360-speed-optimizer.php` to
   the WordPress root (the folder with `wp-load.php`).
2. Visit `https://www.techjobs360.com/deploy-speed-optimize.php?token=tj360speed2026`
3. Read the SUCCESS output, then **delete both web-root files** (the active copy now
   lives safely in `mu-plugins/`).

**Verify it's live:** view page source on the homepage (logged out) and look for
`<!-- TechJobs360 Speed Optimizer: resource hints -->` and `<style id="tj360-speed-hints">`.

> Escape hatch: add `?tj360_nospeed=1` to any URL to disable the plugin for that view.
> Roll back entirely by deleting the file from `mu-plugins/`.

---

## Part 2 — Tune the tools you already own

> ⚠️ **The #1 rule: one job, one tool.** Perfmatters and LiteSpeed can both do CSS/JS
> optimization. If you enable the *same* optimization in *both*, they fight and the site
> breaks. Use this split:
>
> | Job | Owner |
> |---|---|
> | Page cache, object cache, **Guest Mode** | **LiteSpeed Cache** |
> | Image optimization (WebP/AVIF), CDN | **QUIC.cloud** |
> | CSS minify + **Remove Unused CSS** | **Perfmatters** |
> | **Defer / Delay JavaScript** | **Perfmatters** |
> | Local Google Fonts, preload, image lazy-load | **Perfmatters** |
>
> So in **LiteSpeed Cache → Page Optimization**, leave **CSS** and **JS** optimization
> **OFF** (Perfmatters owns those). In **Perfmatters**, leave caching off (LiteSpeed owns it).

### 2A. LiteSpeed Cache (caching only)

`LiteSpeed Cache → Cache`
- [ ] Enable Cache: **ON**
- [ ] Cache Logged-in Users: **OFF**
- [ ] Cache Commenters / REST / login page: defaults are fine
- [ ] The homepage is already force-cached by the SEO Enhancer
      (`tj360_force_cache_for_guests`), which overrides WP Job Manager's no-cache headers.

`LiteSpeed Cache → Cache → Browser`
- [ ] Browser Cache: **ON** (TTL ≥ 31536000 for static assets)

`LiteSpeed Cache → Page Optimization → CSS / JS Settings`
- [ ] **Leave CSS Minify/Combine/UCSS OFF** (Perfmatters owns CSS)
- [ ] **Leave JS Minify/Combine/Defer OFF** (Perfmatters owns JS)
- [ ] HTML Minify: **ON** (safe, and Perfmatters doesn't do HTML)

`LiteSpeed Cache → General → Guest Mode`  ← **big mobile win**
- [ ] Guest Mode: **ON**
- [ ] Guest Optimization: **ON**
- Guest Mode serves a hyper-optimized first view to new visitors and bots (which is
  exactly what PageSpeed/Lighthouse is). **Test it:** load the site in a fresh private
  window and confirm ads still appear and dark-mode still toggles. If anything misbehaves,
  turn Guest Optimization off first, then Guest Mode.

### 2B. QUIC.cloud (images + CDN)

- [ ] CDN: **ON**
- [ ] Image Optimization: **ON** → enables WebP/AVIF + lossless/lossy compression.
      Run "Optimize" once to convert the existing media library. (Huge LCP/“serve
      next-gen images” win, zero visual change.)
- [ ] **Do NOT** enable QUIC.cloud's CCSS/UCSS online services — Perfmatters owns CSS.

### 2C. Perfmatters → Options (remove WordPress bloat)

`Perfmatters → Options → General`
- [ ] Disable Emojis: **ON** (mu-plugin also does this; harmless overlap)
- [ ] Disable WordPress Embeds: **ON**
- [ ] Remove jQuery Migrate: **ON** (safe on Astra)
- [ ] Disable XML-RPC: **ON**
- [ ] Remove Shortlink / RSD / WLW: **ON**
- [ ] Heartbeat: limit/disable on front-end
- [ ] **Leave the REST API ENABLED** — RankMath and the scraper need it.

### 2D. Perfmatters → Assets (the heavy lifters)

`Perfmatters → Assets → CSS`
- [ ] **Remove Unused CSS: ON**, behavior **Used CSS** (file). This is the biggest single
      CSS win — it strips the `* { transition: all }`, unused Astra/WPJM/RankMath CSS, and
      the render-blocking Google-Fonts `@import`.
- [ ] **CSS Safelist** (critical — prevents dark-mode/ad breakage). Add:
  ```
  [data-theme="dark"]
  [data-theme]
  .adsbygoogle
  ins
  .tjobs-*
  .tj360-*
  .tj360gs-*
  .tj-category-card*
  .ast-mobile-*
  .ast-builder-menu-mobile*
  .menu-toggled
  ```
- [ ] Stylesheet Behavior: **Async** (with the safelist above loaded inline/critical).

`Perfmatters → Assets → JavaScript`
- [ ] **Defer JavaScript: ON**
- [ ] **Delay JavaScript: ON** — and this is what keeps ads safe:
  - [ ] In **Delay JavaScript → Exclusions**, confirm these are present (your
        `techjobs360-ad-revenue-fix.php` already injects them, but verify):
    ```
    adsbygoogle
    googlesyndication.com
    googletagservices.com
    google_ad
    gtag
    googletagmanager.com
    google-analytics.com
    ```
  - With ads excluded, Delay JS speeds up *everything except* ads → big mobile TBT win
    **without** delaying a single ad request. This is the core of "eager ads, fast page."
- [ ] If anything breaks, add the offending handle to **Defer/Delay Exclusions** (start
      with `jquery` if a slider/menu misbehaves).

`Perfmatters → Assets → Lazy Loading`
- [ ] Images: **ON**
- [ ] **Exclude Leading Images: 2** (so the LCP image is NOT lazy-loaded — the mu-plugin
      also forces the logo/first image eager, belt-and-suspenders)
- [ ] Add Missing Image Dimensions: **ON** (CLS)
- [ ] DOM Monitoring: **ON**
- [ ] Lazy load iframes + YouTube facade: **ON** (if any embeds exist)

`Perfmatters → Assets → Fonts`
- [ ] **Local Google Fonts: ON** + **Display Swap: ON** — self-hosts Poppins and removes
      the third-party `fonts.googleapis.com` / `@import` round-trip and FOUT. After
      enabling, remove any `@import url('...fonts.googleapis...')` line from
      **Appearance → Customize → Additional CSS** (Local Fonts replaces it).

`Perfmatters → Preloading`
- [ ] Preload your **LCP image** (the homepage hero/logo) and the **primary Poppins woff2**
      (once Local Fonts is on, copy the woff2 URL from page source and preload it).
- [ ] Preconnect: the mu-plugin already adds the AdSense origins; no action needed.

### 2E. Optional levers to cross mobile-90 (only if needed)

After the steps above, re-measure. If mobile is still below 90 and you want the last
points, use **one** of these (each carries a little ad-revenue risk — test for a day and
watch AdSense):

- **Lazy-load below-the-fold ads** (recommended first): set in `wp-config.php`
  ```php
  define('TJ360SO_LAZY_ADS', true);
  ```
  The first ad still loads instantly; the rest fill ~600px before they scroll into view.
  Safe **unless** your ads are filled by inline per-unit `push()` calls — if you see
  blank ad slots after enabling, turn it back off.
- **Delay ads with a fallback timer**: in Perfmatters, remove the ad handles from the
  **Delay JS Exclusions** so ads delay until first interaction. ⚠️ Your previous setup
  delayed ads with *no* fallback and lost revenue — only do this if Perfmatters' delay has
  a timeout/fallback, and watch revenue closely. This is the surest path to 90+ mobile but
  the highest revenue risk.

---

## Part 3 — Measure & roll back

### Measure (mobile + desktop)

Use Google's own engine so QUIC.cloud's bot-blocking doesn't get in the way:

- Web UI: <https://pagespeed.web.dev/> → enter `https://www.techjobs360.com/`
- Or the bundled script (get a free key at
  <https://developers.google.com/speed/docs/insights/v5/get-started>):
  ```bash
  PAGESPEED_API_KEY=xxxx python pagespeed_check.py --min-score 90
  ```
- Or run the **PageSpeed Check** GitHub Action (Actions tab → "PageSpeed Check" → Run).
  Add a `PAGESPEED_API_KEY` repo secret for reliable runs.

Measure **before** you start and **after each part** so you can attribute any change.
Always test in a logged-out / private window (the optimizations skip logged-in users).

### Roll back

| Change | How to undo |
|---|---|
| mu-plugin | Delete `wp-content/mu-plugins/techjobs360-speed-optimizer.php` |
| One request only | Add `?tj360_nospeed=1` to the URL |
| Perfmatters CSS/JS | Toggle the specific option off; "Clear Used CSS" |
| LiteSpeed Guest Mode | Turn Guest Optimization, then Guest Mode, off |
| Everything | Purge all caches after any change |

---

## Quick checklist

- [ ] mu-plugin installed in `wp-content/mu-plugins/` and verified in page source
- [ ] LiteSpeed: cache ON, CSS/JS optimization OFF, Guest Mode ON (tested)
- [ ] QUIC.cloud: CDN ON, Image Optimization ON (media optimized)
- [ ] Perfmatters: Remove Unused CSS ON **+ safelist**, Defer + Delay JS ON **with ad
      exclusions**, Local Google Fonts ON, lazy-load ON (exclude 2 leading images)
- [ ] `@import` font line removed from Additional CSS
- [ ] All caches purged; retested in a private window
- [ ] PageSpeed re-measured (mobile + desktop) and ads + dark mode confirmed working
