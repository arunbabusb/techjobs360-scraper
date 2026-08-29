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


def main():
    out_path = "ats_companies.json"
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]

    log(f"Probing {len(CANDIDATES)} candidate slugs across {len(PROBE_ORDER)} ATS platforms...\n")

    found = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(probe_company, s): s for s in CANDIDATES}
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
    log(f"\n{len(found)} live boards out of {len(CANDIDATES)} probed.")
    log(f"{total_tech} India/remote tech roles available right now.")

    # Keep only boards that currently yield something relevant; a live board with
    # zero India tech roles is noise on every future run.
    useful = [e for e in found if e["_india_tech_jobs"] > 0]
    log(f"{len(useful)} boards have at least one relevant role — writing those.")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(useful, f, indent=2)
    log(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
