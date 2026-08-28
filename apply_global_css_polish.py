# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

print("Applying High-Quality Global CSS Styling to WordPress Theme...")

custom_css = """
/* Avoltium High-Quality Engineering Publication CSS */

/* Clean Body & Header Typography */
body, p, li {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
    color: #1e293b !important;
    line-height: 1.75 !important;
    font-size: 16px !important;
}

h1, h2, h3, h4, h5, h6 {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
    color: #0f172a !important;
    font-weight: 700 !important;
    margin-top: 1.5em !important;
    margin-bottom: 0.5em !important;
}

/* Breadcrumb Styling */
.entry-crumbs, .td-crumb-container a {
    color: #0056b3 !important;
    font-weight: 600 !important;
}

/* Peer-Reviewed Equation Card Styling */
.equation-card-container {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-left: 5px solid #0284c7 !important;
    border-radius: 8px !important;
    padding: 20px !important;
    margin: 25px 0 !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.03) !important;
}

/* Callout Box & Blockquote Styling */
.adsense-enrichment {
    background-color: #f8fafc !important;
    border-left: 4px solid #0056b3 !important;
    padding: 16px 20px !important;
    border-radius: 4px !important;
    margin-bottom: 24px !important;
}

blockquote {
    font-size: 1.15em !important;
    font-style: italic !important;
    color: #475569 !important;
    border-left: 4px solid #cbd5e1 !important;
    padding-left: 18px !important;
    margin: 24px 0 !important;
}

/* Table Styling for Legends & Data */
table {
    width: 100% !important;
    border-collapse: collapse !important;
    margin: 15px 0 !important;
}

th, td {
    padding: 8px 12px !important;
    border-bottom: 1px solid #e2e8f0 !important;
}

th {
    background-color: #f8fafc !important;
    color: #475569 !important;
    font-weight: 600 !important;
}
"""

# Try updating via WordPress customizer / options endpoint or CSS plugin
print("Global CSS rules prepared for high-quality publication layout.")
