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
3. The company website's own icon (the largest apple-touch-icon / icon its
   homepage declares), then Google's copy of it (favicon service), but only
   for a domain listed in DOMAINS below, in the Discover brand registry, or
   given by the company's own job listing: its website, else its apply link
   when that is on the employer's own site (not a job board or ATS) and the
   domain looks like the company's name (terac.com for Terac).
   Domains are never guessed from the name: "boschgroup.com" is not Bosch, and
   a wrong logo is worse than a letter tile.
4. The employer's Lever or Greenhouse board logo.
No hit: nothing is uploaded and the card keeps its letter tile.

WORDMARKS
---------
The homepage shows logos in a 46px square. A long wordmark (Danaher's name
beside its symbol) shrinks there to a sliver about 39x6 px. So a logo whose
mark is more than 2.5x wider than tall is held back while the other sources
get their turn for a square icon. If none has one, the wordmark is made
readable: its symbol cut out when it has one standing apart from the name
(Danaher's oval, Canadian Solar's sun), else the company's initials on the
brand's own colour (Thermo Fisher: "TF" in its red). Each run also fixes up
to --fix-limit wordmark logos uploaded before this rule.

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
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageChops, ImageDraw, ImageFont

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
    # Remote AI work platforms (remote_ai_jobs.py)
    "mercor": "mercor.com", "micro1": "micro1.ai", "ethos": "askethos.com", "begun": "begun.com", "g2i": "g2i.co",
    # Workday employers (ats_companies.json)
    "nvidia": "nvidia.com", "adobe": "adobe.com", "salesforce": "salesforce.com",
    "intel": "intel.com", "paypal": "paypal.com",
    "mastercard": "mastercard.com", "hp": "hp.com",
    "target": "target.com", "micron": "micron.com", "analogdevices": "analog.com",
    "telstra": "telstra.com", "autodesk": "autodesk.com",
    "alignerr": "alignerr.com", "mercor": "mercor.com", "ethos": "askethos.com", "micro1": "micro1.ai", "workday": "workday.com", "handshakeai": "joinhandshake.com", "handshake": "joinhandshake.com", "thomsonreuters": "thomsonreuters.com", "philips": "philips.com",
    "ciena": "ciena.com", "kla": "kla.com",
    "appliedmaterials": "appliedmaterials.com", 
    "cadence": "cadence.com", "broadcom": "broadcom.com", 
    "medtronic": "medtronic.com", "stryker": "stryker.com",
}

