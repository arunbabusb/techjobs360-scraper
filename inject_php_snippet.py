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

print("Injecting PHP Code Snippet...")

php_code = """
add_action('template_redirect', function() {
    if ( is_category() ) {
        $category = get_queried_object();
        if ( $category ) {
            $job_cat_url = home_url( '/job-category/' . $category->slug . '/' );
            wp_redirect( $job_cat_url, 301 );
            exit;
        }
    }
});
"""

payload = {
    "name": "TJ360 Category to Job Category Redirect",
    "desc": "Redirects all standard blog category archives to the beautiful WP Job Manager archives.",
    "code": php_code,
    "active": True,
    "scope": "global"
}

res = requests.post(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=headers, auth=auth, json=payload)
if res.status_code == 201:
    print(f"Success! Snippet ID: {res.json().get('id')}")
else:
    print(f"Failed: {res.status_code} {res.text}")

res = requests.put(f"{WP_URL}/wp-json/code-snippets/v1/snippets/309", headers=headers, auth=auth, json=payload)
if res.status_code in [200, 201]:
    print(f"Success! Snippet updated.")
else:
    print(f"Failed: {res.status_code} {res.text}")
