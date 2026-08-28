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

print("Updating Typography Upgrade Snippet (Refined Weights & Attractive Palette)...")

php_code = """
add_action('wp_head', function() {
    echo '<style id="tj360-industry-typography">
        /* 1. Global Modern Font Stack */
        body, h1, h2, h3, h4, h5, h6, p, span, a, div, button, input, select {
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen-Sans, Ubuntu, Cantarell, "Helvetica Neue", sans-serif !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        /* 2. Body Text: Balanced, Highly Readable Slate */
        body, p, .ast-builder-html-element, .entry-content, .entry-content p {
            color: #334155 !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
        }

        /* 3. Top Navigation Bar: Refined, Medium Weight (Less Chunky) */
        .main-header-menu a,
        .main-header-bar a,
        .ast-main-header-wrap a,
        .ast-header-break-point .main-navigation a,
        .site-navigation a {
            color: #334155 !important;
            font-weight: 500 !important; /* Reduced from 750 heavy bold */
            font-size: 0.94rem !important;
            letter-spacing: 0.005em !important;
            transition: color 0.18s ease, transform 0.18s ease !important;
        }
        .main-header-menu a:hover,
        .main-header-bar a:hover,
        .ast-main-header-wrap a:hover {
            color: #2563eb !important;
        }
        
        .site-title, .site-title a {
            color: #0f172a !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em !important;
        }

        /* 4. Job & Blog Card Titles: Refined Semi-Bold (Softened from Heavy Black) */
        .entry-title,
        .entry-title a,
        .single-post .entry-title,
        .entry-header .entry-title,
        .ast-single-post-order .entry-title,
        .job_listing-title,
        .job_listing-title a,
        .job_listing h3 {
            color: #1e293b !important; /* Premium Slate 800 instead of pitch black */
            font-weight: 600 !important; /* Reduced from 800/700 for a cleaner, modern look */
            font-size: 1.06rem !important;
            line-height: 1.45 !important;
            letter-spacing: -0.012em !important;
            transition: color 0.18s ease !important;
        }
        .entry-title a:hover,
        .job_listing-title a:hover {
            color: #2563eb !important; /* Elegant Tech Blue on Hover */
        }

        /* Single Post Main Heading */
        .single-post h1.entry-title,
        .single-post .entry-header h1 {
            color: #0f172a !important;
            font-weight: 700 !important;
            font-size: clamp(22px, 3.2vw, 30px) !important;
            line-height: 1.35 !important;
            letter-spacing: -0.02em !important;
        }

        /* 5. Headings (H1-H6): Sleek & Professional */
        h1 { color: #0f172a !important; font-weight: 700 !important; letter-spacing: -0.02em !important; }
        h2 { color: #1e293b !important; font-weight: 650 !important; letter-spacing: -0.015em !important; }
        h3 { color: #1e293b !important; font-weight: 600 !important; letter-spacing: -0.01em !important; }
        h4, h5, h6 { color: #334155 !important; font-weight: 600 !important; }

        /* 6. Card Header Meta & Category Pills */
        .job_listing-company, .company, .employer-name {
            color: #1e293b !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
        }
        
        .cat-links, .cat-links a,
        .posted-in, .posted-in a,
        .ast-blog-single-element.ast-taxonomy-container a {
            color: #2563eb !important; /* Vibrant Accent Color */
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            text-decoration: none !important;
        }
        
        .job_listing-location, .job_listing-date,
        .entry-meta, .entry-meta *,
        .ast-author-meta, .posted-on, .posted-on * {
            color: #64748b !important;
            font-weight: 450 !important;
            font-size: 0.84rem !important;
        }

        /* 7. Salary & Batch Badge Styling */
        .fsp-salary, .fsp-batch, .badge, [class*="salary"], [class*="batch"] {
            font-weight: 500 !important;
            font-size: 0.82rem !important;
            letter-spacing: 0.005em !important;
        }

        /* 8. Action Buttons & Links */
        .ast-button, button, .button, .wp-block-button__link, .read-more, .ast-read-more {
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            letter-spacing: 0.01em !important;
        }
    </style>';
}, 100);
"""

payload = {
    "name": "TJ360 Industry Typography Fix",
    "desc": "Softened font weights, improved navigation elegance, and refined modern slate & blue palette.",
    "code": php_code,
    "active": True,
    "scope": "global"
}

res = requests.put(f"{WP_URL}/wp-json/code-snippets/v1/snippets/311", headers=headers, auth=auth, json=payload)
if res.status_code in [200, 201]:
    print(f"Success! Updated snippet 311.")
else:
    print(f"Failed: {res.status_code} {res.text}")

# Purge cache
print("Purging LiteSpeed cache...")
requests.get(f"{WP_URL}/?LSCWP_CTRL=PURGE")
print("Done!")
