"""
Real employer logos for job cards, one square image per company.

WHY
---
Jobs imported from LinkedIn show the employer's real logo on /jobs/ (Visteon,
Salexi, Shaw...). Every other card shows either a letter tile (the category
pages) or a 150px crop of the 1200x675 Discover hero card, where the logo is a
small mark on dark navy. Arun asked for real logos everywhere (2026-11-17).

WHERE A LOGO COMES FROM (first hit wins)
----------------------------------------
1. A real logo the site already has: a job listing imported with the company's
   LinkedIn logo (media file named logo-<company>.jpg).
2. The employer's own Ashby board, which publishes a square logo for exactly
   this purpose.
3. The company website's icon (Google's favicon service, 256px), but only for
   a domain listed in DOMAINS below or in the Discover brand registry. Domains
   are never guessed from the name: "boschgroup.com" is not Bosch, and a wrong
   logo is worse than a letter tile.
4. The employer's Lever or Greenhouse board logo.
No hit: nothing is uploaded and the card keeps its letter tile.

WHAT IT WRITES
--------------
A 256x256 PNG on white per company, uploaded once with the media slug
tj360-logo-<key> (key = company name, lowercase, letters and digits only).
snippets/category_job_cards.php looks logos up by that slug. No post or job
listing is edited: featured images stay as they are, because they are the
1200px cards Google Discover needs.

Dry run by default: lists what it would upload and from where.
"""

import argparse
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageChops

from ats_scraper import display_name, load_registry
from company_logos import _get_all, _req
from techjobs360_pipeline import log

try:
    from generate_discover_brand_logo import BRAND_REGISTRY
except Exception:  # the hero generator is optional here
    BRAND_REGISTRY = {}

SIZE = 256
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

# Company key -> website domain, for the favicon source. Only domains known to
# be right; a company missing here simply skips that source.
DOMAINS = {
    "okta": "okta.com", "databricks": "databricks.com", "pinterest": "pinterest.com",
    "zscaler": "zscaler.com", "tekion": "tekion.com", "mongodb": "mongodb.com",
    "supabase": "supabase.com", "cloudflare": "cloudflare.com", "sarvam": "sarvam.ai",
    "gitlab": "gitlab.com", "samsara": "samsara.com", "stripe": "stripe.com",
    "fivetran": "fivetran.com", "rubrik": "rubrik.com", "toast": "toasttab.com",
    "druva": "druva.com", "instawork": "instawork.com", "coinbase": "coinbase.com",
    "twilio": "twilio.com", "agoda": "agoda.com", "glance": "glance.com",
    "6sense": "6sense.com", "inmobi": "inmobi.com", "postman": "postman.com",
    "sumologic": "sumologic.com", "dropbox": "dropbox.com", "observeai": "observe.ai",
    "elastic": "elastic.co", "discord": "discord.com", "newrelic": "newrelic.com",
    "squarespace": "squarespace.com", "asana": "asana.com", "lyft": "lyft.com",
    "instacart": "instacart.com", "cresta": "cresta.com", "connectwise": "connectwise.com",
    "postscript": "postscript.io", "openai": "openai.com", "posthog": "posthog.com",
    "snowflake": "snowflake.com", "confluent": "confluent.io", "atlan": "atlan.com",
    "notion": "notion.so", "polymarket": "polymarket.com", "illumio": "illumio.com",
    "baseten": "baseten.co", "skyflow": "skyflow.com", "xero": "xero.com",
    "spruceid": "spruceid.com", "freshworks": "freshworks.com",
    "servicenow": "servicenow.com", "swiggy": "swiggy.com", "entropik": "entropik.io",
    "wabtec": "wabteccorp.com", "boschgroup": "bosch.com", "bosch": "bosch.com",
    "unacademy": "unacademy.com", "meesho": "meesho.com", "paytm": "paytm.com",
    "mindtickle": "mindtickle.com", "fampay": "fampay.in", "includedhealth": "includedhealth.com",
    "linkedin": "linkedin.com", "cred": "cred.club", "slice": "sliceit.com",
    "rightwayhealthcare": "rightwayhealthcare.com", "houserx": "houserx.com",
    # Workday employers (ats_companies.json)
    "nvidia": "nvidia.com", "adobe": "adobe.com", "salesforce": "salesforce.com",
    "intel": "intel.com", "walmartglobaltech": "walmart.com", "paypal": "paypal.com",
    "mastercard": "mastercard.com", "delltechnologies": "dell.com", "hp": "hp.com",
    "target": "target.com", "micron": "micron.com", "analogdevices": "analog.com",
    "nxpsemiconductors": "nxp.com", "telstra": "telstra.com", "autodesk": "autodesk.com",
    "workday": "workday.com", "thomsonreuters": "thomsonreuters.com", "philips": "philips.com",
    "ciena": "ciena.com", "amd": "amd.com", "kla": "kla.com",
    "appliedmaterials": "appliedmaterials.com", "lamresearch": "lamresearch.com",
    "cadence": "cadence.com", "broadcom": "broadcom.com", "westerndigital": "westerndigital.com",
    "medtronic": "medtronic.com", "stryker": "stryker.com",
}