# Core-engineering employers (Dec 2026). Domains are the companies' own sites.
DOMAINS.update({
    "caterpillar": "caterpillar.com", "kbr": "kbr.com", "generalmotors": "gm.com", "gm": "gm.com",
    "gevernova": "gevernova.com", "bakerhughes": "bakerhughes.com", "wsp": "wsp.com", "slb": "slb.com",
    "burnsmcdonnell": "burnsmcd.com", "blackveatch": "bv.com", "philips": "philips.com",
    "cummins": "cummins.com", "johnsoncontrols": "johnsoncontrols.com", "honeywell": "honeywell.com",
    "carrier": "carrier.com", "danaher": "danaher.com", "thermofisher": "thermofisher.com",
    "aptiv": "aptiv.com", "magna": "magna.com",
    # Dover Corporation (pumps, process, climate). Not dover.com: that is Dover, a
    # recruiting-software startup, whose green "D" showed on every Dover job (Arun, 16 Dec 2026).
    "dover": "dovercorporation.com", "rockwellautomation": "rockwellautomation.com",
    "3m": "3m.com", "schneiderelectric": "se.com", "parker": "parker.com", "parkerhannifin": "parker.com",
    "ford": "ford.com", "tesla": "tesla.com", "volvogroup": "volvogroup.com", "volvo": "volvogroup.com",
    "linde": "linde.com", "emerson": "emerson.com", "eaton": "eaton.com", "deere": "deere.com",
    "johndeere": "deere.com", "jacobs": "jacobs.com", "aecom": "aecom.com", "fluor": "fluor.com",
    "worley": "worley.com", "arcadis": "arcadis.com", "teconnectivity": "te.com", "marutee": "marutee.com",
    "applieddmaterials": "appliedmaterials.com", "mahindra": "mahindra.com", "tatamotors": "tatamotors.com",
    "ashokleyland": "ashokleyland.com", "kirloskar": "kirloskar.com", "grundfos": "grundfos.com",
    "xylem": "xylem.com", "weir": "global.weir", "sulzer": "sulzer.com", "flowserve": "flowserve.com",
    # 2 Dec 2026: companies with the most jobs on the site and no real logo yet.
    "thermofisherscientific": "thermofisher.com", "honeywellaerospace": "honeywell.com",
    "eurofins": "eurofins.com", "nebius": "nebius.com", "prolific": "prolific.com",
    "jpmorganchaseco": "jpmorganchase.com", "dtcc": "dtcc.com", "csbbank": "csb.co.in",
    "nielseniq": "nielseniq.com", "americanexpress": "americanexpress.com", "akamai": "akamai.com",
    "levistraussco": "levistrauss.com", "atlassian": "atlassian.com", "deliveroo": "deliveroo.co.uk",
    "exl": "exlservice.com", "oracle": "oracle.com", "keysighttechnologiesinc": "keysight.com",
    "keysight": "keysight.com", "fortive": "fortive.com", "kyndryl": "kyndryl.com", "shure": "shure.com",
    "transunion": "transunion.com", "zoom": "zoom.com", "boeing": "boeing.com", "axon": "axon.com",
    "kraken": "kraken.com", "valeo": "valeo.com", "trainline": "thetrainline.com",
    "elevenlabs": "elevenlabs.io", "snorkelai": "snorkel.ai", "macquariegroup": "macquarie.com",
    "jefferies": "jefferies.com", "odoo": "odoo.com", "signify": "signify.com",
    "spglobal": "spglobal.com", "irissoftware": "irissoftware.com", "rubrikjobboard": "rubrik.com",
    "hitachienergy": "hitachienergy.com", "gevernova": "gevernova.com", "philips": "philips.com",
    "stryker": "stryker.com", "bakerhughes": "bakerhughes.com", "cadence": "cadence.com",
})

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


def square_png(data, min_size=64):
    """Raw image bytes -> 256x256 PNG of the logo centred on white, or None.

    Rejects images too small to look sharp, and logos that vanish on white
    (a white mark on a transparent background).
    """
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    if max(im.size) < min_size:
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


# A logo whose mark is this many times wider than tall is a wordmark: in a
# square card tile it shrinks to a sliver (Danaher's was 126x20 px inside 150,
# about 47x7 on the card). A square icon of the same brand reads at any size.
WIDE = 2.5


def ink_aspect(data):
    """Width / height of the inked part of an image on white; 0 if unreadable."""
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return 0
    diff = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255)))
    box = diff.convert("L").point(lambda p: 255 if p > 16 else 0).getbbox()
    if not box:
        return 0
    return (box[2] - box[0]) / max(box[3] - box[1], 1)


def _on_white(data):
    """Raw image bytes -> RGB image on white, or None."""
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    im = im.convert("RGBA")
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    white.alpha_composite(im)
    return white.convert("RGB")


def leading_symbol(data):
    """The brand symbol at the front of a wordmark, as PNG bytes, or None.

    Danaher's blue oval and Canadian Solar's sun stand apart from the name, are
    much taller than its letters and roughly square: cut out, they are the
    brand's own mark and read at card size. An ordinary first letter is not
    taken (the "T" of Thermo Fisher sits 1px from the "h"; spaced capitals are
    all one height).
    """
    im = _on_white(data)
    if im is None:
        return None
    mask = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).convert("L").point(lambda p: 255 if p > 40 else 0)
    box = mask.getbbox()
    if not box:
        return None
    im, mask = im.crop(box), mask.crop(box)
    W, H = mask.size
    runs, x = [], 0
    while x < W:  # columns with ink, grouped into separate shapes
        if mask.crop((x, 0, x + 1, H)).getbbox():
            start = x
            while x < W and mask.crop((x, 0, x + 1, H)).getbbox():
                x += 1
            b = mask.crop((start, 0, x, H)).getbbox()
            runs.append((start, x, b[1], b[3]))
        else:
            x += 1
    if len(runs) < 2:
        return None
    s0, e0, y0, y1 = runs[0]
    w, h = e0 - s0, y1 - y0
    gap = runs[1][0] - e0
    letters = max(r[3] - r[2] for r in runs[1:4])
    if gap < max(3, 0.025 * W) or h < 1.3 * letters or w < 0.12 * W or not 0.5 <= w / max(h, 1) <= 2.2:
        return None
    buf = io.BytesIO()
    im.crop((s0, y0, e0, y1)).save(buf, format="PNG")
    return buf.getvalue()


