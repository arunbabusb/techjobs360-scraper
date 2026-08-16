# AdSense placement fix — loader in `<head>`, plus real ad units

**Date:** 2026-08-16 · **Scope:** live HTML of www.techjobs360.com (homepage + a job page), verified before writing any code

---

## 1. What the live site actually looked like

Earlier work (`techjobs360-ad-revenue-fix.php`) fixed the Perfmatters delay and the
mobile clipping. Re-checking the live HTML today, those fixes are holding — but two
problems it never addressed are still costing most of the revenue.

| Check | Homepage | Job page | Status |
|---|---|---|---|
| `pmdelayedscript` on AdSense | absent | absent | fixed by earlier work |
| `tj360-ad-recovery` override present | yes (48.6% of doc) | yes (54.9%) | live |
| Legacy `tj360-ad-control` clipping | still present (46.9%) | still present (38.3%) | overridden, not deleted |
| **AdSense loader position** | **87.7% of doc** | **84.4%** | **broken — fixed here** |
| **Manual `<ins class="adsbygoogle">` units** | **0** | **0** | **none existed — added here** |

### 1.1 The loader was in the footer

On the homepage `</head>` ends at byte 119,887 and the `pagead2.googlesyndication.com`
script does not appear until byte 203,170 — roughly **83KB of HTML later**, inside an
Ad Inserter `code-block-1` div sitting just after the About / Contact / Privacy footer
links.

Confirmed at source in wp-admin: **Ad Inserter 2.8.18 → Block 1**, containing only the
`adsbygoogle.js` tag, with **Insertion: `Footer`**. Nothing about the block is wrong
except that one dropdown — the publisher ID and the page-type checkboxes are all
correct, so the fix is to switch it to `Header`, not to rewrite the block.

Auto ads needs that tag in `<head>`. Served from the footer, Google is asked to place
ads only once the page has essentially finished rendering, which suppresses
above-the-fold placements and delays every ad request. This is the same *class* of
problem as the Perfmatters delay that was fixed earlier — ads arriving too late — just
arriving by a different route, which is why fixing the delay did not fix it.

### 1.2 There were no manual ad units at all

Not one `<ins class="adsbygoogle">` on either page. The site was 100% dependent on
whatever Auto ads chose to inject. That job page carries ~13,000 words of markup with
no in-content unit, no sidebar unit, and nothing between job cards.

A job board's highest-value inventory is exactly what Auto ads is worst at finding,
because it cannot see where one listing ends and the next begins.

---

## 2. What changed in this PR

All of it lands in the existing **Job Board Pro** plugin as a new `ads` module rather
than as another standalone plugin — the site already carries a dozen loose PHP
snippets, and this one needs the plugin's options, settings screen and render hooks.

| File | Change |
|---|---|
| `includes/ads.php` | **New.** Loader at `wp_head` priority 1; in-feed / in-content / sidebar unit renderer; admin notice about the duplicate footer loader. |
| `techjobs360-job-board-pro.php` | Requires the module, adds its defaults, version → 1.7.0. |
| `includes/admin.php` | AdSense settings section; string sanitizers for the publisher ID and slot IDs. |
| `includes/shortcodes-home.php` | Latest-jobs list caches an array of cards so the in-feed unit can be spliced between two of them. |
| `assets/css/tj360-pro.css` | `.tj360-ad` styling, CLS reservation, un-clipping rules. |

### Design decisions worth knowing

**Every placement is opt-in.** A unit renders only once its numeric slot ID is filled
in under *Job Listings → Job Board Pro*. With no slot configured the markup is omitted
entirely, rather than shipping an empty `<ins>` that reserves space and never fills. A
blank or malformed publisher ID switches all of it off.

**Responsive display units, not true in-feed units.** A real AdSense "In-feed" unit
needs a per-unit `data-ad-layout-key` generated in the AdSense UI. A responsive display
unit needs only the slot ID and performs comparably between cards, so setup stays at
"create a unit, paste the number".

**The in-feed ad is never last.** It is skipped when the list is not longer than the
insertion offset — a trailing ad reads as the end of the list and viewability suffers.

