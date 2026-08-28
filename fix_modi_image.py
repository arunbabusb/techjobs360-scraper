import os
import urllib.request
import json
import base64

WP_URL = "https://www.avoltium.in"
# Parse .env manually
try:
    with open(".env", "r") as f:
        for line in f:
            if "WP_USERNAME=" in line:
                WP_USERNAME = line.split("=")[1].strip()
            elif "WP_APP_PASSWORD=" in line:
                WP_APP_PASSWORD = line.split("=")[1].strip()
except:
    pass

auth_string = f"{WP_USERNAME}:{WP_APP_PASSWORD}"
base64_auth = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
headers = {
    "Authorization": f"Basic {base64_auth}",
    "Content-Type": "application/json"
}

import ssl
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# Download real train image
img_title = "The Prime Minister, Shri Narendra Modi flags off the Vande Bharat Express between Gandhinagar and Mumbai at Gandhinagar Station, in Gujarat on September 30, 2022.jpg"
img_url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(img_title.replace(" ", "_")) + "?width=800"
print(f"Downloading real train image from {img_url}...")
req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, context=ctx) as response:
    img_data = response.read()

# Upload to WP
print("Uploading real image to WordPress Media Library...")
filename = "real_vande_bharat_hydrogen_train.jpg"
upload_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media", data=img_data, method="POST")
upload_req.add_header("Authorization", f"Basic {base64_auth}")
upload_req.add_header("Content-Type", "image/jpeg")
upload_req.add_header("Content-Disposition", f'attachment; filename="{filename}"')

media_id = None
try:
    with urllib.request.urlopen(upload_req, context=ctx) as response:
        if response.status == 201:
            res_data = json.loads(response.read().decode())
            media_id = res_data['id']
            print(f"Successfully uploaded image. Media ID: {media_id}")
            
            # Add caption
            caption_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", method="POST")
            caption_req.add_header("Authorization", f"Basic {base64_auth}")
            caption_req.add_header("Content-Type", "application/json")
            caption_data = json.dumps({"caption": "PM Narendra Modi flagging off Vande Bharat Express (Press Information Bureau) / Wikimedia Commons"}).encode("utf-8")
            urllib.request.urlopen(caption_req, data=caption_data, context=ctx)
except Exception as e:
    print(f"Error uploading image: {e}")

# Assign to posts 305 and 298
if media_id:
    for post_id in [305, 298, 413]:
        print(f"Assigning Media ID {media_id} to Post ID {post_id}...")
        update_req = urllib.request.Request(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", method="POST")
        update_req.add_header("Authorization", f"Basic {base64_auth}")
        update_req.add_header("Content-Type", "application/json")
        update_data = json.dumps({"featured_media": media_id}).encode("utf-8")
        try:
            with urllib.request.urlopen(update_req, data=update_data, context=ctx) as response:
                if response.status == 200:
                    print(f"Successfully updated Post {post_id}")
        except Exception as e:
            print(f"Error updating post {post_id}: {e}")