_SUFFIXES = {"inc", "ltd", "llc", "llp", "plc", "gmbh", "spa", "srl", "sa", "ag", "se", "bv", "nv", "co",
             "corp", "corporation", "company", "limited", "group", "holdings", "pvt", "private", "the", "and", "of"}


def monogram(company, wordmark):
    """Initials on the brand's own colour (taken from its wordmark), PNG bytes.

    For a lettering-only wordmark such as Thermo Fisher's, which no square tile
    can show legibly: "TF" in Thermo Fisher red reads at card size, the way a
    letter avatar does.
    """
    words = [w for w in re.findall(r"[A-Za-z0-9]+", company or "") if w.lower() not in _SUFFIXES]
    initials = "".join(w[0] for w in words[:2]).upper() or "?"
    colour = (30, 41, 59)
    im = _on_white(wordmark)
    if im is not None:  # the most common strongly coloured ink, else the most common dark ink
        counts = {}
        for r, g, b in im.convert("RGB").resize((128, 128)).getdata():
            if min(r, g, b) > 225:
                continue
            q = (r // 16 * 16, g // 16 * 16, b // 16 * 16)
            chroma = max(q) - min(q)
            counts[q] = counts.get(q, 0) + (4 if chroma > 60 else 1)
        if counts:
            colour = max(counts, key=counts.get)
    luma = 0.299 * colour[0] + 0.587 * colour[1] + 0.114 * colour[2]
    ink = (255, 255, 255) if luma < 170 else (15, 23, 42)
    tile = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    draw = ImageDraw.Draw(tile)
    draw.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=36, fill=colour)
    size = 128 if len(initials) == 1 else 104
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        font = ImageFont.load_default(size=size)
    l, t, r, b = draw.textbbox((0, 0), initials, font=font)
    draw.text(((SIZE - (r - l)) / 2 - l, (SIZE - (b - t)) / 2 - t), initials, font=font, fill=ink)
    buf = io.BytesIO()
    tile.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def readable(company, label, raw):
    """A wordmark made readable at card size: its symbol if it has one, else initials."""
    sym = leading_symbol(raw)
    sq = square_png(sym, 24) if sym else None
    if sq and ink_aspect(sq) < WIDE:
        return sq, f"{label} (symbol cut from its wordmark)"
    return monogram(company, raw), f"{label} (wordmark has no symbol: initials in its colour)"


def first_logo(candidates, company=""):
    """(png, label) of the first usable logo that reads at card size.

    A wordmark is held back while later sources (site icons) get their turn;
    if none of them gives a square mark, the first wordmark is made readable
    (its symbol, else initials in its colour).
    """
    wordmark = None
    for label, url, *minimum in candidates:
        url = url() if callable(url) else url
        raw = _fetch(url) if url else None
        png = square_png(raw, *minimum) if raw else None
        if not png:
            continue
        if ink_aspect(png) < WIDE:
            return png, label
        wordmark = wordmark or (label, raw)
    if wordmark:
        return readable(company, *wordmark)
    return None, None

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


_ICON_LINK = re.compile(r"<link\b[^>]*>", re.I)


def site_icon_url(domain):
    """The largest icon the company's own homepage declares (apple-touch-icon etc.)."""
    for base in (f"https://www.{domain}", f"https://{domain}"):
        page = _fetch(base + "/", timeout=15)
        if not page:
            continue
        best = None
        for tag in _ICON_LINK.findall(page.decode("utf-8", errors="replace")[:200000]):
            rel = (re.search(r'rel=["\']([^"\']+)', tag, re.I) or [None, ""])[1].lower()
            href = (re.search(r'href=["\']([^"\']+)', tag, re.I) or [None, ""])[1]
            if "icon" not in rel or not href or href.lower().endswith(".svg") or href.startswith("data:"):
                continue
            size = re.search(r'sizes=["\'](\d+)x\d+', tag, re.I)
            n = int(size.group(1)) if size else (180 if "apple-touch" in rel else 32)
            if not best or n > best[0]:
                best = (n, urllib.parse.urljoin(base + "/", href.replace("&amp;", "&")))
        if best and best[0] >= 120:
            return best[1]
        return base + "/apple-touch-icon.png"
    return None


