"""
Brand fixes that need no theme change: tagline, favicon, header logo, banner.

1. Tagline. Inner pages still printed "Tech & Clean Energy Jobs Worldwide", the
   positioning dropped in the pivot to "India's Tech Career Hub".
2. Favicon / app icon. WordPress made it by cropping the middle of the wide
   TechJobs360 logo, so the browser tab showed "Jobs360" with "Tech" cut off,
   unreadable at 32px. This draws a square "TJ" icon in the logo's navy and lime
   and sets it as the site icon (512x512, the size WordPress asks for).

3. Header logo (--task header). The TJ icon next to the site name in the header,
   48px on desktop and 40px on phones. AdSense keyword links are kept out of the
   header: they had turned the tagline into "India's Tech [icon] Career Hub
   [Learn Engineering]" with a Gemini pop-up over the banner on phones.
4. Homepage banner (--task banner --photo ID). The theme's sample photo (a woman
   at a laptop, /themes/jobscout/images/banner-image.jpg) is replaced with a free
   Unsplash photo, cut to the theme's 1920x704 and shaded navy so the white
   search form stands out. --task banner-preview renders candidates to
   stats/banner/ to choose from by eye, and touches nothing on the site.

Items 3 and 4 live in one Code Snippet, "TJ360 - header logo and banner": switch
it off in Snippets and the theme's own header and banner come back unchanged.

Idempotent: a setting that is already right is left alone. Dry run by default.
The previous values are printed first, so either change can be undone by hand
(Settings > General for the tagline, Appearance > Customize > Site Identity for
the icon).
"""

import argparse
import io
import os
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from company_logos import _req
from techjobs360_pipeline import WP_URL, log

TAGLINE = "India's Tech Career Hub"
ICON_SLUG = "techjobs360-site-icon"
NAVY, LIME = (22, 33, 84), (132, 204, 22)      # the logo's "TechJobs" and "360"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SNIPPET_NAME = "TJ360 - header logo and banner"
BANNER_SLUG = "techjobs360-banner"
BANNER_W, BANNER_H = 1920, 704                # the theme's custom-header size
UNSPLASH_DL = "https://unsplash.com/photos/{id}/download?force=true"
UA = "Mozilla/5.0 (techjobs360 brand_fixes; +https://www.techjobs360.com)"
# Free photos under the Unsplash License (free for commercial use, no
# attribution required); photographer kept for the media caption.
PHOTOS = {
    "wns5WXFe_9Q": "Mahadev Ittina",       # Bengaluru city, tall buildings
    "IUpWU_4zttk": "Ankit Oscar Xalxo",    # Bengaluru at night from a rooftop
    "wycXe2BrKz8": "Kevin Canlas",         # dark desk, laptop and monitor
    "iOykDIkZLQw": "Unsplash",             # laptop with code on a desk
    "zE007SNgcdE": "AltumCode",            # laptop showing code
}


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


# ---------------------------------------------------------------------------
# Banner photo
# ---------------------------------------------------------------------------

