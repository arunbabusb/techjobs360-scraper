# TechJobs360 — Performance & User-Friendliness Audit (vs. competitors)

**Date:** 2026-06-29  **Method:** live scan of `https://www.techjobs360.com/`
and `/jobs/` (cache-busted `curl` timing + full HTML/resource analysis + REST
namespace probe). Lighthouse couldn't be run here (the sandbox proxy MITMs TLS,
and disabling cert verification is not allowed), so the numbers below are
**real measurements** from the wire — not estimates — but Core Web Vitals
(LCP/INP/CLS) should be confirmed with PageSpeed Insights once the config fixes
land.

---

## TL;DR — why the scores dropped, and the fix priority

The site is **already well-optimised at the asset level** (LiteSpeed Cache +
Perfmatters are doing combine/defer/lazy-load). The score regression is **not**
unminified JS/CSS. It is three things, in priority order:

| # | Problem (measured) | Impact | Owner |
|---|--------------------|--------|-------|
| **P0** | **TTFB ≈ 2.2–2.7 s** on a cache MISS | Speed score, LCP | Hosting / cache config |
| **P0** | **212 KB of inline CSS per page** (51% of the HTML) | Speed, page weight | LiteSpeed setting |
| **P0** | **No real job filtering** (only keyword + location) | User-friendliness | ✅ fixed — Smart Filters plugin |
| **P1** | **7 ad insertion points** on `/jobs/` + ads with no reserved space | UX + CLS + "intrusive ads" penalty | Ad Inserter config |
| **P1** | **118 KB inline JS**, gtag + AdSense not deferred | INP/TBT | Perfmatters "Delay JS" |
| **P2** | Images render with **no width/height** | CLS | theme / code |

---

## What was measured

```
Page            TTFB        Total load   HTML size
/ (home)        2.74 s      4.43 s       477 KB
/jobs/          2.19 s      3.66 s       417 KB

/jobs/ HTML composition (413 KB total):
  inline CSS .......... 212 KB  (15 <style> blocks)   ← 51% of the page
  inline JS  .......... 118 KB  (21 <script> blocks)
  JSON-LD ............. 3.4 KB
  external CSS ........ 1 file  (Google Fonts, via Perfmatters)
  external JS ......... 11 files (8 already defer/async)
  ad insertion points . 7 (Ad Inserter "code-block" divs)
  3rd-party JS ........ AdSense ×2, gtag ×1 (NOT deferred)
Cache: LiteSpeed full-page cache (HIT = fast; MISS = the 2.2–2.7 s above)
Lazy-load: active (data-src / lazyloaded present)
Stack: Astra theme, WP Job Manager, LiteSpeed, Perfmatters, Ad Inserter,
       Rank Math, FS Poster, WP Full Stripe, + custom tj360 plugins
```

---

## How competitors do it (Naukri / LinkedIn / Indeed)

| Dimension | Top boards | TechJobs360 today |
|-----------|-----------|-------------------|
| TTFB | < 0.5 s (edge + server cache + object cache) | **2.2–2.7 s** on miss |
| Search UX | **Faceted sidebar** (work mode, experience, salary, freshness, type) with live counts, instant AJAX, shareable URLs | keyword + location only → **Smart Filters plugin fixes this** |
| Ads on search | 0–2, never between every card, space reserved | **7 insertion points**, no reserved space |
| Mobile | sticky search, filter "drawer", thumb-friendly | drawer shipped in Smart Filters; sticky search recommended |
| CWV targets | LCP < 2.5 s, INP < 200 ms, CLS < 0.1 | LCP at risk from TTFB; CLS at risk from ads/images |

The single biggest *user-friendliness* gap vs. these boards was the absence of
real filtering — which the **Smart Filters** plugin (already built, deploy via
`mu-plugins`) closes. The rest is mostly **config**, not code.

---

## Action plan (exact steps, by owner)

### P0 — Speed (config / hosting; biggest wins, no code)

1. **Cut TTFB with an object cache.** Enable **LiteSpeed Object Cache** backed
   by Redis or LSMCD (Heroxhost/cPanel → LiteSpeed → enable Memcached/Redis).
   This is the #1 lever — every cache-miss render currently does ~2.5 s of
   PHP+DB work. Target < 0.8 s.
2. **Stop inlining 212 KB of CSS on every page.** In **LiteSpeed → Page
   Optimization → CSS**: keep "CSS Minify/Combine" but turn **"Inline CSS
   Async" / full inline OFF**, and enable **UCSS (Unused CSS)** + **"Load CSS
   Asynchronously"** so each page ships a small critical-CSS block plus a
   *cached, external* combined stylesheet instead of re-sending 212 KB inline
   on every navigation. Expected: 212 KB → ~20–40 KB.
3. **Warm the cache** (LiteSpeed → Crawler) and **raise the public cache TTL**
   so real users hit HIT, not the 2.5 s MISS path.

### P0 — User-friendliness (code; already built)

4. **Deploy the Smart Filters plugin** (`techjobs360-smart-filters.php` →
   `wp-content/mu-plugins/`, then LiteSpeed → Purge All). Adds the faceted
   sidebar/drawer the top boards have. Then run the **Backfill Smart-Filter
   Meta** workflow so Work-mode/Experience facets fill in. (See
   `SMART_FILTERS_GUIDE.md`.)

### P1 — Ad experience (config; UX + CLS + page-experience penalty)

5. **Cut ad density on `/jobs/` from 7 to ≤ 2–3** (Ad Inserter → disable the
   between-listing insertions on the search/archive page). High ad density on
   search pages is both an annoyance and a Google page-experience signal.
6. **Reserve ad space to kill CLS.** Ad Inserter → each block → enable **"Reserve
   space" / set a fixed height** so the layout doesn't jump when ads load.
7. **Delay AdSense + gtag** until first interaction. Perfmatters → **"Delay
   JavaScript"** (or LiteSpeed → JS Defer) → add `adsbygoogle.js`,
   `googletagmanager`. Revenue-neutral, big INP/TBT win.

### P2 — Polish

8. **Add `width`/`height` (or `aspect-ratio`) to images** so lazy-loaded logos
   don't shift layout (CLS). None currently carry dimensions.
9. **Sticky search bar on mobile** for `/jobs/` (matches Naukri/Indeed).
10. **Trim inline JS (118 KB)** by delaying non-critical inline scripts via
    Perfmatters.

---

## What is NOT the problem (so we don't waste effort)

- CSS/JS **minification & combination** — already done by LiteSpeed.
- **Render-blocking JS** — 8 of 11 external scripts already `defer`/`async`.
- **Lazy-loading** — already active.
- **Viewport / mobile meta** — correct (single, proper viewport tag).

---

## Measure-after checklist

After the P0 config changes + plugin deploy, re-test on **PageSpeed Insights**
(mobile) and confirm:
- TTFB < 0.8 s, LCP < 2.5 s, CLS < 0.1, INP < 200 ms
- `/jobs/` HTML < ~150 KB (inline CSS dropped)
- Smart Filters sidebar renders; facet counts update on selection

I can implement any of the **code-level** items (image dimensions, sticky
mobile search, an ad-space CLS reservation snippet) as drop-in `mu-plugins`
files on request — they're left out of an auto-push here because they're
outward-facing and want a quick visual check on the live theme first.
