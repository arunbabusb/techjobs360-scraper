"""
Worldwide Tech Jobs: every location, including on-site and hybrid abroad.

The main pipeline keeps only India and remote roles. This lane reads the public
job boards of the companies in world_companies.json (AI-for-R&D startups to
begin with) and lists their technical roles wherever they are, under the
"Worldwide Tech Jobs" job category. Apply goes straight to the employer; there
are no referral links. Roles a company closes are drafted.

No AI tokens are used. Dry run by default.

    python world_jobs.py                  # what would change
    python world_jobs.py --apply          # do it (default 10 new roles a run)
    python world_jobs.py --offcampus      # fresher, graduate and intern roles from every board we know

--offcampus reads ats_companies.json and world_companies.json, keeps entry-level
technical titles in any country, and files them under Fresher as well, which is
what the Off-Campus Drives page shows. Default 25 new roles a run.
"""

import argparse
import html
import json
import os
import re
import time
import urllib.error
from datetime import date, datetime, timedelta, timezone

from ats_scraper import ATS_ADAPTERS, display_name, fetch_detail_description, tidy_location
from company_logos import _req
from job_listing_publisher import TAX_CATEGORY
from remote_ai_jobs import clean_html, interleave, md_to_html
from techjobs360_pipeline import attach_featured_card, log, submit_to_indexnow

COMPANIES = "world_companies.json"
LEDGER = "world_jobs_ledger.json"
CATEGORY = ("Worldwide Tech Jobs", "worldwide-tech-jobs")
NON_TECH = re.compile(r"(?i)recruit|talent|sales|marketing|account (?:executive|manager)|business development|"
                      r"customer success|revenue|finance|fp&a|account(?:ant|ing)|counsel|legal|\bhr\b|people|"
                      r"workplace|communications|office manager|general (?:interest|application)|"
                      r"executive assistant|administrative|\bgtm\b|partnerships?\b|events? lead|"
                      r"pharmacist|nurse|physician|clinician|brand design|solutions? consultant")

OFFCAMPUS_LEDGER = "offcampus_world_ledger.json"
ENTRY = re.compile(r"(?i)\b(intern|internship|graduate|new grad(?:uate)?|early[- ]career|entry[- ]level|campus|"
                   r"fresher|trainee|apprentice(?:ship)?|junior|jr)\b|"
                   r"\bassociate (?:software|systems?|data|qa|devops|hardware|design|product) (?:engineer|developer)\b|"
                   r"\b(?:software|data|systems?|hardware) (?:engineer|developer) (?:i|1)\b(?![-/])")
SENIOR = re.compile(r"(?i)\b(senior|sr|staff|principal|lead|manager|director|head|vp|architect)\b|post[- ]?graduate program manager")
TECH = re.compile(r"(?i)\b(software|developer|engineer(?:ing)?|data|cloud|devops|security|infosec|cyber|qa|test|"
                  r"hardware|firmware|embedded|machine learning|ml|ai|research|scientist|analyst|technical|"
                  r"technology|it|web|mobile|front[- ]?end|back[- ]?end|full[- ]?stack|"
                  # Product roles at technology employers belong on a tech job board.
                  r"product (?:manager|designer|engineer)|"
                  # Core Engineering is a first-class lane on TechJobs360, so these
                  # disciplines must register as technical here too.
                  r"mechanical|manufacturing|production|civil|structural|electrical|electronics|mechatronics|"
                  r"chemical|process|piping|hvac|mep|instrumentation|metallurg\w*|casting|cad|cae|"
                  r"maintenance|quality|reliability|automation|robotics|aerospace|automotive)\b")


ROLES_LEDGER = "roles_world_ledger.json"
# --roles lane: product and engineering-management roles, each filed under its own category page.
ROLE_CATEGORIES = [
    (re.compile(r"(?i)\b(product manager|product management|product owner|product designer)\b"),
     ("Product Management", "product-management-product-design-2")),
    (re.compile(r"(?i)\bengineering manager\b|\b(?:director|head|vp),? (?:of )?engineering\b|"
                r"\bmanager,? (?:software |platform )?engineering\b"),
     ("Engineering Management", "engineering-management")),
]


def role_categories(title):
    role = title.lower().rsplit(" at ", 1)[0]
    return [c for rx, c in ROLE_CATEGORIES if rx.search(role)]


def entry_level(title):
    return bool(ENTRY.search(title) and TECH.search(title) and not SENIOR.search(title) and not NON_TECH.search(title))


# The curated AI-for-R&D list is small (a handful of boards), so on its own this
# lane could only ever list a trickle of worldwide roles. ats_companies.json
# already holds ~120 verified employer boards that the India/remote pipeline
# reads and then discards every non-India posting from. Those same boards are
# read here so their worldwide roles are listed instead of thrown away.
#
# They are read a slice at a time, rotating by date, so one run never has to
# fetch every board (which would risk the workflow's 55-minute budget). The
# whole registry comes round every few days, and the curated boards are read
# on every run because they are this lane's editorial focus.
WORLD_ALL_BOARDS = os.getenv("TJ360_WORLD_ALL_BOARDS", "1") != "0"
WORLD_EXTRA_PER_RUN = int(os.getenv("TJ360_WORLD_EXTRA_BOARDS", "40"))


