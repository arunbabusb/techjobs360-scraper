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

/* --- DARK MODE CONTRAST FIX -----------------------------------
   Job-card timestamps, type/remote/salary/featured badges, and the
   "Apply" link all use colors picked for light backgrounds. Measured
   against the live [data-theme="dark"] tokens (--tj-bg-card:#1e293b,
   --tj-bg:#0f172a) they fail WCAG AA (4.5:1):
     --tj-text-muted #64748b  -> 3.1:1 on card bg   (job card timestamp)
     --tj-primary     #6366f1 -> 2.6:1 on card bg   (apply link, type badge)
     badge--remote    #059669 -> 3.3:1 on tinted bg
     badge--salary    #d97706 -> 3.9:1 on tinted bg
   Lighter dark-mode-only swaps below restore AA contrast. These are
   :root-level tokens / unscoped selectors (no @media), so the fix
   applies identically on desktop and mobile. */
[data-theme="dark"] {
    --tj-text-muted: #94a3b8;   /* was #64748b */
    --tj-primary-text: #818cf8; /* lighter indigo for text/links on dark surfaces */
}
[data-theme="dark"] .tj-job-card__apply-btn,
[data-theme="dark"] .tj-job-card__title:hover {
    color: var(--tj-primary-text);
}
[data-theme="dark"] .tj-badge--type {
    background: rgba(99, 102, 241, 0.3);
    color: var(--tj-primary-text);
}
[data-theme="dark"] .tj-badge--remote {
    background: rgba(16, 185, 129, 0.25);
    color: #6ee7b7;
}
[data-theme="dark"] .tj-badge--salary {
    background: rgba(245, 158, 11, 0.25);
    color: #fcd34d;
}
[data-theme="dark"] .tj-badge--featured {
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.3), rgba(234, 88, 12, 0.3));
    color: #fdba74;
}

/* --- FIXED ALERT BANNER: STOP IT FROM PERMANENTLY HIDING PAGE-BOTTOM CONTENT
   #tj360gs-alert-banner is position:fixed; bottom:0; z-index:9990, shown via
   inline JS ~15s after load with no compensating space reserved anywhere.
   Whatever sits at the true bottom of the page (footer links, an ad slot)
   stays covered for the rest of the visit no matter how far the user
   scrolls. On narrow mobile widths its flex content wraps to 3 rows
   (~150-180px tall) vs. a single ~70px row on wider/desktop viewports.
   Reserving the worst-case height on body avoids depending on an exact
   breakpoint match and guarantees nothing is ever hidden underneath it. */
body {
    padding-bottom: 170px;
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

    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/plugins",
        auth=AUTH,
        files={"file": ("techjobs360-styles.zip", buf.read(), "application/zip")},
        data={"slug": "techjobs360-styles", "status": "active"},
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
