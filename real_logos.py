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
    "aptiv": "aptiv.com", "magna": "magna.com", "dover": "dover.com", "rockwellautomation": "rockwellautomation.com",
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

        png, source = None, None
        for label, url, *minimum in candidates:
            url = url() if callable(url) else url
            png = square_png(_fetch(url), *minimum) if url else None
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
