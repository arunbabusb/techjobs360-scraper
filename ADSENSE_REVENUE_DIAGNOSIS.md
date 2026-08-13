# Why techjobs360.com earns ~$0 despite traffic

Measured against the live site on 13 Aug 2026.

## The finding

**There are no ad units on the site.** Not "badly placed" — zero.

| Page checked | `<ins class="adsbygoogle">` units | adsbygoogle.js |
|---|---|---|
| `/` (homepage) | 0 | 1, in the footer |
| `/jobs/` | 0 | 1, in the footer |
| `/job/gnc-autopilot-engineering-manager-all-genders-stark/` | 0 | 1, in the footer |

`ads.txt` is correct and authorised (`pub-8459363476525914`), the site shows
**Ready** in AdSense, and the loader script is present. But a loader with no
units can only serve **Auto ads**, and Auto ads are evidently not placing —
last 28 days across both sites came to $0.92.

Two compounding problems:

1. **No manual ad units exist.** Every impression the site could earn on 200
   job pages and 39 content pages is simply never requested.
2. **The loader is injected in the footer** (Ad Inserter `code-block-1`, right
   after the copyright line). The auction therefore starts after the whole
   document has parsed. Short sessions — most search bounces — end before any
   ad request goes out.

There is also leftover CSS from the old setup styling `.adsbygoogle` and
`[data-ad-status]` states, which confirms units used to exist and were removed
at some point.

## The fix in this repo

`techjobs360-adsense-units.php` — a plugin that:

- loads `adsbygoogle.js` in `<head>` at priority 1 instead of the footer, and
  suppresses the duplicate footer copy;
- injects responsive display units at six positions: above / mid / below the
  job description, in-feed on archives, mid-content on posts, and a sidebar
  widget;
- reads slot IDs from **Settings → AdSense Units** so nothing is hardcoded;
- reserves height on every unit to keep CLS down.

`techjobs360-ad-revenue-fix.php` (already deployed) stays as-is — it handles the
Perfmatters/LiteSpeed delay-JS exclusions and undoes the old ad-clipping CSS.
The two are complementary: that one stops ads being broken, this one creates
ads to break.

## Deploying

1. Upload `techjobs360-adsense-units.php` to `wp-content/plugins/` and activate it.
2. In AdSense → **Ads → By ad unit → Display ads**, create one **responsive**
   unit per position. Suggested names: `tj-job-top`, `tj-job-mid`,
   `tj-job-bottom`, `tj-archive-feed`, `tj-post-mid`, `tj-sidebar`.
3. Copy each unit's `data-ad-slot` number into **Settings → AdSense Units**.
4. Add the sidebar widget under **Appearance → Widgets** if you want the
   sidebar position.
5. For the in-feed position, add `do_action('tj360_job_card_rendered');` inside
   the job card loop in the job board template.
6. Purge LiteSpeed / QUIC.cloud cache, then view a job page logged out and
   confirm `<ins class="adsbygoogle">` elements are present in the DOM and end
   up with `data-ad-status="filled"`.

## What to expect

New units take roughly 24–48 hours to start filling reliably while AdSense
learns them. Reporting stays noisy for about a week. Judge the change on
page RPM over a full week, not on day one.

## What is not the problem

- **ads.txt** — correct and authorised on both domains.
- **Site approval** — techjobs360.com is Ready.
- **Content depth** — the sampled job page had ~690 words of real content,
  which is fine for a job listing.

## Remaining risk worth watching

200 of the site's ~240 indexed URLs are scraped job listings. Scraped or
aggregated content is the most common trigger for AdSense's "Low value
content" flag — the exact flag avoltium.in is currently sitting under. The
job pages carry original framing today, and that is worth preserving as the
listing count grows.