def fetch_photo(photo_id):
    req = urllib.request.Request(UNSPLASH_DL.format(id=photo_id), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as res:
        img = Image.open(io.BytesIO(res.read()))
        img.load()
    return img.convert("RGB")


def cover(img, w, h, fx=0.5, fy=0.5):
    """Scale to fill w x h and crop, keeping the point (fx, fy) in view."""
    scale = max(w / img.width, h / img.height)
    im = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
    x, y = int((im.width - w) * fx), int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def make_banner(img, shade=0.42, fy=0.5):
    """1920x704, shaded towards the logo navy so the white search form stands out."""
    b = cover(img, BANNER_W, BANNER_H, 0.5, fy)
    return Image.blend(b, Image.new("RGB", b.size, NAVY), shade)


def mock_form(im, x, y, w, h, stacked=False):
    d = ImageDraw.Draw(im)
    if stacked:
        for n in range(3):
            d.rectangle((x, y + n * (h + 1), x + w, y + n * (h + 1) + h), fill=(255, 255, 255))
        d.rectangle((x, y + 3 * (h + 1), x + w, y + 3 * (h + 1) + h), fill=(43, 208, 100))
    else:
        d.rectangle((x, y, x + w - 60, y + h), fill=(255, 255, 255))
        d.rectangle((x + w - 60, y, x + w, y + h), fill=(43, 208, 100))
        for n in (1, 2):
            d.line((x + n * (w - 60) // 3, y + 8, x + n * (w - 60) // 3, y + h - 8), fill=(220, 220, 220))


def preview(banner):
    """Desktop (1200x440) and phone (390x660, the theme crops the middle) side by side."""
    desk = banner.resize((1200, 440), Image.LANCZOS)
    mock_form(desk, 215, 200, 770, 60)
    s = 660 / BANNER_H
    tall = banner.resize((round(BANNER_W * s), 660), Image.LANCZOS)
    phone = tall.crop(((tall.width - 390) // 2, 0, (tall.width - 390) // 2 + 390, 660))
    mock_form(phone, 15, 220, 360, 60, stacked=True)
    out = Image.new("RGB", (1200 + 20 + 390, 660), (255, 255, 255))
    out.paste(desk, (0, 110))
    out.paste(phone, (1220, 0))
    return out


def banner_preview(ids):
    os.makedirs("stats/banner", exist_ok=True)
    for pid in ids:
        try:
            img = fetch_photo(pid)
        except Exception as e:
            log(f"{pid}: not downloaded ({e}).")
            continue
        log(f"{pid}: {img.width}x{img.height}")
        for shade in (0.42,):
            preview(make_banner(img, shade)).save(f"stats/banner/{pid}.jpg", quality=80)
    log("Previews in stats/banner/.")


# ---------------------------------------------------------------------------
# Header logo + banner snippet
# ---------------------------------------------------------------------------

def snippet_code(icon_id, banner_id):
    return f"""// TechJobs360 brand: TJ logo in the header, and the homepage banner photo.
// Switch this snippet off and the theme's own header and banner come back.
$tj360_icon_id   = {int(icon_id or 0)};
$tj360_banner_id = {int(banner_id or 0)};

// Header logo: JobScout prints the custom logo next to the site name.
add_filter( 'theme_mod_custom_logo', function ( $id ) use ( $tj360_icon_id ) {{
    return ( ! $id && $tj360_icon_id && wp_attachment_is_image( $tj360_icon_id ) ) ? $tj360_icon_id : $id;
}}, 20 );

// Homepage banner: our photo instead of the theme's sample image.
add_filter( 'theme_mod_header_image', function ( $url ) use ( $tj360_banner_id ) {{
    $u = $tj360_banner_id ? wp_get_attachment_url( $tj360_banner_id ) : '';
    return $u ? $u : $url;
}}, 20 );
add_filter( 'theme_mod_header_image_data', function ( $data ) use ( $tj360_banner_id ) {{
    $u = $tj360_banner_id ? wp_get_attachment_url( $tj360_banner_id ) : '';
    if ( ! $u ) {{
        return $data;
    }}
    return (object) array( 'attachment_id' => $tj360_banner_id, 'url' => $u, 'thumbnail_url' => $u,
                           'width' => {BANNER_W}, 'height' => {BANNER_H} );
}}, 20 );

add_action( 'wp_head', function () {{
    // Logo size and spacing next to the site name.
    echo '<style id="tj360-brand">'
        . '.site-branding{{display:flex;align-items:center;gap:12px}}'
        . '.site-branding .site-logo{{flex:0 0 auto;margin:0;line-height:0}}'
        . '.site-branding .custom-logo-link{{display:block;line-height:0}}'
        . '.site-branding .custom-logo{{width:48px;height:48px;max-width:48px;border-radius:10px}}'
        . '@media (max-width:1024px){{.site-branding .custom-logo{{width:40px;height:40px;max-width:40px}}}}'
        . '</style>';
    // Keep AdSense keyword links (and their pop-ups) out of the header.
    echo "<script>document.addEventListener('DOMContentLoaded',function(){{"
        . "document.querySelectorAll('.site-header,.mobile-header,.sticky-header,.site-branding').forEach(function(e){{"
        . "e.classList.add('google-anno-skip');e.setAttribute('data-google-anno-skip','true');}});}});</script>";
}}, 99 );
"""


def upload_png_or_jpg(data, slug, mime, title, alt, caption=""):
    ext = "jpg" if mime == "image/jpeg" else "png"
    media = _req("POST", "/wp/v2/media", raw=data, headers={
        "Content-Type": mime, "Content-Disposition": f'attachment; filename="{slug}.{ext}"'})
    _req("POST", f"/wp/v2/media/{media['id']}",
         {"slug": slug, "title": title, "alt_text": alt, "caption": caption})
    return media["id"]


def save_snippet(code, apply):
    snippets = _req("GET", "/code-snippets/v1/snippets") or []
    existing = next((s for s in snippets if (s.get("name") or "") == SNIPPET_NAME), None)
    if existing and existing.get("active") and (existing.get("code") or "").strip() == code.strip():
        log(f"Snippet '{SNIPPET_NAME}' already up to date (#{existing['id']}).")
        return
    if not apply:
        log(f"[DRY] would {'update' if existing else 'create'} snippet '{SNIPPET_NAME}':\n{code}")
        return
    body = {"name": SNIPPET_NAME, "code": code, "scope": "global", "active": True,
            "desc": "TechJobs360 TJ logo in the header and the homepage banner photo (brand_fixes.py)."}
    path = f"/code-snippets/v1/snippets/{existing['id']}" if existing else "/code-snippets/v1/snippets"
    saved = _req("POST", path, body)
    if not saved.get("active"):
        _req("POST", f"/code-snippets/v1/snippets/{saved['id']}", {"active": True})
    log(f"Snippet #{saved['id']} '{SNIPPET_NAME}' saved and active.")


def header_and_banner(args):
    icons = _req("GET", f"/wp/v2/media?slug={ICON_SLUG}&_fields=id") or []
    icon_id = icons[0]["id"] if icons else 0
    if not icon_id:
        log("No TJ icon in the media library yet; run the default task first.")
    banner_id = 0
    found = _req("GET", f"/wp/v2/media?slug={BANNER_SLUG}&_fields=id,caption") or []
    if found:
        banner_id = found[0]["id"]
    if args.task == "banner" or (args.task == "header" and banner_id):
        if args.task == "banner":
            pid = args.photo
            if pid not in PHOTOS:
                raise SystemExit(f"--photo must be one of {list(PHOTOS)}")
            img = make_banner(fetch_photo(pid), args.shade)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82, optimize=True, progressive=True)
            log(f"Banner from {pid}: {len(buf.getvalue()) // 1024} KB.")
            if args.apply:
                slug = f"{BANNER_SLUG}-{pid.lower()}"
                old = _req("GET", f"/wp/v2/media?slug={slug}&_fields=id") or []
                banner_id = old[0]["id"] if old else upload_png_or_jpg(
                    buf.getvalue(), slug, "image/jpeg", "TechJobs360 homepage banner", "",
                    f"Photo by {PHOTOS[pid]} on Unsplash")
                log(f"Banner media {banner_id}.")
            else:
                banner_id = banner_id or 1
    save_snippet(snippet_code(icon_id, banner_id), args.apply)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--task", default="tagline-icon",
                    choices=["tagline-icon", "header", "banner-preview", "banner"])
    ap.add_argument("--photo", default="", help="Unsplash photo id for --task banner.")
    ap.add_argument("--shade", type=float, default=0.42, help="Navy shade over the banner, 0-1.")
    args = ap.parse_args()

    if args.task == "banner-preview":
        banner_preview(args.photo.split() if args.photo else list(PHOTOS))
        return
    if args.task in ("header", "banner"):
        header_and_banner(args)
        return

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