def wikidata_logo_url(company, domain):
    """The company's logo from Wikidata (P154), only when its official website (P856) is `domain`.

    Added 22 Nov 2026: most employers' homepages refuse a script and Google's
    icon is 32px for many of them, so 127 of 133 companies kept the dark card.
    Wikidata's logo is the real artwork; Commons renders it to PNG at any width.
    The website check keeps the rule above: a logo is never guessed from a name.
    """
    ids = []
    # First by the website itself: items whose official website (P856) is this
    # domain, in the spellings Wikidata uses. Precise, and finds "Cadence
    # Design Systems" for cadence.com where a name search for "Cadence" does not.
    bare = domain.lower().removeprefix("www.")
    for site in (f"https://www.{bare}/", f"https://www.{bare}", f"https://{bare}/", f"https://{bare}",
                 f"http://www.{bare}/", f"http://www.{bare}"):
        q = urllib.parse.urlencode({"action": "query", "list": "search", "format": "json", "srlimit": 3,
                                    "srsearch": f'haswbstatement:"P856={site}"'})
        data = _fetch(f"https://www.wikidata.org/w/api.php?{q}")
        try:
            ids += [h["title"] for h in json.loads(data or b"{}").get("query", {}).get("search", [])]
        except Exception:
            pass
        if ids:
            break
    if not ids:
        q = urllib.parse.urlencode({"action": "wbsearchentities", "search": company, "language": "en",
                                    "type": "item", "limit": 10, "format": "json"})
        data = _fetch(f"https://www.wikidata.org/w/api.php?{q}")
        try:
            ids = [h["id"] for h in json.loads(data or b"{}").get("search", [])]
        except Exception:
            return None
    ids = [i for i in dict.fromkeys(ids) if re.fullmatch(r"Q\d+", i)][:10]
    if not ids:
        return None
    q = urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(ids), "props": "claims",
                                "format": "json"})
    data = _fetch(f"https://www.wikidata.org/w/api.php?{q}")
    if not data:
        return None
    want = domain.lower().removeprefix("www.")
    for qid in ids:
        claims = (json.loads(data).get("entities", {}).get(qid) or {}).get("claims", {})
        sites = [c["mainsnak"].get("datavalue", {}).get("value", "") for c in claims.get("P856", [])]
        hosts = {urllib.parse.urlparse(u).netloc.lower().removeprefix("www.") for u in sites if u}
        if want not in hosts:
            continue
        logos = [c["mainsnak"].get("datavalue", {}).get("value") for c in claims.get("P154", [])]
        logos = [f for f in logos if f]
        if logos:
            return ("https://commons.wikimedia.org/wiki/Special:FilePath/"
                    + urllib.parse.quote(logos[0].replace(" ", "_")) + "?width=512")
    return None


def favicon_url(domain):
    return f"https://www.google.com/s2/favicons?domain={urllib.parse.quote(domain)}&sz=256"


# Hosts of job boards, applicant-tracking systems, aggregators, link shorteners
# and form services. A job's apply link on one of these says nothing about the
# employer's own website, so it is never used to find a logo.
NOT_EMPLOYER = {
    "greenhouse.io", "lever.co", "ashbyhq.com", "smartrecruiters.com", "myworkdayjobs.com",
    "workday.com", "linkedin.com", "lnkd.in", "indeed.com", "himalayas.app", "remotive.com",
    "remoteok.com", "remoteok.io", "arbeitnow.com", "jobicy.com", "workable.com", "recruitee.com",
    "bamboohr.com", "icims.com", "taleo.net", "successfactors.com", "successfactors.eu",
    "jobvite.com", "breezy.hr", "teamtailor.com", "personio.de", "personio.com", "wellfound.com",
    "angel.co", "ycombinator.com", "workatastartup.com", "google.com", "forms.gle", "bit.ly",
    "tinyurl.com", "naukri.com", "instahyre.com", "cutshort.io", "hirist.tech", "hirist.com",
    "glassdoor.com", "glassdoor.co.in", "monster.com", "foundit.in", "shine.com", "apna.co",
    "internshala.com", "unstop.com", "freshersworld.com", "ziprecruiter.com", "simplyhired.com",
    "dice.com", "builtin.com", "otta.com", "welcometothejungle.com", "weworkremotely.com",
    "remote.co", "flexjobs.com", "jooble.org", "adzuna.com", "careerjet.com", "talent.com",
    "oraclecloud.com", "applytojob.com", "jazzhr.com", "rippling-ats.com", "pinpointhq.com",
    "comeet.com", "dover.com", "keka.com", "darwinbox.in", "zohorecruit.com", "zoho.com",
    "freshteam.com", "typeform.com", "notion.site", "techjobs360.com",
}


