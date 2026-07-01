#!/usr/bin/env python3
"""
Apply TechJobs360 CSS to WordPress via REST API.
Uses the same WP credentials as the scraper (WP_URL, WP_USERNAME, WP_APP_PASSWORD).

WordPress stores Additional CSS as a 'custom_css' post type.
This script creates or updates that post so the styles are live immediately.
"""

import os
import sys
import json
import requests
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("apply_css")

WP_URL = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

# Resolve canonical URL by following redirects (no auth on probe).
# Prevents 403 when WP_URL is non-www and site redirects to www —
# requests strips the Authorization header on cross-host redirects.
try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canonical = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canonical != WP_URL:
        log.info("WP_URL resolved: %s -> %s", WP_URL, _canonical)
        WP_URL = _canonical
except Exception:
    pass  # keep original WP_URL if probe fails

AUTH = (WP_USERNAME, WP_APP_PASSWORD)
HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}

# ---------------------------------------------------------------------------
# CSS to apply
# ---------------------------------------------------------------------------
CSS = """
/* ====================================================
   TechJobs360 – Job listing card styles
   Applied automatically via apply_css.py
   ==================================================== */

/* --- Job meta header (company + location + region) --- */
.tjobs-job-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem 1.25rem;
    margin: 0 0 1.25rem;
    padding: 1rem 1.25rem;
    background: #f8faff;
    border-left: 4px solid #1a73e8;
    border-radius: 4px;
}
.tjobs-company-name {
    font-size: 1.05rem;
    font-weight: 700;
    color: #1a1a2e;
}
.tjobs-location {
    font-size: 0.9rem;
    color: #555;
}
.tjobs-location::before { content: "📍 "; }
.tjobs-region-badge {
    background: #e8f0fe;
    color: #1a73e8;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

/* --- Skill tags --- */
.tjobs-skills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 0 0 1.5rem;
}
.tjobs-skill {
    background: #e8f5e9;
    color: #2e7d32;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.02em;
}

/* --- Job description body --- */
.tjobs-description {
    line-height: 1.8;
    color: #333;
    font-size: 0.97rem;
    margin: 1.25rem 0 2rem;
}
.tjobs-description ul,
.tjobs-description ol {
    padding-left: 1.4rem;
    margin: 0.75rem 0;
}
.tjobs-description li { margin: 0.3rem 0; }

/* --- Apply CTA button --- */
.tjobs-apply-cta {
    margin: 2rem 0 1rem;
    text-align: left;
}
.tjobs-apply-btn {
    display: inline-block;
    background: #1a73e8;
    color: #fff !important;
    padding: 13px 32px;
    border-radius: 6px;
    text-decoration: none !important;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    transition: background 0.2s ease, transform 0.1s ease;
    box-shadow: 0 2px 8px rgba(26,115,232,0.25);
}
.tjobs-apply-btn:hover {
    background: #1558b0;
    transform: translateY(-1px);
}
.tjobs-apply-btn:active { transform: translateY(0); }

/* --- Mobile tweaks --- */
@media (max-width: 600px) {
    .tjobs-job-meta { flex-direction: column; align-items: flex-start; gap: 0.4rem; }
    .tjobs-apply-btn { display: block; text-align: center; }
}

/* --- AD REVENUE RECOVERY -------------------------------------
   Overrides the legacy tj360-ad-control rules that clipped mobile
   ads to 100px and hid in-feed ads. Clipped/hidden ads tank
   viewability, which tanks CPMs for the whole site.
   (Also shipped in techjobs360-ad-revenue-fix.php — keeping it here
   too in case only one deployment path succeeds.) */
@media (max-width: 768px) {
    .adsbygoogle,
    ins.adsbygoogle,
    .ad-container,
    [id*="ad-"] {
        max-height: none !important;
        overflow: visible !important;
    }
}
.tj-jobs-list .adsbygoogle:nth-child(n+2) {
    display: block !important;
}
ins.adsbygoogle {
    overflow: visible !important;
}
ins.adsbygoogle[data-ad-status="unfilled"] {
    display: none !important;
}

/* --- DARK MODE CONTRAST + POLISH ------------------------------
   The job-card timestamps, type/remote/salary/featured badges and the
   "Apply" link were all picked for LIGHT backgrounds. Against the live
   [data-theme="dark"] tokens (--tj-bg-card:#1e293b, --tj-bg:#0f172a)
   the previous dark swaps were readable but muddy: indigo text on an
   indigo fill, sitting on a blue-slate page, read as a flat
   blue-on-blue smudge with no crisp edge.

   This pass keeps the brand hues but makes the pills POP and clears
   WCAG AA: a soft hue-tinted fill, a 1px same-hue ring drawn with an
   INSET box-shadow (crisp edge with ZERO layout shift vs. a real
   border), and a brighter -200/-300 label that lifts out of the
   page's blue cast. Listing cards gain a faint ring + dark-tuned
   shadow so each one reads as a defined surface, with an indigo glow
   on hover. All unscoped (no @media) so desktop and mobile match.
   Light mode is untouched. */
[data-theme="dark"] {
    --tj-text-muted: #a3b1c6;   /* was #64748b — lifted for AA on dark cards */
    --tj-primary-text: #a5b4fc; /* indigo-300: brighter link/accent that
                                   separates from the blue-slate background */
}
[data-theme="dark"] .tj-job-card__apply-btn,
[data-theme="dark"] .tj-job-card__title:hover {
    color: var(--tj-primary-text);
}

/* Listing cards: lift off the background as defined surfaces, with a
   subtle indigo ring glow on hover. Box-shadow only — no transform —
   so in-feed ad slots never shift. */
[data-theme="dark"] .tj-job-card {
    box-shadow: inset 0 0 0 1px rgba(148, 163, 184, 0.10),
                0 2px 14px rgba(0, 0, 0, 0.35);
    transition: box-shadow 0.18s ease;
}
[data-theme="dark"] .tj-job-card:hover {
    box-shadow: inset 0 0 0 1px rgba(129, 140, 248, 0.45),
                0 8px 24px rgba(0, 0, 0, 0.5);
}

/* Status pills: crisp tinted chips — soft fill, inset hue ring, bright label. */
[data-theme="dark"] .tj-badge--type {
    background: rgba(99, 102, 241, 0.16);
    box-shadow: inset 0 0 0 1px rgba(129, 140, 248, 0.45);
    color: #c7d2fe;            /* indigo-200 */
}
[data-theme="dark"] .tj-badge--remote {
    background: rgba(16, 185, 129, 0.16);
    box-shadow: inset 0 0 0 1px rgba(52, 211, 153, 0.45);
    color: #6ee7b7;            /* emerald-300 */
}
[data-theme="dark"] .tj-badge--salary {
    background: rgba(245, 158, 11, 0.16);
    box-shadow: inset 0 0 0 1px rgba(251, 191, 36, 0.45);
    color: #fcd34d;            /* amber-300 */
}
[data-theme="dark"] .tj-badge--featured {
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.22), rgba(234, 88, 12, 0.22));
    box-shadow: inset 0 0 0 1px rgba(251, 146, 60, 0.5);
    color: #fdba74;            /* orange-300 */
}

/* --- COMPANY LOGO ALIGNMENT SAFETY-NET ------------------------
   WP Job Manager prints <img class="company_logo" src> with an EMPTY
   src whenever a job has no _company_logo set. An empty <img> renders
   as a broken-image box that knocks the company name/header out of
   alignment on EVERY scraped job (single page + listing cards).

   Two-part fix:
   1. Hide company-logo images that have no real source, so the broken
      box disappears and the header row stays clean.
   2. Force the company header to a centred flex row, and constrain real
      logos (those WITH a src) to a fixed, object-fit box so they line up
      with the title instead of overflowing.
   New jobs get a real _company_logo from the scraper; this keeps every
   existing job aligned in the meantime. */
.single_job_listing .company .company_logo:not([src]),
.single_job_listing .company .company_logo[src=""],
.job_listing img.company_logo:not([src]),
.job_listing img.company_logo[src=""],
ul.job_listings li.job_listing img.company_logo:not([src]),
ul.job_listings li.job_listing img.company_logo[src=""] {
    display: none !important;
}
.single_job_listing .company {
    display: flex !important;
    align-items: center !important;
    gap: 14px !important;
}
.single_job_listing .company .company_logo[src]:not([src=""]) {
    width: 54px !important;
    height: 54px !important;
    object-fit: contain !important;
    flex: 0 0 auto !important;
    border-radius: 12px !important;
}
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_active_theme() -> str:
    """Return the stylesheet slug of the currently active theme."""
    url = f"{WP_URL}/wp-json/wp/v2/themes?status=active"
    try:
        r = requests.get(url, auth=AUTH, timeout=15)
        if r.status_code == 200:
            themes = r.json()
            if themes:
                return themes[0].get("stylesheet", "")
    except Exception as e:
        log.warning("Could not fetch active theme: %s", e)
    return ""


def apply_via_custom_css_post(stylesheet: str) -> bool:
    """
    WordPress stores Additional CSS as a post_type='custom_css' post
    whose post_name matches the active theme's stylesheet slug.
    We create or update it via the REST API.
    """
    endpoint = f"{WP_URL}/wp-json/wp/v2/custom_css"

    # Check if endpoint is available
    probe = requests.get(endpoint, auth=AUTH, timeout=15)
    if probe.status_code == 404:
        log.info("custom_css REST endpoint not available (404).")
        return False

    # Check for existing custom CSS post for this theme
    search = requests.get(f"{endpoint}?slug={stylesheet}", auth=AUTH, timeout=15)
    existing_id = None
    if search.status_code == 200:
        results = search.json()
        if results:
            existing_id = results[0].get("id")

    payload = {
        "title": f"TechJobs360 Styles ({stylesheet})",
        "content": CSS,
        "status": "publish",
        "slug": stylesheet,
    }

    if existing_id:
        r = requests.post(f"{endpoint}/{existing_id}", auth=AUTH, json=payload,
                          headers=HEADERS, timeout=20)
        action = "Updated"
    else:
        r = requests.post(endpoint, auth=AUTH, json=payload,
                          headers=HEADERS, timeout=20)
        action = "Created"

    if r.status_code in (200, 201):
        log.info("%s custom_css post successfully.", action)
        return True
    else:
        log.warning("custom_css post %s failed (%s): %s", action, r.status_code, r.text[:300])
        return False


def apply_via_global_styles() -> bool:
    """
    WordPress 5.9+ block themes use global styles.
    Try to append CSS there as a fallback.
    """
    endpoint = f"{WP_URL}/wp-json/wp/v2/global-styles"
    probe = requests.get(endpoint, auth=AUTH, timeout=15)
    if probe.status_code == 404:
        return False

    data = probe.json()
    if not isinstance(data, list) or not data:
        return False

    style_id = data[0].get("id")
    if not style_id:
        return False

    existing_css = (data[0].get("styles") or {}).get("css", "")
    marker = "/* TechJobs360 styles */"
    if marker in existing_css:
        new_css = existing_css
        log.info("CSS marker already present in global styles; skipping duplicate.")
    else:
        new_css = existing_css + f"\n{marker}\n{CSS}"

    payload = {"styles": {"css": new_css}}
    r = requests.post(f"{endpoint}/{style_id}", auth=AUTH, json=payload,
                      headers=HEADERS, timeout=20)
    if r.status_code in (200, 201):
        log.info("Global styles updated successfully.")
        return True
    log.warning("Global styles update failed (%s).", r.status_code)
    return False


def apply_via_snippet_plugin() -> bool:
    """
    Create a WordPress plugin via the Plugin REST API (WP 5.5+) that:
    1. Injects the tjobs-* CSS into every page
    2. Appends a visible "Apply for this Position" button to EVERY job listing
       (existing and future) by reading the _application meta field.
    This fixes the missing Apply button on all 3,600+ existing job pages.
    """
    import io, zipfile

    php = f"""<?php
