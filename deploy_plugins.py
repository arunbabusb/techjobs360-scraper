#!/usr/bin/env python3
"""
Deploy TechJobs360 PHP plugins + CSS to the live WordPress site.

Handles:
  1. techjobs360-customer-features.php  (new plugin — install & activate)
  2. techjobs360-seo-enhancer.php       (update existing plugin to latest version)
  3. Additional CSS via apply_css.py logic (techjobs360-customer-ux.css)

Uses the same WP credentials as the scraper (WP_URL, WP_USERNAME, WP_APP_PASSWORD).
"""

import io
import os
import sys
import json
import zipfile
import logging
import pathlib
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("deploy_plugins")

WP_URL      = (os.environ.get("WP_URL") or "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PW   = os.environ.get("WP_APP_PASSWORD")

if not all([WP_URL, WP_USERNAME, WP_APP_PW]):
    log.error("WP_URL, WP_USERNAME and WP_APP_PASSWORD must all be set.")
    sys.exit(1)

AUTH    = (WP_USERNAME, WP_APP_PW)
HEADERS = {"Accept": "application/json"}
BASE    = pathlib.Path(__file__).parent

# Resolve canonical URL (follows redirects to avoid auth strip on cross-host redirect)
try:
    _probe = requests.head(WP_URL + "/wp-json/", timeout=10, allow_redirects=True)
    _canon = _probe.url.split("/wp-json")[0].rstrip("/")
    if _canon != WP_URL:
        log.info("Resolved WP_URL: %s -> %s", WP_URL, _canon)
        WP_URL = _canon
except Exception:
    pass


# ── helpers ──────────────────────────────────────────────────────────────────

def verify_auth() -> bool:
    r = requests.get(f"{WP_URL}/wp-json/wp/v2/users/me", auth=AUTH, timeout=15)
    if r.status_code == 200:
        log.info("Authenticated as: %s", r.json().get("name"))
        return True
    log.error("Auth failed (%s): %s", r.status_code, r.text[:300])
    return False


def list_installed_plugins() -> list:
    r = requests.get(f"{WP_URL}/wp-json/wp/v2/plugins", auth=AUTH,
                     headers=HEADERS, timeout=15)
    if r.status_code == 200:
        return r.json()
    log.warning("Could not list plugins (%s)", r.status_code)
    return []


def deactivate_and_delete(plugin_slug: str) -> None:
    """Deactivate then delete a plugin by its slug (e.g. 'folder/file')."""
    endpoint = f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_slug}"
    requests.post(endpoint, auth=AUTH,
                  json={"status": "inactive"}, headers=HEADERS, timeout=15)
    d = requests.delete(endpoint, auth=AUTH, headers=HEADERS, timeout=15)
    if d.status_code in (200, 204):
        log.info("Deleted plugin: %s", plugin_slug)
    else:
        log.warning("Delete returned %s for %s", d.status_code, plugin_slug)


def build_plugin_zip(php_filename: str, php_content: str) -> bytes:
    """
    Package a single PHP file into a WordPress-compatible plugin ZIP.
    WordPress expects:  plugin-folder/plugin-folder.php  inside the ZIP.
    """
    folder = php_filename.replace(".php", "")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{folder}/{php_filename}", php_content)
    return buf.getvalue()


def upload_and_activate(zip_bytes: bytes, zip_name: str, slug: str) -> bool:
    """Upload a plugin ZIP via WP REST API and activate it."""
    log.info("Uploading plugin: %s", zip_name)
    # Do NOT pass 'slug' — WordPress would treat it as a wp.org repo lookup and fail
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/plugins",
        auth=AUTH,
        files={"file": (zip_name, zip_bytes, "application/zip")},
        data={"status": "active"},
        timeout=60,
    )
    if r.status_code in (200, 201):
        plugin_path = r.json().get("plugin", slug)
        log.info("Plugin installed: %s", plugin_path)
        # Activate if not already active
        if r.json().get("status") != "active":
            ar = requests.post(
                f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_path}",
                auth=AUTH, json={"status": "active"}, headers=HEADERS, timeout=15,
            )
            log.info("Activation: %s", ar.status_code)
        return True
    log.error("Plugin upload failed (%s): %s", r.status_code, r.text[:400])
    return False


def ensure_plugin(php_filename: str, expected_version: str) -> bool:
    """
    Install or update a plugin from the local PHP file.
    - If not installed: upload and activate.
    - If installed at expected_version: ensure active, skip re-upload.
    - If installed at older version: delete and re-upload.
    """
    php_path = BASE / php_filename
    if not php_path.exists():
        log.error("PHP file not found: %s", php_path)
        return False

    php_content = php_path.read_text(encoding="utf-8")
    slug        = php_filename.replace(".php", "")  # e.g. techjobs360-customer-features
    zip_name    = f"{slug}.zip"
    zip_bytes   = build_plugin_zip(php_filename, php_content)

    installed = list_installed_plugins()
    for plugin in installed:
        plugin_path = plugin.get("plugin", "")  # e.g. "techjobs360-seo-enhancer/techjobs360-seo-enhancer"
        if slug in plugin_path:
            current_ver = plugin.get("version", "")
            if current_ver == expected_version:
                log.info("Plugin %s v%s already up-to-date.", slug, expected_version)
                if plugin.get("status") != "active":
                    requests.post(
                        f"{WP_URL}/wp-json/wp/v2/plugins/{plugin_path}",
                        auth=AUTH, json={"status": "active"},
                        headers=HEADERS, timeout=15,
                    )
                    log.info("Plugin activated: %s", slug)
                else:
                    log.info("Plugin already active: %s", slug)
                return True
            log.info("Upgrading %s: %s → %s", slug, current_ver, expected_version)
            deactivate_and_delete(plugin_path)
            break

    return upload_and_activate(zip_bytes, zip_name, slug)


