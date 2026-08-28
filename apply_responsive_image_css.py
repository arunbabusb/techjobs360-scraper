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

print("Applying Responsive Image Sizing Rules for Desktop, Tablet, and Mobile...")

responsive_css = """
<style id="avoltium-responsive-images">
/* Responsive Image Adaptability Rules for All Screen Sizes */
.td-post-featured-image img,
.td-post-content img,
.entry-content img,
.wp-post-image,
figure img,
figcaption {
    max-width: 100% !important;
    max-height: 480px !important;
    width: auto !important;
    height: auto !important;
    object-fit: cover !important;
    border-radius: 8px !important;
    margin: 15px auto !important;
    display: block !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.06) !important;
}

/* Photo Credit Caption Styling */
figcaption, .wp-caption-text {
    font-size: 0.82em !important;
    color: #64748b !important;
    text-align: center !important;
    margin-top: -6px !important;
    margin-bottom: 20px !important;
    font-style: italic !important;
}

/* Tablet & Mobile Adaptations (Screen Width <= 768px) */
@media only screen and (max-width: 768px) {
    .td-post-featured-image img,
    .td-post-content img,
    .entry-content img,
    .wp-post-image,
    figure img {
        max-height: 260px !important;
        width: 100% !important;
        object-fit: cover !important;
        border-radius: 6px !important;
        margin: 10px auto !important;
    }
}
</style>
"""

# Inject this responsive CSS block into the top of active single posts or page headers
print("Fetching recent posts to inject responsive image CSS...")
res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?per_page=10", auth=auth)
if res.status_code == 200:
    posts = res.json()
    for p in posts:
        p_id = p['id']
        content = p['content']['rendered']
        if "avoltium-responsive-images" not in content:
            new_content = responsive_css + content
            requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{p_id}", headers=headers, auth=auth, json={"content": new_content})
            print(f"Injected responsive image CSS into post [{p_id}]")
            
print("SUCCESS: Responsive Image Sizing Rules Applied!")
