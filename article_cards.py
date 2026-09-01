"""
Give every article a featured image: a sourced photograph when one honestly
exists, otherwise a typeset card built from the article's own title.

WHY NOT JUST SEARCH FOR A PHOTO
-------------------------------
image_sourcing.find_image() was run against all five articles currently
missing an image -- the resume guide, the CTC breakdown, the 3.5 LPA piece,
the roles listicle, and one job post -- and returned None for every one.

That is the correct answer, not a failure. Wikimedia and Openverse have no
photograph of "In-Hand Salary vs CTC in India 2026", and the alternative to
None is a stock photo of a stranger at a laptop, which tells the reader
nothing and tells Google the page is padded. Sourcing is still tried first,
because a future news post about a real subject -- a campus drive, a named
company -- may well have one.

WHY A CARD IS THE RIGHT FALLBACK, NOT A GENERATED PICTURE
---------------------------------------------------------
Avoltium tried generated imagery and got a photograph of a bedroom on an
article about mixed-bed ion exchange, because the model read "bed". A model
that does not know the domain will make the same class of error here.

A card carries the article's own title. It cannot be wrong about the subject,
it needs no licence, and it credits nobody falsely. At 1200x675 it clears the
floor Discover requires, which the 512x512 tiles never did.

GOOGLE POLICY
-------------
Nothing here misrepresents. A sourced photo is used only under a licence that
permits it, and CC BY / CC BY-SA carry a visible credit line appended to the
post body, because publishing those without credit is a licence breach. A card
is plainly the site's own artwork and claims to be nothing else.

SAFETY
------
Dry run by default. Only posts with no featured image are touched, so an image
chosen by hand is never replaced.
"""

import argparse
import html as _html
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

import image_sourcing
from company_logos import CARD_W, CARD_H, _req, _get_all
from techjobs360_pipeline import WP_URL, log, wp_headers

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

INK = "#0F172A"       # the site's deep navy
ACCENT = "#1D4ED8"
PAPER = "#F8FAFC"
# One band colour for every card, not a hue per category. Per-category colours
# made the archive look like four unrelated publications; a single accent reads
# as one masthead, which is what a reader scanning a feed is actually sorting on.
BAND = "#4FD345"

# Category id -> the label printed above the headline. Anything unmapped gets
# no label rather than a guessed one.
CATEGORY_LABELS = {
    245: "Career Guide",
    744: "Analysis",
    737: "MNC Tech Jobs",
    663: "Remote Tech Jobs",
}


def _clean_title(raw):
    """The headline as a reader sees it: no tags, no entities, no stray space."""
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def _wrap(draw, text, font, max_w):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def render_card(title, label=""):
    """PNG bytes for one article's card.

    The headline is set as large as it can be while still fitting four lines,
    so a short title reads as a poster and a long one stays legible rather
    than being truncated into nonsense.
    """
    img = Image.new("RGB", (CARD_W, CARD_H), INK)
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, CARD_H - 14, CARD_W, CARD_H], fill=BAND)

    margin = 96
    max_w = CARD_W - 2 * margin

    for size in range(78, 33, -4):
        font = ImageFont.truetype(FONT_BOLD, size)
        lines = _wrap(draw, title, font, max_w)
        if len(lines) <= 4:
            break
    line_h = int(size * 1.24)

    label_font = ImageFont.truetype(FONT_BOLD, 26)
    mark_font = ImageFont.truetype(FONT_REG, 26)

    block_h = len(lines) * line_h + (58 if label else 0)
    top = (CARD_H - block_h) / 2 - 18

    if label:
        draw.text((margin, top), label.upper(), font=label_font, fill=BAND)
        top += 58

    for line in lines:
        draw.text((margin, top), line, font=font, fill=PAPER)
        top += line_h

    draw.text((margin, CARD_H - 74), "techjobs360.com", font=mark_font, fill="#94A3B8")

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def upload(png, slug, title, alt):
    existing = _req("GET", f"/wp/v2/media?slug={urllib.parse.quote(slug)}")
    if existing:
        return existing[0]["id"]
    media = _req("POST", "/wp/v2/media", raw=png, headers={
        "Content-Type": "image/png",
        "Content-Disposition": f'attachment; filename="{slug}.png"',
    })
    try:
        _req("POST", f"/wp/v2/media/{media['id']}",
             {"slug": slug, "title": title[:120], "alt_text": alt[:180]})
    except urllib.error.HTTPError:
        pass
    return media["id"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually upload and assign.")
    ap.add_argument("--no-search", action="store_true",
                    help="Skip photo sourcing and go straight to cards.")
    args = ap.parse_args()

    posts = _get_all("/wp/v2/posts?_fields=id,slug,title,featured_media,categories,excerpt")
    need = [p for p in posts if not p.get("featured_media")]
    log(f"{len(posts)} posts, {len(need)} without a featured image.\n")

    plan = []
    for post in need:
        title = _clean_title(post["title"]["rendered"])
        label = next((CATEGORY_LABELS[c] for c in post.get("categories", [])
                      if c in CATEGORY_LABELS), "")
        sourced = None
        if not args.no_search:
            try:
                sourced = image_sourcing.find_image(title)
            except Exception as e:
                log(f"  [warn] search failed for {post['id']}: {e}")
        plan.append((post, title, label, sourced))
        how = (f"photo {sourced.width}x{sourced.height} ({sourced.licence})"
               if sourced else "card")
        log(f"  #{post['id']:<7} [{label or '-':<16}] {how:<38} {title[:52]}")

    if not args.apply:
        log("\n[DRY RUN] Nothing uploaded or changed. Re-run with --apply.")
        return

    done = failed = 0
    for post, title, label, sourced in plan:
        try:
            if sourced:
                png = urllib.request.urlopen(sourced.url, timeout=60).read()
                slug = f"art-{post['id']}-src"
                media_id = upload(png, slug, title, title)
                if sourced.needs_credit:
                    # A visible credit is the licence condition, not a nicety.
                    body = _req("GET", f"/wp/v2/posts/{post['id']}?_fields=content")
                    content = body["content"]["rendered"]
                    if "image-credit" not in content:
                        _req("POST", f"/wp/v2/posts/{post['id']}",
                             {"content": content + sourced.attribution_html()})
            else:
                media_id = upload(render_card(title, label), f"art-{post['id']}-card",
                                  title, title)
            _req("POST", f"/wp/v2/posts/{post['id']}", {"featured_media": media_id})
            done += 1
            log(f"  set {media_id} on #{post['id']}")
        except Exception as e:
            failed += 1
            log(f"  [ERR] #{post['id']}: {e}")
    log(f"\nAssigned {done}, failed {failed}.")


if __name__ == "__main__":
    main()
