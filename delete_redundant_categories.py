# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)

# List of redundant category IDs to delete
# 55: Calculators, 28: Engineering Calculators
# 51: Electrolyzers
# 52: Pumps, 53: Valves (Keep 29: Pumps & Valves)
# 54: Water Treatment (Keep 15: Water Treatment Systems)
# 50: News (Keep 13: Industry News)
# 11: Market & Policy (Keep 56: Hydrogen Policy & Market)

to_delete = [55, 28, 51, 52, 53, 54, 50, 11]

for cat_id in to_delete:
    res = requests.delete(f"{WP_URL}/wp-json/wp/v2/categories/{cat_id}?force=true", auth=auth)
    if res.status_code in [200, 201]:
        print(f"Successfully deleted category ID {cat_id}")
    else:
        print(f"Failed to delete category {cat_id}: {res.text}")
