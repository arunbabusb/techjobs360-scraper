"""
Discover which ATS platform (if any) a company publishes its job board on.

The ats_scraper registry needs a verified (company, ats, token) triple for every
board. Guessing those by hand produces a registry full of 404s, so this probes
candidate slugs against every supported ATS and writes out only what actually
responds.

Usage:
    python discover_ats_boards.py                 # probe built-in candidates
    python discover_ats_boards.py --out ats_companies.json
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

from ats_scraper import ATS_ADAPTERS, classify_domain, is_india_or_remote, log

# Candidate company slugs. A slug here is a guess: the probe decides what is
# real. Skewed toward companies that hire engineers in India — Indian product
# companies and unicorns first, then global firms with large India offices.
CANDIDATES = [
    # Indian fintech / consumer
    "razorpay", "cred", "groww", "zerodha", "phonepe", "slice", "jupiter",
    "khatabook", "zetwerk", "meesho", "swiggy", "zomato", "dream11",
    "sharechat", "unacademy", "urbancompany", "licious", "lenskart", "nykaa",
    "delhivery", "purplle", "mamaearth", "curefit", "healthifyme", "practo",
    "rapido", "porter", "shadowfax", "blackbuck", "ather", "olaelectric",
    "bluestone", "caratlane", "wakefit", "pristyncare", "mfine", "dunzo",
    # Indian SaaS / devtools
    "postman", "browserstack", "freshworks", "chargebee", "hasura", "whatfix",
    "mindtickle", "innovaccer", "darwinbox", "leadsquared", "capillary",
    "netcore", "exotel", "kaleyra", "gupshup", "haptik", "uniphore",
    "observeai", "entropik", "clevertap", "wingify", "zluri", "atlan",
    "rippling", "sprinto", "spinny", "cars24", "airmeet", "facilio",
    # Global firms with large India engineering presence
    "stripe", "databricks", "figma", "gitlab", "cloudflare", "twilio",
    "datadog", "mongodb", "elastic", "confluent", "snowflake", "doordash",
    "pinterest", "reddit", "asana", "notion", "airtable", "plaid", "brex",
    "ramp", "dropbox", "coinbase", "robinhood", "discord", "hashicorp",
    "instacart", "lyft", "squarespace", "grammarly", "canva", "atlassian",
    "wise", "revolut", "checkout", "gocardless", "thoughtworks", "zscaler",
    "rubrik", "nutanix", "arista", "sumologic", "harness", "postmanlabs",
    # Added 2026-10-20 (Arun: more reputed employers). More Indian product firms
    "zepto", "jar", "fampay", "cleartax", "perfios", "yubi", "acko", "paytm",
    "policybazaar", "inmobi", "glance", "sarvam", "krutrim", "upgrad", "physicswallah",
    "simpl", "smallcase", "jupitermoney", "navi", "groww-in", "springworks",
    "keka", "zoho", "druva", "icertis", "sigtuple", "tekion", "uber", "swiggy-in",
    # Global product and AI companies hiring in India
    "openai", "anthropic", "scaleai", "vercel", "supabase", "posthog", "miro",
    "intercom", "okta", "servicenow", "visa", "mastercard", "paypal", "adobe",
    "salesforce", "workday", "autodesk", "intuit", "linkedin", "booking",
    "agoda", "expedia", "shopify", "spotify", "zendesk", "hubspot", "segment",
    "newrelic", "pagerduty", "fivetran", "dbtlabs", "temporal", "cockroachlabs",
    "samsara", "verkada", "anduril", "toast", "chime", "affirm", "sofi",
    # Engineering, energy and manufacturing employers (Core Engineering)
    "boschgroup", "bosch", "siemens", "abb", "schneiderelectric", "honeywell",
    "hitachienergy", "wabtec", "cummins", "johnsoncontrols", "emerson", "danfoss",
    "alstom", "thyssenkrupp", "caterpillar", "volvo", "mercedesbenz", "airbus",
    "rolls-royce", "ge", "geaerospace", "gevernova", "shell", "bp", "tataelectronics",
]

# Added 2026-12-01: core engineering employers (mechanical, manufacturing, process,
# civil, electrical, energy, hydrogen, automotive, aerospace). A slug is a guess; the probe decides.
CORE_CANDIDATES = [
    "kirloskar", "kirloskarbrothers", "kbl", "grundfos", "sulzer", "flowserve", "ksb", "xylem", "pentair", "weir",
    "spiraxsarco", "ingersollrand", "gardnerdenver", "atlascopco", "sandvik", "kennametal", "timken", "skf", "schaeffler",
    "nord", "sew-eurodrive", "rockwellautomation", "yokogawa", "endress", "endresshauser", "mitsubishielectric", "fanuc",
    "kuka", "festo", "parker", "eaton", "hubbell", "legrand", "havells", "polycab", "kei", "vguard", "crompton",
    "tatamotors", "mahindra", "ashokleyland", "tvsmotor", "bajajauto", "heromotocorp", "royalenfield", "eicher", "maruti",
    "toyota", "toyotakirloskar", "hyundai", "kia", "honda", "nissan", "renault", "stellantis", "ford", "gm", "tesla",
    "rivian", "lucidmotors", "magna", "aptiv", "forvia", "valeo", "continental", "zf", "denso", "marelli", "borgwarner",
    "lear", "adient", "visteon", "garrett", "cumminsindia", "mtu", "perkins", "jcb", "komatsu", "hitachiconstruction",
    "deere", "johndeere", "agco", "cnh", "claas", "kubota", "terex", "manitowoc", "liebherr", "doosan", "hyundaiconstruction",
    "larsentoubro", "lntecc", "tecnicasreunidas", "technip", "technipenergies", "worley", "fluor", "bechtel", "kbr", "jacobs",
    "aecom", "atkinsrealis", "wsp", "arcadis", "ramboll", "stantec", "tetratech", "jacobsengineering", "mottmacdonald", "aramco",
    "slb", "halliburton", "bakerhughes", "nov", "weatherford", "tenaris", "cameron", "chart", "chartindustries", "linde",
    "airliquide", "airproducts", "nel", "nelhydrogen", "plugpower", "bloomenergy", "ballard", "cummins-accelera", "itm-power",
    "sunfire", "thyssenkruppnucera", "vestas", "siemensgamesa", "suzlon", "gamesa", "nordex", "enercon", "senvion",
    "firstsolar", "waaree", "adani", "adanigreen", "renew", "greenko", "ntpc", "tatapower", "ayana", "sembcorp", "vikramsolar",
    "gevernova", "ge-vernova", "geVernova", "baxter", "pall", "danaher", "thermofisher", "emersonindia", "ametek", "roper",
    "spirax", "idexcorp", "graco", "nordson", "dover", "crane", "curtisswright", "moog", "parkerhannifin", "woodward",
    "collinsaerospace", "raytheon", "rtx", "pratt", "pratt-whitney", "safran", "thales", "leonardo", "lockheedmartin",
    "boeing", "northropgrumman", "gea", "gealerospace", "hal", "bel", "tataadvancedsystems", "skyroot", "agnikul",
    "pierer", "ola", "olaelectric", "ather", "simpleenergy", "ultraviolette", "exponent", "log9", "euler",
    "godrej", "godrejenterprises", "voltas", "bluestar", "daikin", "carrier", "trane", "lennox", "whirlpool", "lg", "samsung",
    "panasonic", "dyson", "haier", "bsh", "electrolux", "hettich", "bosch-india", "boschindia", "rbei", "ghabbour",
    "3m", "honeywelltechnologies", "ppg", "akzonobel", "basf", "dow", "dupont", "sabic", "ecolab", "veolia", "suez",
    "evoqua", "wateronline", "ionexchange", "doshion", "thermax", "isgec", "bhel", "cgpower", "lmw", "elgi", "kaeser",
]

# Probed in this order; first hit wins. Ordered by how common each platform is
# among the candidate set, so most companies resolve on the first request.
PROBE_ORDER = ["greenhouse", "lever", "ashby", "workable", "smartrecruiters", "recruitee"]


def probe_company(slug):
    """Try each ATS for this slug. Returns a registry entry dict or None."""
    for ats in PROBE_ORDER:
        adapter = ATS_ADAPTERS[ats]
        try:
            raw = adapter(slug)
        except Exception:
            continue
        if not raw:
            continue
        india = [r for r in raw if is_india_or_remote(r.get("location", ""))]
        tech = [r for r in india if classify_domain(r.get("title", ""))]
        return {
            "name": slug,
            "ats": ats,
            "token": slug,
            "_total_jobs": len(raw),
            "_india_tech_jobs": len(tech),
        }
    return None


ALL = list(dict.fromkeys(CANDIDATES + CORE_CANDIDATES))


def main():
    out_path = "ats_companies.json"
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]

    log(f"Probing {len(ALL)} candidate slugs across {len(PROBE_ORDER)} ATS platforms...\n")

    found = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(probe_company, s): s for s in ALL}
        for fut in as_completed(futures):
            slug = futures[fut]
            try:
                entry = fut.result()
            except Exception as e:
                log(f"  ERR   {slug}: {e}")
                continue
            if entry:
                found.append(entry)
                log(f"  FOUND {entry['name']:<20} {entry['ats']:<16} "
                    f"{entry['_total_jobs']:>4} jobs, {entry['_india_tech_jobs']:>3} India/remote tech")

    found.sort(key=lambda e: -e["_india_tech_jobs"])

    total_tech = sum(e["_india_tech_jobs"] for e in found)
    log(f"\n{len(found)} live boards out of {len(ALL)} probed.")
    log(f"{total_tech} India/remote tech roles available right now.")

    # Keep only boards that currently yield something relevant; a live board with
    # zero India tech roles is noise on every future run.
    useful = [e for e in found if e["_india_tech_jobs"] > 0]
    log(f"{len(useful)} boards have at least one relevant role — writing those.")

    # Merge into the existing registry instead of replacing it: a board that
    # timed out on this probe keeps its entry, so one bad run can't drop it.
    try:
        with open(out_path, encoding="utf-8") as f:
            existing = json.load(f)
    except (OSError, ValueError):
        existing = []
    keys = {(e.get("ats"), e.get("token")) for e in useful}
    kept = [e for e in existing if (e.get("ats"), e.get("token")) not in keys]
    merged = sorted(useful + kept, key=lambda e: -e.get("_india_tech_jobs", 0))
    log(f"Registry: {len(useful)} probed now + {len(kept)} kept from before = {len(merged)}.")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2)
    log(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
