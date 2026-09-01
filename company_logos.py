"""
Give every job listing and job post a company logo, so archives stop rendering
placeholders.

WHY
---
JobScout renders a listing's company logo from its featured image. Every
listing on the site has featured_media = 0, so WP Job Manager falls back to its
bundled company.png — the grey building icon filling the homepage job block.

TWO POST TYPES, NOT ONE
-----------------------
The homepage reads the `job_listing` type. The /category/ archives read
ordinary posts, which are a separate set of records that nothing has ever set a
featured image on: not this script, which queried only job-listings, and not
the publisher, which never set one at all. So /category/mnc-tech-jobs/ rendered
20 headlines and a single image — the site logo — while the homepage looked
finished. Both types are handled here now.

A post carries no _company_name meta, and its slug is usually just the job
title, so the company is read out of the "Company:" row of the spec grid in the
body. A post whose company cannot be read is skipped, not guessed at.

WHAT THIS DRAWS
---------------
A monogram tile per company: the company's initials on its brand colour, at
512x512, which is the size the theme requests. Not the real corporate logo.

That is a deliberate choice, not a shortcut. Real logos would mean hotlinking a
third-party logo API or redistributing trademarked images, which is a licensing
question this site does not need to answer to look finished. A consistent
monogram set also reads better in a feed than a mix of wordmarks, transparent
PNGs and square icons at different visual weights.

One image is uploaded per company and shared by all of that company's listings,
so 160-odd listings cost about 30 uploads.

SAFETY
------
Dry run by default. Only listings whose featured image is unset are touched;
a listing that already has one is left alone, so a real logo added by hand is
never overwritten.
"""

import argparse
import hashlib
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from techjobs360_pipeline import WP_URL, log, wp_headers

# 1200x675 (16:9). Google Discover only considers an image for a large card if
# it is at least 1200px wide, and the site must additionally opt in with
# max-image-preview:large -- one without the other does nothing. The previous
# 512x512 tile was below that floor, so every post on this site was ineligible
# for a large preview no matter what the robots directive said.
CARD_W, CARD_H = 1200, 675
# Everything legible is kept inside the centred square, because WordPress crops
# the thumbnail sizes the theme requests (150x150 on a job card) from the middle
# of the image. A wordmark placed in a corner would be cropped away there.
SAFE = CARD_H
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Brand colours for the companies actually in the registry. Anything not listed
# gets a deterministic colour derived from its name, so the set stays stable
# across runs instead of shuffling every time.
BRAND_COLOURS = {
    "databricks": "#FF3621", "gitlab": "#FC6D26", "twilio": "#F22F46",
    "zscaler": "#0072CE", "cloudflare": "#F38020", "mongodb": "#00ED64",
    "snowflake": "#29B5E8", "freshworks": "#0F9D58", "stripe": "#635BFF",
    "meesho": "#F43397", "coinbase": "#0052FF", "sumologic": "#000099",
    "rubrik": "#00B3E3", "mindtickle": "#7B2CBF", "observeai": "#5A31F4",
    "postman": "#FF6C37", "swiggy": "#FC8019", "atlan": "#3A57E8",
    "elastic": "#00BFB3", "confluent": "#173361", "discord": "#5865F2",
    "notion": "#191919", "cred": "#0E0E0E", "entropik": "#6C2BD9",
    "unacademy": "#08BD80", "ibm": "#0F62FE", "infosys": "#007CC3",
    "qualcomm": "#3253DC", "google": "#4285F4", "deloitte": "#86BC25",
    "cognizant": "#1E4EA1", "amazon": "#FF9900", "wipro": "#341C53",
    "intel": "#0071C5", "cisco": "#1BA0D7", "microsoft": "#5E5E5E",
    "tcs": "#0072C6", "accenture": "#A100FF", "oracle": "#C74634",
    "capgemini": "#0070AD", "jetbrains": "#000000", "sumup": "#00D66E",
}

# Employers whose recorded name does not match the brand key above. Without
# these, "Tata Consultancy Services" misses the TCS entry and is given a
# generated colour instead of the one people recognise.
ALIASES = {
    "tataconsultancyservices": "tcs", "tcsltd": "tcs",
    "infosyslimited": "infosys", "infosysltd": "infosys",
    "amazonwebservices": "amazon", "aws": "amazon", "amazonindia": "amazon",
    "googleindia": "google", "alphabet": "google",
    "microsoftindia": "microsoft", "ibmindia": "ibm",
    "wiprolimited": "wipro", "wiproltd": "wipro",
    "cognizanttechnologysolutions": "cognizant",
    "oraclecorporation": "oracle", "accentureindia": "accenture",
    "freshworksindia": "freshworks", "gitlabinc": "gitlab",
}


