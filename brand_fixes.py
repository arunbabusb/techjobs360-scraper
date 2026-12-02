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
4. Homepage banner (--task banner). The theme's sample photo (a woman at a
   laptop, /themes/jobscout/images/banner-image.jpg) is replaced with an original
   drawing in the logo's navy and lime: a city skyline at night under a network
   of lit nodes, with calm sky in the middle behind the search form. Drawn here,
   so there is no licence to track. (Unsplash refused scripted downloads with
   HTTP 401 on 17 Nov 2026.) --task banner-preview saves it to stats/banner/.

Items 3 and 4 live in one Code Snippet, "TJ360 - header logo and banner": switch
it off in Snippets and the theme's own header and banner come back unchanged.

Idempotent: a setting that is already right is left alone. Dry run by default.
The previous values are printed first, so either change can be undone by hand
(Settings > General for the tagline, Appearance > Customize > Site Identity for
the icon).
"""

import argparse
import io
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from company_logos import _req
from techjobs360_pipeline import WP_URL, log

# Worldwide positioning (Arun, Nov-Dec 2026); matches tools/set_tagline.py and the live site.
TAGLINE = "Worldwide Tech Career Hub"
ICON_SLUG = "techjobs360-site-icon"
NAVY, LIME = (22, 33, 84), (132, 204, 22)      # the logo's "TechJobs" and "360"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SNIPPET_NAME = "TJ360 - header logo and banner"
BANNER_SLUG = "techjobs360-banner-v1"         # bump the version for a new design
BANNER_W, BANNER_H = 1920, 704                # the theme's custom-header size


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
# Banner
# ---------------------------------------------------------------------------

CYAN = (90, 190, 255)


def _skyline(w, h, s, base_y, min_h, max_h, colour, win_alpha, seed, wmin, wmax):
    r = random.Random(seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = -20 * s
    while x < w:
        bw = r.randint(wmin, wmax) * s
        bh = r.randint(min_h, max_h) * s
        mid = 1 - abs((x + bw / 2) - w / 2) / (w / 2)
        bh = int(bh * (1 - 0.35 * mid ** 2))          # lower in the middle, behind the form
        top = base_y - bh
        d.rectangle((x, top, x + bw, h), fill=colour + (255,))
        if r.random() < 0.3:                          # antenna with a lime light
            ax = x + bw // 2
            d.rectangle((ax - 2 * s, top - 40 * s, ax + 2 * s, top), fill=colour + (255,))
            d.ellipse((ax - 4 * s, top - 46 * s, ax + 4 * s, top - 38 * s), fill=LIME + (230,))
        if r.random() < 0.25:                         # stepped roof
            d.rectangle((x + bw * 0.2, top - 26 * s, x + bw * 0.8, top), fill=colour + (255,))
        for wy in range(int(top + 16 * s), h, 22 * s):
            for wx in range(int(x + 12 * s), int(x + bw - 14 * s), 20 * s):
                if r.random() < 0.38:
                    c = (255, 214, 140) if r.random() < 0.7 else LIME
                    d.rectangle((wx, wy, wx + 8 * s, wy + 10 * s), fill=c + (win_alpha,))
        x += bw + r.randint(4, 18) * s
    return layer


def draw_banner():
    """1920x704 night skyline under a network of lit nodes, in the logo's colours."""
    s = 2                                             # draw at 2x, scale down for smooth edges
    w, h = BANNER_W * s, BANNER_H * s
    rnd = random.Random(360)

    def lerp(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    sky = Image.new("RGB", (1, h))
    top, mid, bot = (8, 13, 42), (18, 28, 78), (34, 48, 112)
    for y in range(h):
        t = y / (h - 1)
        sky.putpixel((0, y), lerp(top, mid, t / 0.65) if t < 0.65 else lerp(mid, bot, (t - 0.65) / 0.35))
    img = sky.resize((w, h))

    glow = Image.new("RGB", (w, h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((-w * 0.15, h * 0.05, w * 0.45, h * 1.2), fill=(20, 60, 120))
    g.ellipse((w * 0.62, -h * 0.2, w * 1.15, h * 0.9), fill=(34, 46, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(220 * s))
    img = ImageChops.add(img, glow.point(lambda v: int(v * 0.55)))

    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    step = 34 * s
    for y in range(step // 2, int(h * 0.72), step):   # faint dot grid
        for x in range(step // 2, w, step):
            d.ellipse((x - 1.6 * s, y - 1.6 * s, x + 1.6 * s, y + 1.6 * s), fill=(255, 255, 255, 18))
    nodes = []                                        # network, denser at the sides
    while len(nodes) < 70:
        x, y = rnd.random() * w, rnd.random() * h * 0.62 + h * 0.04
        if rnd.random() < 0.25 + 0.75 * abs(x - w / 2) / (w / 2):
            nodes.append((x, y))
    for i, (x1, y1) in enumerate(nodes):
        for x2, y2 in nodes[i + 1:]:
            dist = math.hypot(x2 - x1, y2 - y1)
            if dist < 230 * s:
                col = LIME if i % 3 == 0 else CYAN
                d.line((x1, y1, x2, y2), fill=col + (int(70 * (1 - dist / (230 * s))),), width=int(1.4 * s))
    for i, (x, y) in enumerate(nodes):
        r = (2.2 + rnd.random() * 2.4) * s
        col = LIME if i % 3 == 0 else CYAN
        d.ellipse((x - r * 3, y - r * 3, x + r * 3, y + r * 3), fill=col + (22,))
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (200,))
    img = Image.alpha_composite(img.convert("RGBA"), over)

    img = Image.alpha_composite(img, _skyline(w, h, s, h, 230, 420, (28, 42, 100), 70, 7, 60, 170))
    haze = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    for i in range(60):
        y = h - (330 - i * 2) * s
        hd.line((0, y, w, y), fill=(120, 170, 255, int(26 * (1 - i / 60))), width=2 * s)
    img = Image.alpha_composite(img, haze.filter(ImageFilter.GaussianBlur(10 * s)))
    img = Image.alpha_composite(img, _skyline(w, h, s, h, 110, 260, (15, 23, 62), 150, 11, 80, 200))
    street = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(street).rectangle((0, h - 4 * s, w, h), fill=LIME + (210,))
    img = Image.alpha_composite(img, street)

    vig = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vig).ellipse((-w * 0.25, -h * 0.6, w * 1.25, h * 1.5), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(160 * s)).point(lambda v: int(90 + v * 165 / 255))
    img = Image.composite(img, Image.new("RGBA", (w, h), (4, 6, 20, 255)), vig)
    out = img.convert("RGB").resize((BANNER_W, BANNER_H), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, format="JPEG", quality=86, optimize=True, progressive=True)
    return buf.getvalue()


def mock_form(im, x, y, w, h, stacked=False):
    d = ImageDraw.Draw(im)
    if stacked:
        for n in range(3):
            d.rectangle((x, y + n * (h + 1), x + w, y + n * (h + 1) + h), fill=(255, 255, 255))
        d.rectangle((x, y + 3 * (h + 1), x + w, y + 3 * (h + 1) + h), fill=(43, 208, 100))
    else:
        d.rectangle((x, y, x + w - 60, y + h), fill=(255, 255, 255))
        d.rectangle((x + w - 60, y, x + w, y + h), fill=(43, 208, 100))


def banner_preview():
    """The banner at desktop (1200x440) and phone (390x660 middle slice) sizes, with
    the search form drawn in, saved to stats/banner/ to judge by eye."""
    os.makedirs("stats/banner", exist_ok=True)
    data = draw_banner()
    open("stats/banner/banner.jpg", "wb").write(data)
    banner = Image.open(io.BytesIO(data)).convert("RGB")
    desk = banner.resize((1200, 440), Image.LANCZOS)
    mock_form(desk, 215, 200, 770, 60)
    k = 660 / BANNER_H
    tall = banner.resize((round(BANNER_W * k), 660), Image.LANCZOS)
    phone = tall.crop(((tall.width - 390) // 2, 0, (tall.width - 390) // 2 + 390, 660))
    mock_form(phone, 15, 220, 360, 60, stacked=True)
    out = Image.new("RGB", (1610, 660), (255, 255, 255))
    out.paste(desk, (0, 110))
    out.paste(phone, (1220, 0))
    out.save("stats/banner/preview.jpg", quality=85)
    log(f"Banner {len(data) // 1024} KB; preview in stats/banner/.")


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
}}, 99 );

// Keep AdSense keyword links (the "Learn Engineering" pill and its pop-up) out of
// the header. The marker goes into the HTML itself: added later by script, it
// lost the race with Google's script on phones.
add_action( 'template_redirect', function () {{
    if ( is_admin() || wp_doing_ajax() || is_feed() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {{
        return;
    }}
    ob_start( function ( $html ) {{
        return preg_replace( '/<(div|header)([^>]*?)class="(site-branding|site-header)(?=[\\s"])/',
            '<$1$2data-google-anno-skip="true" class="google-anno-skip $3', $html );
    }} );
}} );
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
        log("No TJ icon in the media library yet; run the tagline-icon task first.")
    found = _req("GET", f"/wp/v2/media?slug={BANNER_SLUG}&_fields=id") or []
    banner_id = found[0]["id"] if found else 0
    if args.task == "banner" and not banner_id:
        data = draw_banner()
        log(f"Banner drawn: {len(data) // 1024} KB.")
        if args.apply:
            banner_id = upload_png_or_jpg(data, BANNER_SLUG, "image/jpeg",
                                          "TechJobs360 homepage banner", "")
            log(f"Banner uploaded (media {banner_id}).")
        else:
            log("[DRY] would upload the banner.")
            banner_id = 1
    save_snippet(snippet_code(icon_id, banner_id), args.apply)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--task", default="tagline-icon",
                    choices=["tagline-icon", "header", "banner-preview", "banner"])
    args = ap.parse_args()

    if args.task == "banner-preview":
        banner_preview()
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
