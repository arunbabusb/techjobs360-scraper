<?php
/**
 * Plugin Name: TechJobs360 Readability Fix
 * Description: Forces readable text contrast in both light and dark mode (overrides Astra #808285).
 * Version: 1.0.0
 * Author: TechJobs360
 */
if ( ! defined( 'ABSPATH' ) ) exit;

add_action( 'wp_head', function () { ?>
<style id="tj360-readable">
/* ============ LIGHT MODE (default, white background) ============ */
body { background:#ffffff !important; color:#1e293b !important; }

/* Body / description text — beats Astra #808285 (which had no !important) */
p, li, dd, dt, td, th, blockquote,
.entry-content, .entry-content p, .entry-content li,
.job_description, .job_description p, .job_description li,
.single_job_listing, .single_job_listing p, .single_job_listing li {
    color:#1e293b !important;
}

/* Headings */
h1, h2, h3, h4, h5, h6,
.entry-title, .page-title, .ast-archive-title {
    color:#0f172a !important;
}

/* ============ DARK MODE ([data-theme="dark"]) ============ */
[data-theme="dark"] body { background:#0f172a !important; color:#e2e8f0 !important; }

[data-theme="dark"] #content,
[data-theme="dark"] .site-content,
[data-theme="dark"] .ast-container,
[data-theme="dark"] article,
[data-theme="dark"] .single_job_listing,
[data-theme="dark"] .entry-content,
[data-theme="dark"] .job_listing_area {
    background:#0f172a !important;
}

[data-theme="dark"] p,
[data-theme="dark"] li,
[data-theme="dark"] dd,
[data-theme="dark"] dt,
[data-theme="dark"] td,
[data-theme="dark"] th,
[data-theme="dark"] blockquote,
[data-theme="dark"] .entry-content,
[data-theme="dark"] .entry-content p,
[data-theme="dark"] .entry-content li,
[data-theme="dark"] .job_description,
[data-theme="dark"] .job_description p,
[data-theme="dark"] .job_description li {
    color:#e2e8f0 !important;
}

[data-theme="dark"] h1,
[data-theme="dark"] h2,
[data-theme="dark"] h3,
[data-theme="dark"] h4,
[data-theme="dark"] h5,
[data-theme="dark"] h6,
[data-theme="dark"] .entry-title,
[data-theme="dark"] .page-title {
    color:#f8fafc !important;
}

/* Header & footer in dark mode (so they don't stay white) */
[data-theme="dark"] .site-header,
[data-theme="dark"] #masthead,
[data-theme="dark"] .main-header-bar,
[data-theme="dark"] .ast-primary-header-bar { background:#1e293b !important; }
[data-theme="dark"] .site-header a,
[data-theme="dark"] .main-navigation a,
[data-theme="dark"] .main-header-bar a { color:#f1f5f9 !important; }
[data-theme="dark"] .site-footer,
[data-theme="dark"] #colophon,
[data-theme="dark"] .ast-small-footer { background:#0f172a !important; color:#94a3b8 !important; }
</style>
<?php }, 99999 );