**The `!important` in the CSS is load-bearing.** The legacy `tj360-ad-control` block is
still live and declares `.adsbygoogle { max-height:100px !important }` under 768px. An
important declaration beats specificity, so a plain rule would lose and mobile ads
would render ~35% visible again. The new units are also wrapped in a `.tj360-ad` div,
which means the legacy `.tj-jobs-list .adsbygoogle:nth-child(n+2) { display:none }`
rule cannot match them — the `<ins>` is no longer a direct child of the list.

**The loader has its own switch, separate from the ad units.** Site Kit's AdSense
module prints a loader in `<head>` too, as do several ad plugins. Tying both to one
setting would mean the only way to avoid two loaders was to switch off the ad units as
well. With `ads_loader` off, this plugin renders the units and lets the other plugin
own the loader. Site Kit's presence is detected and surfaced as a non-dismissible
admin notice, but it never flips the setting automatically — detection can only see
that Site Kit is installed, not whether its AdSense module is actually connected.

**Ad markup is spliced outside the transient cache**, so toggling a slot in settings
takes effect without waiting for the 15-minute job-list cache to expire. The cache key
was bumped to `latest_cards_v2_` because the cached value changed from a string to an
array; an old install's cached string must never be read back where an array is
expected.

---

## 3. What you must do (about 15 minutes, and it does not work until you do)

The code cannot create AdSense units or edit Ad Inserter's settings for you.

1. **AdSense → Ads → By ad unit → Display ad**, responsive. Create three:
   `TJ360 In-feed`, `TJ360 In-content`, `TJ360 Sidebar`. Copy each unit's numeric
   `data-ad-slot`.
2. **wp-admin → Job Listings → Job Board Pro → AdSense.** Confirm the publisher ID
   (`ca-pub-8459363476525914`, prefilled from the live site) and paste the three slot
   IDs. Leave any you are not ready for blank.
3. **Settle who owns the loader — exactly one thing may print it.** The culprit is
   confirmed: Ad Inserter 2.8.18, **Block 1**, holding nothing but the
   `adsbygoogle.js` tag, with **Insertion set to `Footer`**. Two ways to fix it, and
   the first is simpler:

   - **Keep Ad Inserter (recommended).** Change Block 1's Insertion dropdown from
     `Footer` to `Header`, save, and then switch **off** "Print the AdSense loader"
     in this plugin's settings. One dropdown, no deploy needed — the loader is fixed
     the moment it is saved and purged, independently of this PR. This plugin then
     only supplies the ad units.
   - **Or hand it to this plugin.** Disable Ad Inserter Block 1 entirely and leave
     "Print the AdSense loader" on.

   Either is fine. Both on is not: the script loads twice, which AdSense treats as a
   setup error. An admin notice nags until one is switched off.
4. **Sidebar unit:** add `[tj360_ad placement="sidebar"]` to a sidebar widget.
5. **Purge all caches** — LiteSpeed/QUIC.cloud "Purge All" plus Perfmatters "Clear Used
   CSS". Until you purge, visitors keep getting the old footer-loader markup.
6. **Verify:** view source on the homepage and confirm `googlesyndication` now appears
   *before* `</head>`, and that it appears only once.

### Still worth doing separately

Delete the legacy `tj360-ad-control` snippet rather than relying on overrides. Its
source is not in this repo — it is an active Code Snippet / WPCode entry or theme code
on the live site. Look for a block containing `tj360-ad-control` and remove the
`max-height: 100px` rules. `cleanup_snippets.py` will not touch it: that script only
deletes *inactive* snippets, and this one is active.

---

## 4. Not addressed here

`AD_MONETIZATION_GUIDE.md` projects $1,150–9,250/month from AdSense plus affiliates.
There is **no affiliate code anywhere in this repo** — no Indeed, ZipRecruiter, Udemy
or Coursera integration, no Ezoic, no Media.net. Those revenue lines are still
aspirational. On a job board at this traffic level, per-click affiliate placements
(Indeed, ZipRecruiter) are likely worth more than display CPM and would be the natural
next piece of work.