def deploy_css() -> bool:
    """Deploy the customer UX CSS via WordPress Additional CSS REST endpoint."""
    css_path = BASE / "techjobs360-customer-ux.css"
    if not css_path.exists():
        log.warning("techjobs360-customer-ux.css not found, skipping CSS deploy.")
        return False

    css = css_path.read_text(encoding="utf-8")
    log.info("Deploying CSS (%d bytes)...", len(css))

    # Fetch active theme slug
    theme_slug = "style"
    try:
        tr = requests.get(f"{WP_URL}/wp-json/wp/v2/themes?status=active",
                          auth=AUTH, timeout=15)
        if tr.status_code == 200 and tr.json():
            theme_slug = tr.json()[0].get("stylesheet", "style")
    except Exception:
        pass
    log.info("Active theme: %s", theme_slug)

    # Try custom_css post type (WordPress Additional CSS)
    endpoint = f"{WP_URL}/wp-json/wp/v2/custom_css"
    probe = requests.get(endpoint, auth=AUTH, timeout=15)
    if probe.status_code != 404:
        search = requests.get(f"{endpoint}?slug={theme_slug}", auth=AUTH, timeout=15)
        existing_id = None
        if search.status_code == 200 and search.json():
            existing_id = search.json()[0].get("id")

        payload = {
            "title": f"TechJobs360 Customer UX ({theme_slug})",
            "content": css,
            "status": "publish",
            "slug": theme_slug,
        }
        h = {"Content-Type": "application/json", "Accept": "application/json"}
        if existing_id:
            r = requests.post(f"{endpoint}/{existing_id}", auth=AUTH, json=payload,
                               headers=h, timeout=30)
            action = "Updated"
        else:
            r = requests.post(endpoint, auth=AUTH, json=payload,
                               headers=h, timeout=30)
            action = "Created"

        if r.status_code in (200, 201):
            log.info("%s Additional CSS successfully.", action)
            return True
        log.warning("Additional CSS %s failed (%s): %s", action, r.status_code, r.text[:300])

    # Fallback: inject via a lightweight CSS plugin
    log.info("Falling back to CSS injection plugin...")
    php = f"""<?php
/**
 * Plugin Name: TechJobs360 Customer UX CSS
 * Description: Injects customer UX stylesheet overrides.
 * Version: 1.0.0
 */
if (!defined('ABSPATH')) exit;
add_action('wp_head', function() {{
    echo '<style id="tj360-customer-ux">' . {json.dumps(css)} . '</style>';
}}, 99);
"""
    zip_bytes = build_plugin_zip("techjobs360-customer-ux-css.php", php)

    installed = list_installed_plugins()
    for plugin in installed:
        if "techjobs360-customer-ux-css" in plugin.get("plugin", ""):
            if plugin.get("version") == "1.0.0":
                log.info("CSS plugin already at v1.0.0; ensuring active.")
                if plugin.get("status") != "active":
                    requests.post(
                        f"{WP_URL}/wp-json/wp/v2/plugins/{plugin['plugin']}",
                        auth=AUTH, json={"status": "active"}, timeout=15,
                    )
                return True
            deactivate_and_delete(plugin["plugin"])
            break

    return upload_and_activate(zip_bytes, "techjobs360-customer-ux-css.zip",
                                "techjobs360-customer-ux-css")


def main() -> None:
    log.info("=== TechJobs360 Live Deployment ===")
    log.info("Target: %s", WP_URL)

    if not verify_auth():
        sys.exit(1)

    results = {}

    # 1. Deploy CSS
    log.info("--- Step 1/3: Customer UX CSS ---")
    results["css"] = deploy_css()

    # 2. Deploy new customer features plugin
    log.info("--- Step 2/3: Customer Features Plugin ---")
    results["features"] = ensure_plugin(
        "techjobs360-customer-features.php",
        expected_version="1.0.0",
    )

    # 3. Update SEO enhancer plugin
    log.info("--- Step 3/3: SEO Enhancer Plugin (update) ---")
    results["seo"] = ensure_plugin(
        "techjobs360-seo-enhancer.php",
        expected_version="2.2.0",
    )

    log.info("=== Deployment Summary ===")
    for name, ok in results.items():
        status = "✓ OK" if ok else "✗ FAILED"
        log.info("  %-30s %s", name, status)

    if not all(results.values()):
        log.error("Some deployments failed — check logs above.")
        sys.exit(1)

    log.info("All deployments completed successfully.")


if __name__ == "__main__":
    main()
