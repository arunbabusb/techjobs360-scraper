# TechJobs360 Industrial Pro Suite — WordPress Plugin

Source of truth for the `techjobs360-pro-industrial` WordPress plugin that powers the
techjobs360.com front-end portal (job search/filter, slide-over drawer, salary
calculator, ATS resume builder, and Google AdSense placements).

## Folder layout

```
techjobs360-pro-industrial/
├── techjobs360-pro-industrial.php   # plugin bootstrap: SEO/schema, enqueues, shortcodes, homepage override
├── templates/portal-template.php    # full portal page (calls wp_head/wp_footer; AdSense loader in <head>)
├── css/                             # design-system.css → components.css → responsive.css
└── js/
    ├── app.js                       # boot + light-theme lock
    ├── data/                        # jobs-data.js, mnc-drives-data.js
    └── modules/                     # search-filter.js (in-feed AdSense), drawer, salary, resume, tracker, theme
```

## Fix recorded here

A previously distributed zip had a **doubled directory structure** (`js/js/...`,
`css/css/...`). The edited `search-filter.js` (with the in-feed AdSense unit rendered on
every 3rd job card) landed in the extra-nested `js/js/modules/` path, while the plugin
enqueues `js/modules/search-filter.js`. WordPress therefore kept loading the stale copy
and the modification never appeared. This tree has the single, correct layout with the
modified `search-filter.js` in the path the plugin actually loads.

## AdSense

- Publisher ID `ca-pub-8459363476525914` is set on the Auto-ads loader (`portal-template.php`
  `<head>`) and on all manual `<ins>` units.
- **Auto ads**: enable in AdSense → Ads → By site for techjobs360.com. No slot IDs needed.
- **Manual units** (sidebar / in-drawer / in-feed) still carry placeholder `data-ad-slot`
  values and only fill once real ad units are created:
  - `tjads_slot_display` and `tjads_slot_article` are read from WP options (set without
    re-packaging).
  - The in-feed slot + `data-ad-layout-key` are in `js/modules/search-filter.js`.

## Build / install

Zip the inner folder so the archive root is `techjobs360-pro-industrial/`:

```
cd wordpress-plugin && zip -r techjobs360-pro-industrial.zip techjobs360-pro-industrial
```

Then in WordPress: Plugins → Add New → Upload Plugin → activate.
