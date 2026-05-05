# TechJobs360 — Master Fix Deployment Guide

## What Was Fixed (and Why)

| # | Issue | Root Cause | Fix Applied |
|---|-------|------------|-------------|
| 1 | **Logo not displaying / wrong size** | No `height` constraint; empty `alt=""` | CSS forces `height:44px`, `object-fit:contain`, `opacity:1` always |
| 2 | **Dropdown menus not working on mobile/touch** | CSS hover-only — touch devices don't fire hover | JS adds click/tap toggle + `.dropdown-open` class |
| 3 | **Mobile hamburger doesn't open menu** | No JS toggle handler on Astra's button | JS builds slide-in panel, wires all buttons, closes on backdrop click/Escape |
| 4 | **Titles 60–80px on mobile (unusable)** | Astra theme CSS specificity war | Ultra-high specificity selectors + `clamp()` for fluid sizing |
| 5 | **Custom CSS overridden by theme** | Theme selectors more specific than custom CSS | Plugin CSS loads after theme CSS, uses targeted overrides with `!important` only where needed |
| 6 | **Color clash** (blue header + pink button + teal badge) | 5 unrelated primary colors | Unified design token system (`--color-primary`, `--color-accent`) |
| 7 | **"Internships" links to cybersecurity** | Wrong category slug in menu | PHP `wp_nav_menu_objects` filter + JS fallback fix |
| 8 | **No meta descriptions** | Not added anywhere | PHP hook adds auto-generated descriptions from job data |
| 9 | **No Open Graph / Twitter Card tags** | Missing entirely | PHP hook outputs complete OG + Twitter Card markup |
| 10 | **No schema.org structured data** | WP Job Manager doesn't add it by default | PHP outputs full `JobPosting` schema on every job listing |
| 11 | **`* { transition: all 0.3s ease }` — kills performance** | Universal transition (300-400% CPU overhead) | Removed; targeted transitions only on interactive elements |
| 12 | **`@import` for fonts (render-blocking)** | Blocks CSS parse | `<link rel="preconnect">` added in `<head>` instead |
| 13 | **`img { loading: lazy }` in CSS (does nothing)** | `loading` is an HTML attribute, not CSS | PHP filter adds `loading="lazy"` to attachment images |
| 14 | **Mobile padding too small (8px)** | Theme default | Enforced 16px minimum on all mobile containers |
| 15 | **No accessible focus states** | Missing CSS | `:focus-visible` outline added globally |
| 16 | **No reduced-motion support** | Missing | `@media (prefers-reduced-motion: reduce)` block added |
| 17 | **Modal/popup ads spamming** | Ad network JS | CSS blocks known popup patterns, prevents body scroll lock |
| 18 | **No canonical URLs** | Not set | PHP outputs `<link rel="canonical">` (skips if Rank Math / Yoast active) |
| 19 | **Job cards weak visual hierarchy** | No clear title/company/meta distinction | Typography scale: title 18px bold, company 14px medium, meta 12px subtle |
| 20 | **No keyboard navigation in dropdowns** | JS missing | Enter/Space opens, Escape closes; focus trap in mobile panel |

---

## Deployment — Two Options

### Option A: Plugin (Recommended — survives theme updates)

1. In cPanel File Manager, create folder:
   ```text
   /public_html/wp-content/plugins/techjobs360-seo-fix/
   ```

2. Upload these 3 files into that folder:
   - `techjobs360-seo-fix.php`
   - `TECHJOBS360-MASTER-FIX.css`
   - `techjobs360-menu-fix.js`

3. Go to **WordPress Admin → Plugins → Activate** `TechJobs360 SEO & Schema Fix`

4. Clear all caches (LiteSpeed Cache / WP Rocket / browser)

5. Test:
   - Open site on phone — hamburger should open slide panel
   - Hover over "Browse Jobs" on desktop — dropdown should appear
   - View any job listing — check Google Rich Results Test for JobPosting schema
   - Check page source for `<meta name="description">` and `<meta property="og:title">`

---

### Option B: Manual (without plugin — CSS + JS only)

**CSS (WordPress Customizer):**
1. WordPress Admin → Appearance → Customize → Additional CSS
2. Delete all existing CSS
3. Paste entire contents of `TECHJOBS360-MASTER-FIX.css`
4. Click Publish

**JS (functions.php or plugin):**
1. Upload `techjobs360-menu-fix.js` to:
   `/wp-content/themes/YOUR-THEME/js/techjobs360-menu-fix.js`
2. Add to `functions.php`:
   ```php
   add_action('wp_enqueue_scripts', function() {
       wp_enqueue_script(
           'tj-menu-fix',
           get_template_directory_uri() . '/js/techjobs360-menu-fix.js',
           [], '1.0', true
       );
   });
   ```
3. OR use **Insert Headers and Footers** plugin and add:
   ```html
   <script src="/wp-content/themes/YOUR-THEME/js/techjobs360-menu-fix.js" defer></script>
   ```

**SEO/Schema (requires PHP):**
Add `techjobs360-seo-fix.php` as a mu-plugin:
```text
/wp-content/mu-plugins/techjobs360-seo-fix.php
```
(mu-plugins auto-activate without needing to go to Plugins screen)

---

## Verification Checklist

### After deploying, test these:

**Logo**
- [ ] Logo visible on all pages (desktop + mobile)
- [ ] Logo max-height 44px — not overflowing header
- [ ] Logo doesn't disappear on mobile

**Navigation — Desktop**
- [ ] All menu items visible horizontally in header
- [ ] "Browse Jobs" dropdown shows on hover
- [ ] "Jobs by Role" dropdown shows on hover
- [ ] Active page link is highlighted green
- [ ] "Internships" link goes to internship jobs (not cybersecurity)

**Navigation — Mobile**
- [ ] Hamburger icon visible in top-right of header
- [ ] Tapping hamburger opens side panel
- [ ] Panel slides in from right
- [ ] Close (✕) button closes panel
- [ ] Tapping outside/backdrop closes panel
- [ ] Escape key closes panel
- [ ] Sub-menu toggles (▾) expand nested items

**Typography — Mobile (test on 375px wide phone)**
- [ ] Job list titles: ~18px (readable, not giant)
- [ ] Single job page title: ~24px
- [ ] Body text: 16px
- [ ] No text touching screen edges (16px padding)

**Performance**
- [ ] No `* { transition: all }` in page CSS
- [ ] Lighthouse Performance score improves
- [ ] No render-blocking resources from @import

**SEO**
- [ ] View source → `<meta name="description">` present on job pages
- [ ] View source → `<meta property="og:title">` present
- [ ] [Google Rich Results Test](https://search.google.com/test/rich-results) → JobPosting schema detected on job pages

**Accessibility**
- [ ] Tab through page — focus outline always visible
- [ ] Screen reader announces menu open/close state
- [ ] WCAG contrast checker passes on all text

---

## Files Created

| File | Purpose |
|------|---------|
| `TECHJOBS360-MASTER-FIX.css` | Complete CSS overhaul — design tokens, layout, typography, cards, mobile |
| `techjobs360-menu-fix.js` | Mobile menu, dropdown touch support, broken link fix, keyboard nav |
| `techjobs360-seo-fix.php` | WordPress plugin — meta tags, OG, schema.org, CSS/JS enqueue, perf |
| `MASTER-FIX-DEPLOY-GUIDE.md` | This guide |