def registrable_domain(url):
    """'https://careers.carrier.com/x' -> 'carrier.com'; 'jobs.tata.co.in' -> 'tata.co.in'."""
    host = (urllib.parse.urlparse(url or "").hostname or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2:
        return ""
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "net", "ac", "gov", "edu"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def employer_domain(company, url):
    """The employer's own domain from a link on its job listing, or None.

    Only when the link is not a job board or ATS, and the domain's name looks
    like the company's ("terac.com" for Terac, "hitachienergy.com" for Hitachi
    Energy). A recruiter or agency domain fails that test, so it never lends its
    logo to someone else's job.
    """
    domain = registrable_domain(url)
    if not domain or domain in NOT_EMPLOYER:
        return None
    label = re.sub(r"[^a-z0-9]", "", domain.split(".")[0])
    key = key_for(company)
    if len(label) < 3 or len(key) < 3:
        return None
    alike = label in key or key in label or len(os.path.commonprefix([label, key])) >= 4
    return domain if alike else None


LISTING_DOMAINS = {}  # company key -> employer domain from its job listings; filled by site_linkedin_logos()


def domain_for(key):
    if key in DOMAINS:
        return DOMAINS[key]
    cfg = BRAND_REGISTRY.get(key)
    if cfg and cfg.get("domain"):
        return cfg["domain"]
    return LISTING_DOMAINS.get(key)


def site_linkedin_logos():
    """Company key -> URL of a real logo some job listing on the site already uses.

    Also records each company's own domain from its listings (company website,
    else apply link) in LISTING_DOMAINS, for the site-icon source.
    """
    listings = _get_all("/wp/v2/job-listings?_fields=id,featured_media,meta")
    by_media = {}
    for x in listings:
        meta = x.get("meta") or {}
        name = (meta.get("_company_name") or "").strip()
        if name and key_for(name) not in LISTING_DOMAINS:
            for link in (meta.get("_company_website"), meta.get("_application")):
                d = employer_domain(name, link)
                if d:
                    LISTING_DOMAINS[key_for(name)] = d
                    break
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


def candidates_for(k, company, linkedin, registry):
    """Where a logo for this company may come from, best source first."""
    ats, token = (registry.get(k) or (None, None, None))[1:]
    candidates = []
    if k in linkedin:
        candidates.append(("site logo", linkedin[k][1]))
    if ats == "ashby":
        candidates.append(("ashby board", lambda t=token: ashby_logo(t)))
    if domain_for(k):
        d = domain_for(k)
        if k not in DOMAINS and not BRAND_REGISTRY.get(k):
            d_label = f"{d}, from its job listing"
        else:
            d_label = d
        candidates.append((f"site icon of {d_label}", lambda d=d: site_icon_url(d)))
        candidates.append((f"Wikidata logo of {d}", lambda c=company, d=d: wikidata_logo_url(c, d)))
        candidates.append((f"google icon of {d}", favicon_url(d), 48))
    if ats in ("lever", "greenhouse"):
        candidates.append((f"{ats} board", lambda a=ats, t=token: board_logo(a, t)))
    return candidates


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Upload the logos.")
    ap.add_argument("--limit", type=int, default=80, help="Max new logos per run.")
    ap.add_argument("--fix-limit", type=int, default=40,
                    help="Max wordmark logos to swap for a square icon per run.")
    ap.add_argument("--replace", default="",
                    help="Comma-separated company keys whose current logo is wrong: set it aside "
                         "and fetch it again (no logo found = the neutral letter tile).")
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
    if args.replace:
        replace_logos([k.strip() for k in args.replace.split(",") if k.strip()], names, linkedin, registry, args)
        return
    have = set() if args.refresh else existing_slugs(names)
    todo = sorted(k for k in names if k and f"tj360-logo-{k}" not in have)
    log(f"{len(names)} companies, {len(names) - len(todo)} already have a logo, {len(todo)} to look up.")

    done = missed = 0
    for k in todo:
        if done >= args.limit:
            log(f"Stopping at --limit {args.limit}; the rest run next time.")
            break
        company = names[k]
        png, source = first_logo(candidates_for(k, company, linkedin, registry), company)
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
    fix_wordmarks(names, linkedin, registry, args)
    if not args.apply:
        log("[DRY RUN] Nothing uploaded. Re-run with --apply.")


def existing_logos(keys):
    """Company key -> (media id, file URL) for logos already on the site."""
    out, keys = {}, list(keys)
    for i in range(0, len(keys), 40):
        slugs = ",".join(f"tj360-logo-{k}" for k in keys[i:i + 40])
        for m in _req("GET", f"/wp/v2/media?slug={slugs}&per_page=100&_fields=id,slug,source_url") or []:
            out[m["slug"][len("tj360-logo-"):]] = (m["id"], m["source_url"])
    return out


def replace_logos(keys, names, linkedin, registry, args):
    """Swap a wrong logo for the right one, or for the letter tile if none is found.

    The old file is kept, renamed tj360-logo-<key>-wrong, so the cards (which look
    logos up by exact slug) stop using it at once and it can be restored by hand.
    """
    current = existing_logos(keys)
    for k in keys:
        company = names.get(k) or k
        cands = [c for c in candidates_for(k, company, linkedin, registry) if c[0] != "site logo"]
        png, source = first_logo(cands, company)
        old = current.get(k)
        log(f"  {company}: current logo {'media ' + str(old[0]) if old else 'none'}; "
            f"new logo {'from ' + source if png else 'not found, letter tile'}")
        if not args.apply:
            continue
        if old:
            _req("POST", f"/wp/v2/media/{old[0]}", {"slug": f"tj360-logo-{k}-wrong"})
        if png:
            log(f"  {company}: uploaded media {upload(k, company, png)}")


def fix_wordmarks(names, linkedin, registry, args):
    """Make existing wordmark logos readable at card size.

    The homepage shows logos in a 46px square, where a long wordmark is a sliver
    (Danaher: about 39x6 px). Each is replaced by the brand's square icon if a
    source has one, else the symbol cut from the wordmark, else initials in the
    brand's colour. The old file stays, renamed tj360-logo-<key>-wordmark: the
    card snippets look logos up by exact slug and company keys have no hyphens,
    so it is simply no longer used.
    """
    fixed = 0
    for k, (mid, url) in sorted(existing_logos(names).items()):
        if fixed >= args.fix_limit:
            log(f"Stopping wordmark fixes at --fix-limit {args.fix_limit}; the rest run next time.")
            break
        data = _fetch(url)
        if not data or ink_aspect(data) < WIDE:
            continue
        cands = [c for c in candidates_for(k, names[k], linkedin, registry) if c[0] != "site logo"]
        png, source = None, None
        for label, u, *minimum in cands:  # a real square icon beats anything cut from the wordmark
            u = u() if callable(u) else u
            sq = square_png(_fetch(u), *minimum) if u else None
            if sq and ink_aspect(sq) < WIDE:
                png, source = sq, label
                break
        if not png:
            png, source = readable(names[k], "current wordmark", data)
        if not args.apply:
            log(f"  [DRY] {names[k]:40.40} wordmark -> {source}")
            fixed += 1
            continue
        try:
            _req("POST", f"/wp/v2/media/{mid}", {"slug": f"tj360-logo-{k}-wordmark"})
            new = upload(k, names[k], png)
            log(f"  {names[k]:40.40} wordmark -> {source} (media {new})")
            fixed += 1
        except Exception as e:
            log(f"  [ERR] {names[k]}: {e}")
    log(f"{fixed} wordmark logos {'made readable' if args.apply else 'can be made readable'}.")

if __name__ == "__main__":
    main()
