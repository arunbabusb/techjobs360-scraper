<?php
/**
 * Plugin Name: TechJobs360 Display Fix
 * Description: Fixes dark mode for Astra elements, heading colours, and loads Inter font.
 * Version: 1.1.0
 * Author: TechJobs360
 */
if ( ! defined( 'ABSPATH' ) ) exit;

/* Load Inter font via @import (survives caching/optimization plugins) */
add_action( 'wp_head', function() { ?>
<style id="tj360-display-fix">
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── LIGHT MODE: Fix Astra's washed-out #808285 text ────────────────── */
body {
    background: #ffffff !important;
    color: #1e293b !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}
h1, h2, h3, h4, h5, h6,
.entry-title, .page-title, .site-title,
.ast-archive-title {
    color: #0f172a !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}
p, li, td, th, label, span:not([class*="icon"]) { color: #334155; }
a { color: #4f46e5 !important; }
a:hover { color: #3730a3 !important; }

.site-header, .main-header-bar, .ast-primary-header-bar,
.ast-above-header-bar, .ast-below-header-bar, #masthead {
    background: #ffffff !important;
}
.site-header a, .main-header-bar a, .main-navigation a,
.ast-primary-header-bar a {
    color: #0f172a !important;
}
.site-footer, #colophon, .ast-small-footer, .ast-footer-widget-area {
    background: #1e293b !important;
    color: #94a3b8 !important;
}
.site-footer a, .ast-small-footer a { color: #a5b4fc !important; }

/* ── DARK MODE: Full Astra coverage ────────────────────────────────── */
[data-theme="dark"] body,
[data-theme="dark"] .site {
    background: #0f172a !important;
    color: #f1f5f9 !important;
}
[data-theme="dark"] h1,
[data-theme="dark"] h2,
[data-theme="dark"] h3,
[data-theme="dark"] h4,
[data-theme="dark"] h5,
[data-theme="dark"] h6,
[data-theme="dark"] .entry-title,
[data-theme="dark"] .page-title,
[data-theme="dark"] .site-title,
[data-theme="dark"] .ast-archive-title {
    color: #f8fafc !important;
}
[data-theme="dark"] p,
[data-theme="dark"] li,
[data-theme="dark"] td,
[data-theme="dark"] th,
[data-theme="dark"] label {
    color: #e2e8f0 !important;
}
[data-theme="dark"] a { color: #818cf8 !important; }
[data-theme="dark"] a:hover { color: #a5b4fc !important; }

[data-theme="dark"] .site-header,
[data-theme="dark"] #masthead,
[data-theme="dark"] .main-header-bar,
[data-theme="dark"] .ast-primary-header-bar,
[data-theme="dark"] .ast-above-header-bar,
[data-theme="dark"] .ast-below-header-bar {
    background: #1e293b !important;
    border-color: #334155 !important;
}
[data-theme="dark"] .site-header a,
[data-theme="dark"] .main-header-bar a,
[data-theme="dark"] .main-navigation a,
[data-theme="dark"] .ast-primary-header-bar a,
[data-theme="dark"] .site-title a { color: #f1f5f9 !important; }

[data-theme="dark"] .ast-mobile-header-content,
[data-theme="dark"] .ast-mobile-popup-content,
[data-theme="dark"] #ast-hfb-mobile-header {
    background: #1e293b !important;
    color: #f1f5f9 !important;
}
[data-theme="dark"] .ast-mobile-popup-content a,
[data-theme="dark"] .ast-mobile-header-content a { color: #f1f5f9 !important; }
[data-theme="dark"] .menu-toggle, [data-theme="dark"] .ast-menu-toggle {
    color: #f1f5f9 !important;
    border-color: #334155 !important;
}

[data-theme="dark"] #content,
[data-theme="dark"] .site-content,
[data-theme="dark"] .content-area,
[data-theme="dark"] .ast-container { background: #0f172a !important; }

[data-theme="dark"] .entry-content,
[data-theme="dark"] .job_description,
[data-theme="dark"] .job_description p,
[data-theme="dark"] .job_description li { color: #e2e8f0 !important; }

[data-theme="dark"] .site-footer,
[data-theme="dark"] #colophon,
[data-theme="dark"] .ast-footer-widget-area,
[data-theme="dark"] .ast-small-footer { background: #0f172a !important; color: #94a3b8 !important; border-color: #1e293b !important; }
[data-theme="dark"] .site-footer a, [data-theme="dark"] .ast-small-footer a { color: #818cf8 !important; }

[data-theme="dark"] .widget-area, [data-theme="dark"] .widget, [data-theme="dark"] aside { background: #1e293b !important; color: #f1f5f9 !important; }
[data-theme="dark"] .widget-title { color: #f8fafc !important; }

[data-theme="dark"] input:not([type="submit"]):not([type="button"]):not([type="checkbox"]):not([type="radio"]),
[data-theme="dark"] textarea,
[data-theme="dark"] select { background: #1e293b !important; color: #f1f5f9 !important; border-color: #334155 !important; }

[data-theme="dark"] li.job_listing, [data-theme="dark"] .job_listing { background: #1e293b !important; border-color: #334155 !important; }
[data-theme="dark"] .job_listing a, [data-theme="dark"] .job_listing .position h3 a { color: #f1f5f9 !important; }
[data-theme="dark"] .job_listing .company strong, [data-theme="dark"] .job_listing .location { color: #94a3b8 !important; }
[data-theme="dark"] .single_job_listing { background: #1e293b !important; color: #f1f5f9 !important; }

[data-theme="dark"] table, [data-theme="dark"] th, [data-theme="dark"] td { background: #1e293b !important; color: #f1f5f9 !important; border-color: #334155 !important; }

[data-theme="dark"] .main-header-menu .sub-menu { background: #1e293b !important; }
[data-theme="dark"] .main-header-menu .sub-menu a { color: #f1f5f9 !important; }
</style>
<?php }, 99 );
