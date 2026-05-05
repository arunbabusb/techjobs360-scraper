# TechJobs360 — Cleanup & Install Checklist

Goal: remove the bloated old files from your server, replace with the slim
new version, and bring mobile ads back.

## Step 1 — Remove the old stuff (one time)

### A. WordPress Admin → Plugins
- Find **"TechJobs360 SEO & Schema Fix"** → **Deactivate** → **Delete**

### B. WordPress Admin → Appearance → Customize → Additional CSS
- **Delete everything** in this box (it's now in the child theme)
- Click **Publish**

### C. cPanel → File Manager
- Go to `/wp-content/plugins/`
- Delete any old folder named `techjobs360-seo-fix` (if still there after step A)
- Go to `/wp-content/themes/techjobs360-child/` — back up `style.css` and `functions.php` somewhere just in case

### D. LiteSpeed Cache → Toolbox → Purge All

## Step 2 — Install the new slim version

Unzip `techjobs360-complete-fix.zip`. You'll see two folders.

### Plugin (small helper — JS + schema + lazy logos + menu link fix)
1. WordPress Admin → Plugins → Add New → Upload Plugin
2. Pick `techjobs360-seo-fix` folder zipped on its own
   *(or upload the unzipped folder via cPanel to `/wp-content/plugins/`)*
3. Activate **TechJobs360 Helper**

### Child theme (CSS lives here now)
1. cPanel → File Manager → `/wp-content/themes/techjobs360-child/`
2. Upload `style.css` and `functions.php` from the `techjobs360-child` folder
   (overwrite when prompted)
3. WordPress Admin → Appearance → Themes → confirm `techjobs360-child` is active

### Final purge
- LiteSpeed Cache → Purge All
- Hard-refresh browser (Ctrl+F5 / Cmd+Shift+R)

## What changed vs. before

| Removed | Why |
|---|---|
| `TECHJOBS360-MASTER-FIX.css` | Duplicate of child theme CSS — caused specificity wars |
| Plugin meta description / OG / Twitter Card / canonical hooks | Rank Math already does this — stop double-emitting |
| Broad `body > div[position:fixed]` pointer-events kill | Was blocking AdSense / Ezoic / cookie bars |
| Green border + green hover on header | 3-color clash (navy + blue + green) — now navy + blue accent only |

| Kept | Why |
|---|---|
| `JobPosting` schema | Rank Math's coverage of WP Job Manager fields is inconsistent |
| `WebSite` search-action schema | Adds search box in Google results |
| Menu-fix JS (mobile drawer + dropdown touch + broken link fix) | Neve's native one is buggy with your nav |
| Company-logo lazy loading | Cheap win, no LCP risk |
| Font preconnect | Prevents render block |

## Verify it worked

1. **Mobile ads** — open phone, scroll any job page, ad slots should fill
2. **Header colors** — navy bar with subtle bottom line, blue underline on
   hover/active (no green)
3. **Schema** — paste a job URL into https://search.google.com/test/rich-results
   → should detect 1× JobPosting (clean), no errors
4. **Speed** — Lighthouse mobile score should improve vs. before
   (one fewer CSS file, no broad pointer-events selector forcing repaints)
