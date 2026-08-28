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

# Test with a known good JPG
test_url = "https://upload.wikimedia.org/wikipedia/commons/3/3b/Severn_Valley_Railway_-_HydroFLEX_prototype_hydrogen_powered_train_-_geograph.org.uk_-_8089962.jpg"

print(f"Downloading: {test_url}")
img_response = requests.get(test_url, timeout=30)
print(f"Download status: {img_response.status_code}")
print(f"Content-Type header: {img_response.headers.get('content-type')}")
print(f"Content size: {len(img_response.content)} bytes")

content_type = "image/jpeg"
filename = "test_hydroflex_train.jpg"

media_endpoint = f"{WP_URL}/wp-json/wp/v2/media"
media_headers = {
    "Content-Disposition": f'attachment; filename="{filename}"',
    "Content-Type": content_type
}

print(f"\nUploading to WordPress...")
upload_response = requests.post(media_endpoint, auth=auth, headers=media_headers, data=img_response.content, timeout=60)
print(f"Upload status: {upload_response.status_code}")
print(f"Upload response: {upload_response.text[:500]}")
