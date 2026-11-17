"""
Brand fixes that need no theme change: the site tagline and the favicon.

1. Tagline. Inner pages still printed "Tech & Clean Energy Jobs Worldwide", the
   positioning dropped in the pivot to "India's Tech Career Hub".
2. Favicon / app icon. WordPress made it by cropping the middle of the wide
   TechJobs360 logo, so the browser tab showed "Jobs360" with "Tech" cut off,
   unreadable at 32px. This draws a square "TJ" icon in the logo's navy and lime
   and sets it as the site icon (512x512, the size WordPress asks for).

Idempotent: a setting that is already right is left alone. Dry run by default.
The previous values are printed first, so either change can be undone by hand
(Settings > General for the tagline, Appearance > Customize > Site Identity for
the icon).
"""

import argparse
import io

from PIL import Image, ImageDraw, ImageFont

from company_logos import _req
from techjobs360_pipeline import WP_URL, log

TAGLINE = "India's Tech Career Hub"
ICON_SLUG = "techjobs360-site-icon"
NAVY, LIME = (22, 33, 84), (132, 204, 22)      # the logo's "TechJobs" and "360"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def draw_icon():
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=96, fill=NAVY)
    font = ImageFont.truetype(FONT, 250)
    box = d.textbbox((0, 0), "TJ", font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text(((size - w) / 2 - box[0], (size - h) / 2 - box[1] - 30), "TJ", font=font, fill=(255, 255, 255))
    # A lime bar under the letters carries the "360" colour without text that
    # would be illegible at favicon size.
    d.rounded_rectangle((136, 396, 376, 428), radius=16, fill=LIME)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    settings = _req("GET", "/wp/v2/settings") or {}
    log(f"Before: tagline={settings.get('description')!r} site_icon={settings.get('site_icon')!r} "
        f"site_logo={settings.get('site_logo')!r}")

    if settings.get("description") != TAGLINE:
        if args.apply:
            _req("POST", "/wp/v2/settings", {"description": TAGLINE})
            log(f"Tagline set to {TAGLINE!r}.")
        else:
            log(f"[DRY] would set the tagline to {TAGLINE!r}.")
    else:
        log("Tagline already right.")

    if "site_icon" not in settings:
        log("This WordPress does not expose site_icon over REST; set the icon in "
            "Appearance > Customize > Site Identity instead.")
        return
    existing = _req("GET", f"/wp/v2/media?slug={ICON_SLUG}&_fields=id") or []
    if existing and settings.get("site_icon") == existing[0]["id"]:
        log("Site icon already set.")
        return
    if not args.apply:
        log("[DRY] would upload the square TJ icon and set it as the site icon.")
        return
    if existing:
        media_id = existing[0]["id"]
    else:
        media = _req("POST", "/wp/v2/media", raw=draw_icon(), headers={
            "Content-Type": "image/png",
            "Content-Disposition": f'attachment; filename="{ICON_SLUG}.png"'})
        media_id = media["id"]
        _req("POST", f"/wp/v2/media/{media_id}",
             {"slug": ICON_SLUG, "title": "TechJobs360 icon", "alt_text": "TechJobs360"})
    _req("POST", "/wp/v2/settings", {"site_icon": media_id})
    log(f"Site icon set (media {media_id}).")
    try:
        _req("POST", "/litespeed/v1/purge_all")
        log("Page cache purged.")
    except Exception as e:
        log(f"Cache purge not available ({type(e).__name__}); pages refresh as the cache expires.")


if __name__ == "__main__":
    main()
