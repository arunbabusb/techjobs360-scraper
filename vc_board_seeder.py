"""
Seed the ATS registry from venture-capital job boards.

VC "portfolio job boards" (Greylock, a16z, Sequoia, ...) are aggregators: scraping
them yields links back to the aggregator. But many of them render, or link to,
each portfolio company's *own* Greenhouse / Lever / Ashby / Workable /
SmartRecruiters / Recruitee posting. Those ATS boards have public JSON APIs that
ats_scraper.py already reads, so the useful thing a VC page can give us is the
list of portfolio companies' board tokens — not the jobs themselves.

This script fetches each VC page with an ordinary GET, extracts ATS board tokens
from the links in the HTML, verifies every token against the real public API,
and merges the live ones into ats_companies.json. Nothing here calls a gated
aggregator API (Getro, Consider) or works around its bot protection: pages that
load their jobs client-side simply yield no tokens and are reported as such.

Usage:
    python vc_board_seeder.py                 # fetch all VC pages, update registry
    python vc_board_seeder.py --dry-run       # report what would be added
    python vc_board_seeder.py --url https://jobs.greylock.com/jobs
"""

import argparse
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from ats_scraper import (ATS_ADAPTERS, REGISTRY_PATH, USER_AGENT, classify_domain,
                         is_india_or_remote, load_registry, log)

VC_PAGES = [
    "https://jobs.greylock.com/jobs",
    "https://portfoliojobs.a16z.com/jobs",
    "https://jobs.sequoiacap.com/jobs/",
    "https://jobs.kleinerperkins.com/jobs",
    "https://jobs.generalcatalyst.com/jobs",
    "https://jobs.khoslaventures.com/jobs",
    "https://jobs.accel.com/jobs",
    "https://jobs.contrary.com/jobs",
    "https://jobs.battery.com/jobs",
    "https://careers.nea.com/jobs",
    "https://careers.antler.co/jobs",
    "https://careers.bitkraft.vc/jobs",
    "https://jobs.bvp.com/jobs",
    "https://www.indexventures.com/startup-jobs",
]

# One pattern per ATS: the first capture group is the board token.
LINK_PATTERNS = {
    "greenhouse": r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)",
    "lever": r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_-]+)",
    "ashby": r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)",
    "workable": r"apply\.workable\.com/([A-Za-z0-9_-]+)",
    "smartrecruiters": r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)",
    "recruitee": r"https?://([a-z0-9-]+)\.recruitee\.com",
}
# Path segments that look like tokens but are not companies.
NOT_A_TOKEN = {"embed", "api", "jobs", "careers", "static", "assets", "www", "v1", "v0"}


def fetch_html(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.read().decode("utf-8", errors="replace")
    except Exception as e:
        log(f"  fetch failed {url}: {e}")
        return ""


def extract_tokens(html_text):
    found = set()
    for ats, pat in LINK_PATTERNS.items():
        for tok in re.findall(pat, html_text.replace("\\/", "/")):
            # Tokens with escapes/spaces ("Pocket%20Worlds") are not valid API paths.
            if "%" not in tok and tok.lower() not in NOT_A_TOKEN:
                found.add((ats, tok))
    return found


def verify(ats, token):
    """Return a registry entry if the board is live and has relevant roles."""
    try:
        raw = ATS_ADAPTERS[ats](token)
    except Exception:
        return None
    if not raw:
        return None
    india = [r for r in raw if is_india_or_remote(r.get("location", ""))]
    tech = [r for r in india if classify_domain(r.get("title", ""))]
    return {"name": token, "ats": ats, "token": token,
            "_total_jobs": len(raw), "_india_tech_jobs": len(tech), "_source": "vc-board"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append", help="VC page to scan (repeatable); default: built-in list")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    registry = load_registry()
    known = {(e["ats"], e["token"].lower()) for e in registry}

    candidates = set()
    for url in args.url or VC_PAGES:
        toks = extract_tokens(fetch_html(url))
        log(f"{url}: {len(toks)} ATS board tokens" if toks else
            f"{url}: no ATS links in page HTML (jobs load client-side) - skipped")
        candidates |= toks

    new = sorted(c for c in candidates if (c[0], c[1].lower()) not in known)
    log(f"{len(candidates)} distinct boards, {len(new)} not yet in registry; verifying...")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda c: verify(*c), new))
    added = [r for r in results if r and r["_india_tech_jobs"] > 0]

    for r in added:
        log(f"  ADD  {r['name']:<22} {r['ats']:<14} {r['_total_jobs']:>4} jobs, {r['_india_tech_jobs']:>3} India/remote tech")
    log(f"{len(added)} boards have relevant roles; {len([r for r in results if r]) - len(added)} live but irrelevant; "
        f"{len([r for r in results if not r])} dead.")

    if added and not args.dry_run:
        with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
            json.dump(registry + added, f, indent=2)
        log(f"Wrote {len(registry) + len(added)} entries to {REGISTRY_PATH}")


if __name__ == "__main__":
    main()