def boards(offcampus):
    """Boards to read: the curated AI-for-R&D list first, then a rotating slice
    of the wider employer registry (all of it for off-campus)."""
    curated = load(COMPANIES, [])
    extra = []
    if offcampus or WORLD_ALL_BOARDS:
        extra = load("ats_companies.json", [])
        # Off-campus keeps reading the whole registry, as it always has; the
        # worldwide run takes a rotating window so each run stays bounded.
        if not offcampus and extra and WORLD_EXTRA_PER_RUN < len(extra):
            start = (date.today().toordinal() * WORLD_EXTRA_PER_RUN) % len(extra)
            extra = (extra + extra)[start:start + WORLD_EXTRA_PER_RUN]

    curated_keys = {(c["ats"], c["token"]) for c in curated}
    found, seen = [], set()
    for c in curated + extra:
        key = (c["ats"], c["token"])
        if key in seen:
            continue
        seen.add(key)
        name = c.get("display_name") or (c["name"] if key in curated_keys else display_name(c["name"]))
        found.append({"name": name, "ats": c["ats"], "token": c["token"]})
    return found


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def tech_role(title):
    """A title this board should carry: a positive technical signal, not merely
    the absence of a banned word.

    The curated AI-for-R&D list was small enough that excluding known non-tech
    words was sufficient. Reading ~120 mainstream employer boards, that leaks:
    a pharmacist, an executive assistant and a GTM lead all passed an
    exclude-only test and were published on 2026-12-11. TechJobs360 is a tech
    job board, so a role now has to look technical to be listed.
    """
    return bool(TECH.search(title)) and not NON_TECH.search(title)


def jobs_from(company, rows):
    out = []
    for r in rows:
        title = re.sub(r"\s+", " ", r.get("title") or "").strip()
        url = (r.get("apply_url") or "").strip()
        if not title or not url.startswith("http") or not tech_role(title):
            continue
        desc = r.get("description") or ""
        out.append({"key": url, "company": company, "title": title, "url": url,
                    "location": tidy_location(r.get("location")) or "Location on employer's page",
                    "remote": r.get("work_mode") == "Remote" or "remote" in (r.get("location") or "").lower(),
                    "posted": (r.get("posted_date") or "")[:10],
                    "detail": {k: r.get(k) or "" for k in ("_wd_detail", "_sr_detail")},
                    "body": clean_html(desc) if "<" in desc else md_to_html(desc)})
    return sorted(out, key=lambda j: j["posted"], reverse=True)


def content(j):
    c, loc = html.escape(j["company"]), html.escape(j["location"])
    return "\n".join([
        f"<p><strong>{c}</strong> is hiring for this role. Location: {loc}. "
        "Check the employer's page for visa and work-authorisation rules before applying.</p>",
        j["body"] or f"<p>The full description is on {c}'s careers page.</p>",
        f'<p><a href="{html.escape(j["url"])}" target="_blank" rel="nofollow noopener">Apply on {c} &rarr;</a></p>',
    ])


def norm_title(title):
    return re.sub(r"[^a-z0-9]+", " ", html.unescape(title).lower()).strip()