/**
 * Plugin Name: TechJobs360 Styles & Apply Button
 * Description: CSS and Apply button for all TechJobs360 job listings.
 * Version: 1.1
 */
if ( ! defined( 'ABSPATH' ) ) exit;

/* ── 1. Inject CSS ── */
add_action( 'wp_head', function() {{
    echo '<style id="tjobs360-styles">' . {json.dumps(CSS)} . '</style>';
}}, 20 );

/* ── 2. Apply button on every job listing (existing + future) ── */
add_filter( 'the_content', function( $content ) {{
    // Only on singular job pages
    if ( ! is_singular( array( 'job_listing', 'post' ) ) ) {{
        return $content;
    }}

    global $post;
    if ( ! $post ) return $content;

    // Don't inject twice
    if ( strpos( $content, 'tjobs-apply-cta' ) !== false ) {{
        return $content;
    }}

    // Get apply URL from WP Job Manager meta, then fallback to scraper meta
    $apply_url = get_post_meta( $post->ID, '_application', true );
    if ( ! $apply_url ) {{
        $apply_url = get_post_meta( $post->ID, 'apply_url', true );
    }}

    // Last resort: try to extract from content itself
    if ( ! $apply_url ) {{
        if ( preg_match( '/<a[^>]+href=["\\\']([^"\\\']+)["\\\'][^>]*>\\s*Apply/i', $content, $m ) ) {{
            $apply_url = $m[1];
        }}
    }}

    if ( ! $apply_url ) return $content;

    $safe_url = esc_url( $apply_url );
    $button = '<div class="tjobs-apply-cta">'
        . '<a href="' . $safe_url . '" target="_blank" rel="noopener nofollow" class="tjobs-apply-btn">'
        . 'Apply for this Position'
        . '</a></div>';

    return $content . $button;
}}, 20 );
"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("techjobs360-styles/techjobs360-styles.php", php)
    buf.seek(0)

    # Check if plugin already installed; delete old version so we can re-upload with Apply button
    list_r = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH, timeout=15)
    if list_r.status_code == 200:
        for plugin in list_r.json():
            if "techjobs360-styles" in plugin.get("plugin", ""):
                slug = plugin["plugin"]
                old_ver = plugin.get("version", "")
                if old_ver == "1.1":
                    log.info("Plugin v1.1 already installed.")
                    if plugin.get("status") != "active":
                        requests.post(f"{WP_URL}/wp-json/wp/v2/plugins/{slug}",
                                      auth=AUTH, json={"status": "active"},
                                      headers=HEADERS, timeout=15)
                        log.info("Plugin activated.")
                    return True
                # Old version — deactivate and delete so we can replace it
                log.info("Old plugin version %s found, replacing with v1.1...", old_ver)
                requests.post(f"{WP_URL}/wp-json/wp/v2/plugins/{slug}",
                              auth=AUTH, json={"status": "inactive"},
                              headers=HEADERS, timeout=15)
                requests.delete(f"{WP_URL}/wp-json/wp/v2/plugins/{slug}",
                                auth=AUTH, timeout=15)
                break

    # No "slug" field: WP core's Plugins REST controller treats a present
    # "slug" as an install-from-WordPress.org request (plugins_api()) and
    # ignores the uploaded file, which 404s ("Plugin not found") for a slug
    # that isn't a published .org plugin. Sending just the file lets WP
    # derive the slug from the zip's own folder name, like a manual upload.
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/plugins",
        auth=AUTH,
        files={"file": ("techjobs360-styles.zip", buf.read(), "application/zip")},
        data={"status": "active"},
        timeout=30,
    )
    if r.status_code in (200, 201):
        log.info("Plugin installed and activated.")
        return True
    log.warning("Plugin install failed (%s): %s", r.status_code, r.text[:300])
    return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    log.info("Connecting to WordPress: %s", WP_URL)
    log.info("Using username: %s", WP_USERNAME)

    # Verify auth — show detailed error to help diagnose credential issues
    me = requests.get(f"{WP_URL}/wp-json/wp/v2/users/me", auth=AUTH, timeout=15)
    if me.status_code != 200:
        log.error("WordPress auth failed (%s).", me.status_code)
        log.error("Response body: %s", me.text[:500])
        log.error("---")
        log.error("HINT: WP_USERNAME must be your WordPress LOGIN name")
        log.error("(the username you type when logging into wp-admin).")
        log.error("It is NOT the Application Password name or display name.")
        log.error("Check: %s/wp-admin → Users → Your Profile → Username field", WP_URL)
        # Try to probe what's available
        probe = requests.get(f"{WP_URL}/wp-json/wp/v2/users", timeout=15)
        if probe.status_code == 200:
            users = probe.json()
            slugs = [u.get("slug") for u in users if u.get("slug")]
            log.error("Public user slugs found on site: %s", slugs)
            log.error("Try setting WP_USERNAME to one of these slugs.")
        sys.exit(1)
    log.info("Authenticated as: %s (login OK)", me.json().get("name"))

    stylesheet = get_active_theme()
    log.info("Active theme stylesheet slug: %s", stylesheet or "(unknown)")

    if apply_via_custom_css_post(stylesheet or "style"):
        log.info("CSS applied successfully via Additional CSS.")
        return

    if apply_via_global_styles():
        log.info("CSS applied successfully via Global Styles.")
        return

    if apply_via_snippet_plugin():
        log.info("CSS applied successfully via plugin.")
        return

    # All global injection methods unavailable for this WordPress/theme setup.
    # job_scraper.py embeds inline CSS in every new job post's content, so
    # job listing pages always have styling without needing a global stylesheet.
    log.warning(
        "No global CSS injection method available for this WordPress setup "
        "(theme: %s). This is OK — job_scraper.py inlines the CSS in every "
        "job post, so all new job pages are styled correctly.",
        stylesheet or "unknown",
    )
    log.info(
        "If you want global CSS (affects old posts too), paste the CSS block "
        "from this script into: WP Admin → Appearance → Customize → Additional CSS"
    )
    # Exit 0: not a fatal error — the scraper handles CSS inline
    return


if __name__ == "__main__":
    main()