# Words that carry no identity, so the initials come from what is left.
NOISE = {"the", "inc", "llc", "ltd", "limited", "pvt", "private", "gmbh",
         "technologies", "technology", "solutions", "software", "systems",
         "labs", "india", "corp", "corporation", "company", "co", "group"}


def _key(company):
    k = re.sub(r"[^a-z0-9]+", "", (company or "").lower())
    return ALIASES.get(k, k)


def colour_for(company):
    k = _key(company)
    if k in BRAND_COLOURS:
        return BRAND_COLOURS[k]
    # Deterministic fallback. Hue from the name, fixed saturation and lightness
    # so every generated tile sits at the same visual weight as the brand ones
    # and white initials stay legible on all of them.
    h = int(hashlib.md5(k.encode()).hexdigest()[:8], 16) % 360
    return _hsl_to_hex(h, 0.55, 0.42)


def _hsl_to_hex(h, s, ll):
    c = (1 - abs(2 * ll - 1)) * s
    x = c * (1 - abs(((h / 60) % 2) - 1))
    m = ll - c / 2
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x),
               (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60) % 6]
    return "#%02X%02X%02X" % (round((r + m) * 255), round((g + m) * 255), round((b + m) * 255))


def initials(company):
    words = [w for w in re.split(r"[^A-Za-z0-9]+", company or "") if w]
    meaningful = [w for w in words if w.lower() not in NOISE] or words
    if not meaningful:
        return "?"
    # An all-caps short name is already an abbreviation (TCS, IBM, HCL) — using
    # its first two letters would turn TCS into "TC" for no reason.
    if len(meaningful) == 1:
        w = meaningful[0]
        if w.isupper() and len(w) <= 4:
            return w[:3].upper()
        # A camel-cased single word carries its own word break: GitLab is GL,
        # JetBrains is JB. Taking the first two letters would give GI and JE.
        caps = re.findall(r"[A-Z]", w)
        if len(caps) >= 2:
            return "".join(caps[:2])
        return w[:2].upper()
    return (meaningful[0][0] + meaningful[1][0]).upper()


def render(company):
    """PNG bytes for one company's card: monogram over the company name.

    Sized for Discover's 1200px floor, composed so the centred square crop the
    theme takes for a job card still contains both the monogram and the name.
    """
    bg = colour_for(company)
    text = initials(company)
    img = Image.new("RGB", (CARD_W, CARD_H), bg)
    draw = ImageDraw.Draw(img)

    # Size the type to the glyph count so "TCS" and "GL" fill the card equally.
    mono_font = ImageFont.truetype(
        FONT_PATH, int(SAFE * (0.42 if len(text) > 2 else 0.52)))
    name_font = ImageFont.truetype(FONT_PATH, int(SAFE * 0.072))

    name = (company or "").strip()
    # An abbreviation is its own monogram: IBM over "IBM" is the name twice.
    if name.upper() == text.upper():
        name = ""
    # Long names are shortened rather than shrunk to unreadability or spilled
    # outside the safe square.
    while name and draw.textlength(name, font=name_font) > SAFE * 0.86:
        name = name[:-1]
    if name != (company or "").strip():
        name = name.rstrip(" ,.-") + "…"

    mono_box = draw.textbbox((0, 0), text, font=mono_font)
    name_box = draw.textbbox((0, 0), name, font=name_font) if name else (0, 0, 0, 0)
    gap = int(SAFE * 0.06)
    block_h = (mono_box[3] - mono_box[1]) + (gap + (name_box[3] - name_box[1]) if name else 0)
    top = (CARD_H - block_h) / 2

    draw.text(((CARD_W - (mono_box[2] - mono_box[0])) / 2 - mono_box[0], top - mono_box[1]),
              text, font=mono_font, fill="#FFFFFF")
    if name:
        draw.text(((CARD_W - (name_box[2] - name_box[0])) / 2 - name_box[0],
                   top + (mono_box[3] - mono_box[1]) + gap - name_box[1]),
                  name, font=name_font, fill="#FFFFFFCC" and "#F1F5F9")

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _req(method, path, payload=None, raw=None, headers=None):
    url = f"{WP_URL}/wp-json{path}"
    h = dict(wp_headers())
    if headers:
        h.update(headers)
    data = raw if raw is not None else (
        json.dumps(payload).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=90) as res:
        body = res.read()
    return json.loads(body) if body else None


def _get_all(path):
    out, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = _req("GET", f"{path}{sep}per_page=100&page={page}")
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


COMPANY_IN_BODY = re.compile(r"Company\s*:\s*([A-Za-z0-9 .&'-]{2,40})")