def titles_on_site(days=60):
    """"Role at Company" of recent listings: the India/remote engine reads some of the same boards."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    found = set()
    for page in range(1, 61):
        try:
            rows = _req("GET", f"/wp/v2/job-listings?per_page=100&page={page}&after={since}&_fields=title") or []
        except urllib.error.HTTPError as e:
            if e.code == 400:   # page past the end: the count was an exact multiple of 100
                break
            raise
        found.update(norm_title(r["title"]["rendered"]) for r in rows)
        if len(rows) < 100:
            break
        time.sleep(1)
    return found


def category_id(name=CATEGORY[0], slug=CATEGORY[1]):
    found = _req("GET", f"/wp/v2/{TAX_CATEGORY}?slug={slug}") or []
    return found[0]["id"] if found else _req("POST", f"/wp/v2/{TAX_CATEGORY}", {"name": name, "slug": slug})["id"]


def publish(j, cats):
    media = attach_featured_card(None, j["company"], j["title"])
    made = _req("POST", "/wp/v2/job-listings", {
        "title": f"{j['title']} at {j['company']}", "content": content(j), "status": "publish",
        "featured_media": media or 0, TAX_CATEGORY: cats,
        "meta": {"_company_name": j["company"], "_job_location": j["location"], "_application": j["url"],
                 "_remote_position": 1 if j["remote"] else 0, "_filled": 0,
                 "_job_expires": (datetime.now(timezone.utc) + timedelta(days=45)).strftime("%Y-%m-%d")},
    })
    submit_to_indexnow(made.get("link"))
    return made


def prune(apply):
    """Draft listings this lane published that are not technical roles."""
    for ledger_file in (LEDGER, OFFCAMPUS_LEDGER, ROLES_LEDGER):
        ledger = load(ledger_file, {})
        bad = [(u, e) for u, e in ledger.items()
               if e.get("status") == "live" and not tech_role(e.get("title", ""))]
        log(f"{ledger_file}: {len(bad)} of {len(ledger)} listed roles are not technical.")
        for url, e in bad:
            if not apply:
                log(f"  [DRY] would draft {e['company']}: {e['title']}")
                continue
            try:
                _req("POST", f"/wp/v2/job-listings/{e['id']}", {"status": "draft"})
                e["status"] = "retired"
                log(f"  drafted {e['company']}: {e['title']}")
            except urllib.error.HTTPError as err:
                log(f"  [FAIL] HTTP {err.code} on {e['title']}")
            time.sleep(2)
        if apply and bad:
            with open(ledger_file, "w", encoding="utf-8") as f:
                json.dump(ledger, f, indent=1)
    if not apply:
        log("[DRY RUN] Nothing written. Re-run with --apply.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--offcampus", action="store_true")
    ap.add_argument("--roles", action="store_true",
                    help="product and engineering-management roles from every known board")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--prune", action="store_true",
                    help="draft already-published roles that fail the current technical test")
    args = ap.parse_args()
    if args.prune:
        return prune(args.apply)
    wide = args.offcampus or args.roles  # read every board, skip roles already on the site
    limit = args.limit or (int(os.getenv("TJ360_OFFCAMPUS_LIMIT", "25")) if args.offcampus
                           else int(os.getenv("TJ360_ROLES_LIMIT", "20")) if args.roles
                           else int(os.getenv("TJ360_WORLD_LIMIT", "20")))

    ledger_file = OFFCAMPUS_LEDGER if args.offcampus else ROLES_LEDGER if args.roles else LEDGER
    ledger = load(ledger_file, {})
    listed = set(ledger)
    for other in (LEDGER, OFFCAMPUS_LEDGER, ROLES_LEDGER):  # no role twice
        if other != ledger_file:
            listed |= set(load(other, {}))
    on_site = titles_on_site() if wide else set()
    queues = []
    for c in boards(wide):
        rows = ATS_ADAPTERS[c["ats"]](c["token"])
        if rows is None:
            log(f"{c['name']}: board not read; its pages are left as they are.")
            continue
        jobs = jobs_from(c["name"], rows)
        if args.offcampus:
            jobs = [j for j in jobs if entry_level(j["title"])]
        elif args.roles:
            jobs = [j for j in jobs if role_categories(j["title"])]
        open_urls = {(r.get("apply_url") or "").strip() for r in rows}
        new = [j for j in jobs if j["key"] not in listed
               and norm_title(f"{j['title']} at {j['company']}") not in on_site]
        log(f"{c['name']}: {len(rows)} open, {len(jobs)} technical, {len(new)} new.")
        queues.append(new)
        # An empty board is treated as a bad read: nothing is taken down.
        for url, e in ledger.items():
            if open_urls and e["company"] == c["name"] and e["status"] == "live" and url not in open_urls:
                log(f"  closed: {e['title']}")
                if args.apply:
                    try:
                        _req("POST", f"/wp/v2/job-listings/{e['id']}", {"status": "draft"})
                        e["status"] = "retired"
                    except urllib.error.HTTPError as err:
                        log(f"  [FAIL] HTTP {err.code}")

    batch = interleave(*queues)[:limit]
    log(f"{sum(len(q) for q in queues)} new roles found; taking {len(batch)} this run.")
    cats = []
    if args.apply and batch:
        cats = [category_id()] + ([category_id("Fresher", "fresher")] if args.offcampus else [])
    for j in batch:
        if args.apply and args.roles:
            cats = [category_id()] + [category_id(n, sl) for n, sl in role_categories(j["title"])]
        if not args.apply:
            log(f"[DRY] {j['company']:18} {j['title'][:60]:60} {j['location'][:40]}")
            continue
        if not j["body"] and any(j["detail"].values()):
            text = fetch_detail_description(j["detail"]) or ""
            j["body"] = clean_html(text) if "<" in text else md_to_html(text)
        try:
            made = publish(j, cats)
        except (urllib.error.URLError, OSError) as e:
            log(f"[FAIL] {j['title']}: {e}")
            continue
        ledger[j["key"]] = {"id": made["id"], "company": j["company"], "title": j["title"], "status": "live"}
        log(f"published {j['company']}: {j['title']} -> {made.get('link')}")
        with open(ledger_file, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=1)
        time.sleep(3)  # shared host: go gently

    if args.apply:
        with open(ledger_file, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=1)
    else:
        log("[DRY RUN] Nothing written. Re-run with --apply.")


if __name__ == "__main__":
    main()
