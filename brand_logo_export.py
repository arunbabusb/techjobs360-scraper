"""Download the site's own logo/icon and write square, ready-to-upload versions:
Telegram profile (512x512) and LinkedIn company logo (400x400), on white and on the brand navy."""
import base64, io, json, os, urllib.request
from PIL import Image

WP = os.environ["TECHJOBS_WP_URL"].rstrip("/")
H = {"User-Agent": "TechJobs360-brand/1.0", "Authorization": "Basic " + base64.b64encode(
    f"{os.environ.get('TECHJOBS_WP_USERNAME') or 'admin'}:{os.environ['TECHJOBS_WP_APP_PASSWORD']}".encode()).decode()}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60) as r:
        return r.read()


os.makedirs("brand", exist_ok=True)
s = json.loads(get(f"{WP}/wp-json/wp/v2/settings"))
srcs = {}
for key in ("site_logo", "site_icon"):
    mid = s.get(key)
    if mid:
        m = json.loads(get(f"{WP}/wp-json/wp/v2/media/{mid}"))
        srcs[key] = m["source_url"]
for m in json.loads(get(f"{WP}/wp-json/wp/v2/media?search=logo&per_page=8&_fields=id,source_url,media_details")):
    u = m["source_url"]
    if u.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        srcs[f"media{m['id']}"] = u
print("sources:", srcs)
for key, url in srcs.items():
    raw = get(url)
    open(f"brand/{key}_original" + os.path.splitext(url)[1].split("?")[0], "wb").write(raw)
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    print(key, im.size)
    for size, tag in ((512, "telegram_512"), (400, "linkedin_400")):
        for bg, bgname in (((255, 255, 255, 255), "white"), ((15, 23, 42, 255), "navy")):
            canvas = Image.new("RGBA", (size, size), bg)
            w, h = im.size
            sc = min(size * 0.82 / w, size * 0.82 / h)
            r = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS)
            canvas.paste(r, ((size - r.width) // 2, (size - r.height) // 2), r)
            canvas.convert("RGB").save(f"brand/{key}_{tag}_{bgname}.png")
