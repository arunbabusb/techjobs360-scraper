import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Injecting Typography Upgrade Snippet...")

php_code = """
add_action('wp_head', function() {
    echo '<style id="tj360-industry-typography">
        /* Global Font Stack */
        body, h1, h2, h3, h4, h5, h6, p, span, a, div {
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen-Sans, Ubuntu, Cantarell, "Helvetica Neue", sans-serif !important;
        }

        /* Body & Standard Text - Muted Slate for extreme readability */
        body, p, .ast-builder-html-element, .entry-content {
            color: #334155 !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
        }

        /* Headings - High Contrast, Slate 900, Extra Bold */
        h1, h2, h3, h4, h5, h6,
        .site-title, .ast-archive-description .ast-archive-title,
        .widget-title {
            color: #0f172a !important;
            font-weight: 800 !important;
            letter-spacing: -0.02em !important;
        }

        /* Job Titles - Bold and Clickable */
        .entry-title, .entry-title a, .job_listing-title, .job_listing-title a {
            color: #0f172a !important;
            font-weight: 700 !important;
            letter-spacing: -0.01em !important;
            transition: color 0.2s ease !important;
        }
        .entry-title a:hover, .job_listing-title a:hover {
            color: #2563eb !important; /* Modern crisp blue on hover */
        }

        /* Company Names - Medium Weight, Slate 600 */
        .job_listing-company, .company, .employer-name, .ast-author-meta {
            color: #475569 !important;
            font-weight: 600 !important;
        }

        /* Metadata (Dates, Location, Tags) - Lighter Slate 500 */
        .job_listing-location, .job_listing-date, .entry-meta, .entry-meta *, .tax-links, .cat-links a {
            color: #64748b !important;
            font-weight: 500 !important;
            font-size: 0.95em !important;
        }
        
        /* Category Sidebar active items */
        .widget_categories li {
            font-weight: 500 !important;
            color: #334155 !important;
        }
        .widget_categories li a {
            color: #334155 !important;
            font-weight: 600 !important;
        }
        .widget_categories li a:hover {
            color: #2563eb !important;
        }

        /* Buttons & Calls to Action */
        .ast-button, button, .button, .wp-block-button__link {
            font-weight: 700 !important;
            letter-spacing: 0.02em !important;
        }
    </style>';
}, 100);
"""

payload = {
    "name": "TJ360 Industry Typography Fix",
    "desc": "Injects premium industry-standard font weights and slate color palettes for maximum contrast and readability.",
    "code": php_code,
    "active": True,
    "scope": "global"
}

res = requests.post(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=headers, auth=auth, json=payload)
if res.status_code == 201:
    print(f"Success! Snippet ID: {res.json().get('id')}")
else:
    print(f"Failed: {res.status_code} {res.text}")