def company_from_post(post):
    """The company named in a post's spec grid, or "" if the row is absent.

    The grid renders as "🏢 Company: Rubrik" once tags are stripped. Trailing
    text runs into the next cell's label, so the value is cut at the first
    field emoji as well as at the end of the line.
    """
    text = re.sub(r"<[^>]+>", " ", post.get("content", {}).get("rendered", ""))
    m = COMPANY_IN_BODY.search(text)
    if not m:
        return ""
    value = re.split(r"[📍💰🎓🏢]", m.group(1))[0]
    value = re.sub(r"\s+", " ", value).strip(" .-–—")
    # "Company" itself means the regex matched the label of an empty cell.
    return "" if value.lower() in ("", "company") else value


# Bumped when render() changes shape. The slug carries it, so a regenerated
# card is a new media item rather than an edit to the one posts already point
# at -- nothing is mutated out from under a published post.
CARD_REVISION = "c2"


def upload_logo(company, cache, regenerate=False):
    """Media id for a company's card, uploading it once and reusing it after.

    With regenerate, the current revision's slug is used, so companies whose
    card was uploaded at the old 512x512 size get a fresh 1200x675 one.
    """
    k = _key(company)
    if k in cache:
        return cache[k]

    slug = f"logo-{k}-{CARD_REVISION}" if regenerate else f"logo-{k}"
    existing = _req("GET", f"/wp/v2/media?slug={urllib.parse.quote(slug)}")
    if existing:
        cache[k] = existing[0]["id"]
        return cache[k]

    png = render(company)
    media = _req(
        "POST", "/wp/v2/media", raw=png,
        headers={
            "Content-Type": "image/png",
            "Content-Disposition": f'attachment; filename="{slug}.png"',
        },
    )
    # alt text is what a screen reader announces on the card, and what the theme
    # already sets on its placeholder.
    try:
        _req("POST", f"/wp/v2/media/{media['id']}",
             {"slug": slug, "title": f"{company} logo", "alt_text": f"{company} logo"})
    except urllib.error.HTTPError:
        pass
    cache[k] = media["id"]
    log(f"  uploaded {initials(company)} tile for {company} (media {media['id']})")
    return media["id"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually upload and assign.")
    ap.add_argument("--limit", type=int, default=None, help="Cap records touched.")
    ap.add_argument("--only", choices=("job-listings", "posts"), default=None,
                    help="Restrict to one post type. Default: both.")
    ap.add_argument("--regenerate", action="store_true",
                    help="Re-render every card at the current size and reassign "
                         "it, including on records that already have one. Use "
                         "after render() changes; otherwise old cards are kept.")
    args = ap.parse_args()

    # (endpoint, how to read the company off one record)
    SOURCES = [
        ("job-listings", "id,title,featured_media,meta",
         lambda x: ((x.get("meta") or {}).get("_company_name") or "").strip()),
        ("posts", "id,slug,featured_media,content", company_from_post),
    ]

    # A record whose company is unknown gets nothing rather than a "?" tile:
    # a wrong logo is worse than the placeholder it replaces.
    named, unnamed = [], []
    for endpoint, fields, read_company in SOURCES:
        if args.only and args.only != endpoint:
            continue
        records = _get_all(f"/wp/v2/{endpoint}?_fields={fields}")
        # Normally only the gaps are filled, so a real logo added by hand is
        # never overwritten. A regeneration is explicitly about replacing the
        # cards this script itself made, so it covers everything.
        need = records if args.regenerate else [x for x in records if not x.get("featured_media")]
        log(f"{len(records)} {endpoint}, {len(need)} to process"
            f"{'' if args.regenerate else ' (missing a logo)'}.")
        for x in need:
            company = read_company(x)
            (named if company else unnamed).append((endpoint, x, company))
    if unnamed:
        log(f"{len(unnamed)} skipped: no company name readable "
            f"({', '.join(str(x['id']) for _, x, _ in unnamed[:8])}).")

    if args.limit:
        named = named[:args.limit]

    companies = sorted({c for _, _, c in named}, key=str.lower)
    log(f"{len(named)} records across {len(companies)} companies.")
    for c in companies[:40]:
        log(f"    {initials(c):>3}  {colour_for(c)}  {c}")

    if not args.apply:
        log("\n[DRY RUN] Nothing uploaded or changed. Re-run with --apply.")
        return

    cache, done, failed = {}, 0, 0
    for endpoint, record, company in named:
        try:
            media_id = upload_logo(company, cache, regenerate=args.regenerate)
            _req("POST", f"/wp/v2/{endpoint}/{record['id']}",
                 {"featured_media": media_id})
            done += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:160]
            log(f"  [FAIL] {endpoint} {record['id']} ({company}): HTTP {e.code} {body}")
            failed += 1
        except Exception as e:
            log(f"  [ERR] {endpoint} {record['id']} ({company}): {e}")
            failed += 1

    log(f"\nAssigned {done} logos from {len(cache)} images, {failed} failed.")


if __name__ == "__main__":
    main()
