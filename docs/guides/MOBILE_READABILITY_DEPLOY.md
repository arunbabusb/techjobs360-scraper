# Mobile Readability Fix — Deployment Guide

## What This Fixes

Yesterday's accessibility CSS (added via Antigravity) passes desktop WCAG
but on **mobile** the combination of:

- Light-grey design tokens — `--tj-text-muted: #94a3b8` (~2.4:1 contrast),
  `--tj-text-secondary: #64748b`
- JobScout theme's `font-weight: 300` global
- Mobile font sizes of `0.7–0.85 rem` (≈ 11–14 px)

…makes the time stamp, location, badges, hero subtitle, footer, and job-card
meta nearly invisible.

This fix:

| Element | Before | After |
|---|---|---|
| `--tj-text-muted` | `#94a3b8` (2.4:1) | `#475569` (7.5:1) |
| `--tj-text-secondary` | `#64748b` (4.5:1) | `#334155` (10.4:1) |
| Body font weight | `300` | `400` |
| Mobile body font-size | `~14 px` | `16 px` |
| Job-card title (mobile) | `0.9 rem` | `1 rem` + 600 weight |
| Job-card meta (mobile) | `0.81–0.85 rem` | `0.9 rem` + 500 weight |
| Badges (mobile) | `0.7–0.72 rem` | `0.78 rem` + 700 weight |
| Inputs | `0.9 rem` | `16 px` (kills iOS auto-zoom) |
| Touch targets | varied | `min 44×44 px` |

Desktop view is **unchanged** — all overrides are inside `@media (max-width: 768px)`
or token swaps that strengthen contrast (which only improves the desktop score).

---

## Deployment — Option A: WordPress Customizer (easiest, recommended)

1. Log in to WordPress admin → **Appearance → Customize → Additional CSS**.
2. Scroll to the **bottom** of the existing CSS (yesterday's accessibility CSS
   should be there).
3. Paste the **entire contents** of `MOBILE_READABILITY_FIX.css` below it.
4. Click **Publish**.
5. On your phone, hard-refresh (close tab, reopen, or pull-to-refresh).

> **Do not replace** the existing CSS — append.

---

## Deployment — Option B: Theme Function (survives Customizer wipes)

If you don't want it sitting in the Customizer, add it via the SEO Enhancer
plugin (it's already loaded on every page).

Edit `wp-content/plugins/techjobs360-seo-enhancer/techjobs360-seo-enhancer.php`
and add at the very bottom:

```php
add_action('wp_head', 'tj360_mobile_readability_css', 100);
function tj360_mobile_readability_css(): void {
    // Paste the contents of MOBILE_READABILITY_FIX.css inside the heredoc
    echo "<style id='tj360-mobile-readability'>\n";
    readfile(plugin_dir_path(__FILE__) . 'mobile-readability.css');
    echo "</style>\n";
}
```

Then upload `MOBILE_READABILITY_FIX.css` (renamed `mobile-readability.css`)
into the same plugin folder.

---

## Verify the Fix

After deploying, open Chrome DevTools → Lighthouse → **Mobile** profile and run:

- **Accessibility** should stay at the same score (or improve, because of
  the stronger contrast tokens).
- **Performance** should be unaffected — the file is < 4 KB.

On the phone itself, check:

- [ ] Job-card time ("5 hours ago") is dark enough to read
- [ ] Job-card location text is dark enough to read
- [ ] Badges (REMOTE, FULL-TIME, etc.) are crisp
- [ ] Hero subtitle is readable over the background
- [ ] Search inputs do **not** auto-zoom when tapped (iOS)
- [ ] Footer text on dark background is readable

---

## Rollback

If anything looks worse:

- **Option A:** Remove only the pasted block from Customizer → Additional CSS.
- **Option B:** Remove the `add_action` you added and delete the uploaded CSS file.
