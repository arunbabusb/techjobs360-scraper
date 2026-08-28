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
headers = {"Content-Type": "application/json"}

print("Fixing Post 413 ('27 Hydrogen trade') Image Relevance & Head Cropping...")

# 1. Remove PM Modi photo from Post 413 because the title is not about PM Modi
up_res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/413", headers=headers, auth=auth, json={"featured_media": 0})
if up_res.status_code == 200:
    print("SUCCESS: Unassigned PM Modi photo from '27 Hydrogen trade' post.")
else:
    print(f"Failed to update post 413: {up_res.status_code}")

# 2. Inject Object-Position CSS so featured images NEVER crop off heads
crop_fix_css = """
<style id="avoltium-head-crop-fix">
/* Ensure Featured Images Never Crop Off Heads or Faces */
.td-post-featured-image img,
.td-post-content img,
.entry-content img,
.wp-post-image {
    object-position: top center !important;
    object-fit: cover !important;
    max-height: 450px !important;
}
</style>
"""

print("Injecting Head-Crop Protection CSS into PM Modi Hydrogen Train Post [305]...")
res_305 = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/305", auth=auth)
if res_305.status_code == 200:
    content = res_305.json()['content']['rendered']
    if "avoltium-head-crop-fix" not in content:
        requests.post(f"{WP_URL}/wp-json/wp/v2/posts/305", headers=headers, auth=auth, json={"content": crop_fix_css + content})
        print("Successfully injected head-crop protection into post 305!")
