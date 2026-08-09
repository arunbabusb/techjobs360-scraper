#!/usr/bin/env python3
"""
Deploy CSS fixes to TechJobs360 WordPress site via REST API
Applies TECHJOBS360_ALIGNMENT_CONSOLIDATED_FIX.css to Additional CSS section
"""

import os
import sys
import json
import requests
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
log = logging.getLogger(__name__)

# Configuration from environment
WP_URL = (os.environ.get('WP_URL') or '').rstrip('/')
WP_USERNAME = os.environ.get('WP_USERNAME')
WP_APP_PASSWORD = os.environ.get('WP_APP_PASSWORD')

def validate_credentials():
    """Validate WordPress credentials are available"""
    if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD]):
        log.error("Missing WordPress credentials!")
        log.error("Required environment variables:")
        log.error("  WP_URL: %s", "✓" if WP_URL else "✗ MISSING")
        log.error("  WP_USERNAME: %s", "✓" if WP_USERNAME else "✗ MISSING")
        log.error("  WP_APP_PASSWORD: %s", "✓" if WP_APP_PASSWORD else "✗ MISSING")
        log.info("\nSet credentials with:")
        log.info("  export WP_URL='https://techjobs360.com'")
        log.info("  export WP_USERNAME='your-username'")
        log.info("  export WP_APP_PASSWORD='xxxx xxxx xxxx xxxx'")
        return False
    return True

def resolve_canonical_url():
    """Resolve canonical URL by following redirects"""
    global WP_URL
    try:
        log.info("Resolving canonical WordPress URL...")
        response = requests.head(
            WP_URL + '/wp-json/',
            timeout=10,
            allow_redirects=True,
            verify=True
        )
        canonical = response.url.split('/wp-json')[0].rstrip('/')
        if canonical != WP_URL:
            log.info("URL redirects: %s → %s", WP_URL, canonical)
            WP_URL = canonical
        return True
    except Exception as e:
        log.error("Failed to resolve URL: %s", e)
        return False

def get_custom_css_id():
    """Get or create the custom_css post ID"""
    auth = (WP_USERNAME, WP_APP_PASSWORD)
    headers = {'Content-Type': 'application/json'}

    try:
        log.info("Fetching custom CSS post...")
        response = requests.get(
            f'{WP_URL}/wp-json/wp/v2/custom_css',
            auth=auth,
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            posts = response.json()
            if isinstance(posts, list) and len(posts) > 0:
                css_post = posts[0]
                log.info("Found custom CSS post: ID %s", css_post['id'])
                return css_post['id']

        # Create new custom CSS post if it doesn't exist
        log.info("Creating new custom CSS post...")
        response = requests.post(
            f'{WP_URL}/wp-json/wp/v2/custom_css',
            auth=auth,
            headers=headers,
            json={'title': 'Alignment Fixes'},
            timeout=10
        )

        if response.status_code in [200, 201]:
            css_post = response.json()
            log.info("Created custom CSS post: ID %s", css_post['id'])
            return css_post['id']
        else:
            log.error("Failed to create custom CSS post: %s", response.text)
            return None

    except Exception as e:
        log.error("Error getting custom CSS post: %s", e)
        return None

def read_css_file():
    """Read CSS fix file"""
    css_file = Path(__file__).parent / 'TECHJOBS360_ALIGNMENT_CONSOLIDATED_FIX.css'

    if not css_file.exists():
        log.error("CSS file not found: %s", css_file)
        return None

    try:
        with open(css_file, 'r') as f:
            css_content = f.read()
        log.info("Read CSS file: %d bytes", len(css_content))
        return css_content
    except Exception as e:
        log.error("Failed to read CSS file: %s", e)
        return None

def deploy_css(css_id, css_content):
    """Deploy CSS to WordPress"""
    auth = (WP_USERNAME, WP_APP_PASSWORD)
    headers = {'Content-Type': 'application/json'}

    try:
        log.info("Deploying CSS to WordPress...")

        # Update the custom_css post with the new CSS
        payload = {
            'content': css_content,
            'status': 'publish'
        }

        response = requests.post(
            f'{WP_URL}/wp-json/wp/v2/custom_css/{css_id}',
            auth=auth,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code in [200, 201]:
            log.info("✓ CSS deployed successfully!")
            return True
        else:
            log.error("Deployment failed: %s", response.status_code)
            log.error("Response: %s", response.text)
            return False

    except Exception as e:
        log.error("Error deploying CSS: %s", e)
        return False

def verify_deployment():
    """Verify CSS was deployed by checking the site"""
    try:
        log.info("Verifying CSS deployment...")
        response = requests.get(
            f'{WP_URL}/',
            timeout=10
        )

        if response.status_code == 200:
            # Check if CSS is being served
            if 'TECHJOBS360' in response.text or 'alignment' in response.text or 'recent-jobs' in response.text:
                log.info("✓ CSS verification successful!")
                return True
            else:
                log.warning("CSS may not be applied (check manually)")
                return False
        else:
            log.error("Site returned status: %s", response.status_code)
            return False

    except Exception as e:
        log.error("Error verifying CSS: %s", e)
        return False

def main():
    """Main deployment flow"""
    log.info("=" * 70)
    log.info("TechJobs360 CSS Alignment Fixes - Deployment")
    log.info("=" * 70)

    # 1. Validate credentials
    if not validate_credentials():
        return 1

    # 2. Resolve canonical URL
    if not resolve_canonical_url():
        return 1

    log.info("Using WordPress URL: %s", WP_URL)

    # 3. Read CSS file
    css_content = read_css_file()
    if not css_content:
        return 1

    # 4. Get custom CSS post ID
    css_id = get_custom_css_id()
    if not css_id:
        return 1

    # 5. Deploy CSS
    if not deploy_css(css_id, css_content):
        return 1

    # 6. Verify deployment
    if not verify_deployment():
        log.warning("Please verify CSS deployment manually in WordPress Admin")

    log.info("=" * 70)
    log.info("Deployment complete!")
    log.info("=" * 70)
    log.info("\nNext steps:")
    log.info("1. Go to WordPress Admin → Appearance → Customize")
    log.info("2. Check 'Additional CSS' section for deployment")
    log.info("3. Hard refresh browser: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)")
    log.info("4. Test responsive design at: 320px, 480px, 768px, 1024px, 1400px")

    return 0

if __name__ == '__main__':
    sys.exit(main())