# A job listing whose featured image is one of these is showing the company's
# real logo (imported from LinkedIn). logo-ph-* are placeholders, discover-hero-*
# are the generated Discover cards, and logo-<key>.png are company_logos.py tiles.
REAL_LOGO_FILE = re.compile(r"/logo-(?!ph-)[a-z0-9-]+\.(?:jpe?g|webp)$", re.I)


def key_for(company):
    """Same rule as tj360_logo_key() in snippets/category_job_cards.php."""
    return re.sub(r"[^a-z0-9]+", "", (company or "").lower())


def _fetch(url, timeout=20):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.read()
    except Exception:
        return None


def square_png(data):
    """Raw image bytes -> 256x256 PNG of the logo centred on white, or None.

    Rejects images too small to look sharp, and logos that vanish on white
    (a white mark on a transparent background).
    """
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    if max(im.size) < 64:
        return None
    im = im.convert("RGBA")
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    white.alpha_composite(im)
    im = white.convert("RGB")
    # Trim the white margin so every logo fills its tile the same way.
    diff = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255)))
    bbox = diff.convert("L").point(lambda p: 255 if p > 16 else 0).getbbox()
    if not bbox:
        return None
    im = im.crop(bbox)
    w, h = im.size
    side = int(max(w, h) * 1.2)
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(im, ((side - w) // 2, (side - h) // 2))
    canvas = canvas.resize((SIZE, SIZE), Image.LANCZOS)
    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _board_html(ats, token):
    url = {
        "ashby": f"https://jobs.ashbyhq.com/{token}",
        "lever": f"https://jobs.lever.co/{token}",
        "greenhouse": f"https://job-boards.greenhouse.io/{token}",
    }.get(ats)
    data = _fetch(url) if url else None
    return data.decode("utf-8", errors="replace") if data else ""


def ashby_logo(token):
    m = re.search(r'"logoSquareImageUrl"\s*:\s*"(https:[^"]+)"', _board_html("ashby", token))
    return m.group(1) if m else None


def board_logo(ats, token):
    page = _board_html(ats, token)
    if ats == "lever":
        m = re.search(r'src="(https://lever-client-logos[^"]+)"', page)
    elif ats == "greenhouse":
        m = re.search(r'src="(https://[^"]*greenhouse\.io/external_greenhouse_job_boards/logos/[^"]+)"', page)
    else:
        m = None
    return m.group(1).replace("&amp;", "&") if m else None


def favicon_url(domain):
    return f"https://www.google.com/s2/favicons?domain={urllib.parse.quote(domain)}&sz=256"


def domain_for(key):
    if key in DOMAINS:
        return DOMAINS[key]
    cfg = BRAND_REGISTRY.get(key)
    return cfg.get("domain") if cfg else None


def site_linkedin_logos():
    """Company key -> URL of a real logo some job listing on the site already uses."""
    listings = _get_all("/wp/v2/job-listings?_fields=id,featured_media,meta")
    by_media = {}
    for x in listings:
        name = ((x.get("meta") or {}).get("_company_name") or "").strip()
        if x.get("featured_media") and name:
            by_media.setdefault(x["featured_media"], name)
    found = {}
    ids = list(by_media)
    for i in range(0, len(ids), 100):
        chunk = ",".join(str(n) for n in ids[i:i + 100])
        for m in _req("GET", f"/wp/v2/media?include={chunk}&per_page=100&_fields=id,source_url") or []:
            url = m.get("source_url") or ""
            if REAL_LOGO_FILE.search(url):
                found.setdefault(key_for(by_media[m["id"]]), (by_media[m["id"]], url))
    companies = {key_for(n): n for n in by_media.values()}
    return found, companies


def existing_slugs(keys):
    have = set()
    keys = list(keys)
    for i in range(0, len(keys), 40):
        slugs = ",".join(f"tj360-logo-{k}" for k in keys[i:i + 40])
        for m in _req("GET", f"/wp/v2/media?slug={slugs}&per_page=100&_fields=slug") or []:
            have.add(m["slug"])
    return have


def upload(key, company, png):
    slug = f"tj360-logo-{key}"
    media = _req("POST", "/wp/v2/media", raw=png, headers={
        "Content-Type": "image/png",
        "Content-Disposition": f'attachment; filename="{slug}.png"',
    })
    _req("POST", f"/wp/v2/media/{media['id']}",
         {"slug": slug, "title": f"{company} logo", "alt_text": f"{company} logo"})
    return media["id"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Upload the logos.")
    ap.add_argument("--limit", type=int, default=80, help="Max new logos per run.")
    ap.add_argument("--refresh", action="store_true",
                    help="Also re-check companies that already have a logo (no re-upload).")
    args = ap.parse_args()

    linkedin, site_companies = site_linkedin_logos()
    registry = {}
    for e in load_registry():
        token = e.get("token") or e.get("name")
        name = e.get("display_name") or display_name(e.get("name") or token)
        registry[key_for(name)] = (name, e.get("ats"), token)

    names = dict(site_companies)
    names.update({k: v[0] for k, v in registry.items()})
    names.update({k: v[0] for k, v in linkedin.items()})
    have = set() if args.refresh else existing_slugs(names)
    todo = sorted(k for k in names if k and f"tj360-logo-{k}" not in have)
    log(f"{len(names)} companies, {len(names) - len(todo)} already have a logo, {len(todo)} to look up.")

    done = missed = 0
    for k in todo:
        if done >= args.limit:
            log(f"Stopping at --limit {args.limit}; the rest run next time.")
            break
        company = names[k]
        ats, token = (registry.get(k) or (None, None, None))[1:]
        candidates = []
        if k in linkedin:
            candidates.append(("site logo", linkedin[k][1]))
        if ats == "ashby":
            candidates.append(("ashby board", lambda t=token: ashby_logo(t)))
        if domain_for(k):
            candidates.append((f"icon of {domain_for(k)}", favicon_url(domain_for(k))))
        if ats in ("lever", "greenhouse"):
            candidates.append((f"{ats} board", lambda a=ats, t=token: board_logo(a, t)))

        png, source = None, None
        for label, url in candidates:
            url = url() if callable(url) else url
            png = square_png(_fetch(url)) if url else None
            if png:
                source = label
                break
        if not png:
            missed += 1
            continue
        if not args.apply:
            log(f"  [DRY] {company:40.40} <- {source}")
            done += 1
            continue
        try:
            mid = upload(k, company, png)
            log(f"  {company:40.40} <- {source} (media {mid})")
            done += 1
        except urllib.error.HTTPError as e:
            log(f"  [FAIL] {company}: HTTP {e.code} {e.read()[:120]!r}")
        except Exception as e:
            log(f"  [ERR] {company}: {e}")

    log(f"\n{done} logos {'uploaded' if args.apply else 'found'}, "
        f"{missed} companies with no usable logo (they keep the letter tile).")
    if not args.apply:
        log("[DRY RUN] Nothing uploaded. Re-run with --apply.")


if __name__ == "__main__":
    main()
