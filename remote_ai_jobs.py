"""
Remote AI training jobs (Mercor) and the /remote-ai-work/ hub page.

WHAT IT DOES
------------
1. Reads Mercor's public job list (the same JSON work.mercor.com/explore loads,
   no login) and keeps the active roles open to people in India.
2. Publishes each new one as a post in "Remote AI Jobs" plus a WP Job Manager
   listing, with the Apply button on Arun's Mercor referral link.
3. Takes down (drafts) roles Mercor has closed, so no dead listing stays live.
4. Rebuilds the /remote-ai-work/ page from ai_platforms.json: one card per
   platform with its referral link (Mercor, Ethos, and any added later).

DISCLOSURE
----------
Every page says, next to the Apply button, that the link is a referral link and
TechJobs360 may earn a referral bonus. Mercor's referral terms require referral
outreach to be accurate and non-misleading, and Google expects paid links to be
marked, so the links carry rel="sponsored nofollow".

Dry run by default.

    python remote_ai_jobs.py                 # what would be published / retired
    python remote_ai_jobs.py --apply         # do it (default 12 new roles a run)
    python remote_ai_jobs.py --apply --page-only
"""

import argparse
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from company_logos import _req
from job_listing_publisher import TAX_CATEGORY, _term_id
from techjobs360_pipeline import (
    WP_URL,
    attach_featured_card,
    job_exists,
    log,
    submit_to_indexnow,
)

MERCOR_API = "https://aws.api.mercor.com/work/listings-explore-page"
PLATFORMS_PATH = "ai_platforms.json"
LEDGER_PATH = "remote_ai_ledger.json"
CATEGORY_NAME, CATEGORY_SLUG = "Remote AI Jobs", "remote-ai-jobs"
REMOTE_TECH_CATEGORY = 663          # existing "Remote Tech Jobs" post category
REMOTE_JOB_TYPE = 51                # existing WP Job Manager "Remote" job type
HUB_SLUG = "remote-ai-work"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

# Fields that suit a tech audience go first when choosing what to publish.
DOMAIN_ORDER = ["Software Engineering", "Data Analysis", "Other Engineering",
                "Life, Physical, and Social Science", "Finance", "Business Operations",
                "Medicine", "Law", "Language and Audio", "Arts & Design"]
TECH_DOMAINS = {"Software Engineering", "Data Analysis"}


def load_platforms():
    with open(PLATFORMS_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_ledger():
    try:
        with open(LEDGER_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_ledger(ledger):
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=1, sort_keys=True)
        f.write("\n")


# ---------------------------------------------------------------------------
# Mercor
# ---------------------------------------------------------------------------

def fetch_mercor():
    req = urllib.request.Request(MERCOR_API, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as res:
        data = json.loads(res.read().decode("utf-8", errors="replace"))
    return data.get("listings") or []


def _countries(v):
    if isinstance(v, list):
        return [str(x).upper() for x in v if x]
    return []


def open_to_india(x):
    """True when the listing accepts applicants in India.

    An explicit country list must include IND. With no list, the location text
    decides: "Remote", "Worldwide", "open worldwide" or "India" pass; anything
    naming other countries ("Remote (US)", "UK, Germany...") does not.
    """
    elig = _countries(x.get("eligibleLocation"))
    if elig:
        return "IND" in elig
    loc = (x.get("location") or "").strip().lower()
    if re.search(r"\b(india|worldwide|global|anywhere|open worldwide)\b", loc):
        return True
    return loc in ("", "remote", "fully remote", "remote only")


def is_live(x):
    return (x.get("status") == "active" and not x.get("isPrivate")
            and not x.get("disableApplications") and not x.get("deletedAt")
            and x.get("listingId") and x.get("title"))


def pay_text(x):
    lo, hi = x.get("rateMin"), x.get("rateMax")
    unit = {"hourly": "hour", "per-task": "task", "weekly": "week",
            "monthly": "month", "yearly": "year"}.get(x.get("payRateFrequency") or "", "")
    if not lo and not hi:
        return ""
    def fmt(n):
        return f"${n:,.0f}" if float(n).is_integer() else f"${n:,.2f}"
    rng = fmt(lo or hi) if (not hi or lo == hi or not lo) else f"{fmt(lo)}–{fmt(hi)}"
    return f"{rng} per {unit} (USD)" if unit else f"{rng} (USD)"


def apply_url(listing_id, code):
    return f"https://work.mercor.com/jobs/{listing_id}?referralCode={code}"


def md_to_html(md, limit=7000):
    """Mercor descriptions are markdown. Enough of it, safely escaped."""
    md = (md or "").replace("\r", "")[:limit]
    out, lst = [], None

    def inline(s):
        s = html.escape(s.strip())
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)            # links -> text
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        return s

    def close():
        nonlocal lst
        if lst:
            out.append(f"</{lst}>")
            lst = None

    for line in md.split("\n"):
        t = line.strip()
        if not t:
            close()
            continue
        head = re.match(r"^#{1,6}\s+(.*)$", t)
        bullet = re.match(r"^[-*•]\s+(.*)$", t)
        number = re.match(r"^\d+[.)]\s+(.*)$", t)
        if head:
            close()
            out.append("<h3>" + inline(head.group(1)) + "</h3>")
        elif bullet or number:
            kind = "ul" if bullet else "ol"
            if lst != kind:
                close()
                out.append(f"<{kind}>")
                lst = kind
            out.append("<li>" + inline((bullet or number).group(1)) + "</li>")
        else:
            close()
            out.append(f"<p>{inline(t)}</p>")
    close()
    return "\n".join(out)


def to_job(x, code):
    elig = _countries(x.get("eligibleLocation"))
    if elig and len(elig) > 1:
        open_to = f"India and {len(elig) - 1} other countries"
    elif elig:
        open_to = "India"
    else:
        open_to = "Worldwide (India included)"
    commitment = (x.get("commitment") or "").replace("-", " ")
    hours = x.get("hoursPerWeek")
    return {
        "id": x["listingId"],
        "title": re.sub(r"\s+", " ", x["title"]).strip(),
        "pay": pay_text(x),
        "rate_min": x.get("rateMin"), "rate_max": x.get("rateMax"),
        "frequency": x.get("payRateFrequency") or "",
        "commitment": commitment,
        "hours": f"About {hours} hours a week" if hours else "",
        "open_to": open_to,
        "domain": x.get("listingDomain") or "",
        "posted": (x.get("postedAt") or x.get("createdAt") or "")[:10],
        "client": x.get("companyName") if x.get("companyBrandVisible") else "",
        "description": x.get("description") or "",
        "apply_url": apply_url(x["listingId"], code),
        "india_explicit": "IND" in elig,
        "referral_amount": x.get("referralAmount") or 0,
    }


def rank(j):
    d = j["domain"]
    return (0 if j["india_explicit"] else 1,
            DOMAIN_ORDER.index(d) if d in DOMAIN_ORDER else len(DOMAIN_ORDER),
            -float(j["referral_amount"] or 0),
            "" if not j["posted"] else "".join(chr(255 - ord(c)) for c in j["posted"]))


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------

BOX = ("margin:18px 0;padding:14px 16px;border:1px solid #e2e8f0;border-radius:10px;"
       "background:#f8fafc;font-size:14px;line-height:1.55;color:#334155")
BTN = ("display:inline-block;background:#166534;color:#ffffff;text-decoration:none;"
       "font-weight:700;padding:13px 22px;border-radius:8px;font-size:16px")


def disclosure(platform="Mercor"):
    return (f'<p style="{BOX}"><strong>Referral disclosure:</strong> the Apply button uses '
            f"TechJobs360's {platform} referral link. If you are hired through it, TechJobs360 "
            f"may receive a referral bonus from {platform}. You apply on {platform}'s own site, "
            "in the same way as applying there directly.</p>")


def job_body(j, ethos=None):
    facts = [("Pay", j["pay"] or "Shown on Mercor"),
             ("Type", "Contract" + (f", {j['commitment']}" if j["commitment"] else "") + ", remote"),
             ("Open to", j["open_to"]),
             ("Hours", j["hours"]),
             ("Field", j["domain"]),
             ("Posted on Mercor", j["posted"])]
    rows = "".join(f"<li><strong>{html.escape(k)}:</strong> {html.escape(v)}</li>" for k, v in facts if v)
    client = (f"<p>Mercor runs this role for {html.escape(j['client'])}.</p>" if j["client"] else "")
    apply_btn = (f'<p style="margin:22px 0"><a href="{html.escape(j["apply_url"])}" target="_blank" '
                 f'rel="sponsored nofollow noopener" style="{BTN}">Apply on Mercor &rarr;</a></p>')
    more = (f'<p>Browse more paid AI training roles in <a href="{WP_URL}/category/{CATEGORY_SLUG}/">'
            f'Remote AI Jobs</a>, or see <a href="{WP_URL}/{HUB_SLUG}/">all the platforms we list</a>.')
    if ethos:
        more += (f' Not the right fit? <a href="{html.escape(ethos["url"])}" target="_blank" '
                 f'rel="sponsored nofollow noopener">Ethos</a> matches professionals to paid AI '
                 'work from one profile (also a referral link).')
    more += "</p>"
    return "\n".join([
        disclosure(),
        f"<ul>{rows}</ul>",
        client,
        "<h2>About the role</h2>",
        md_to_html(j["description"]) or "<p>The full role description is on the Mercor listing.</p>",
        "<h2>How applying works</h2>",
        "<p>You apply on Mercor's site: create a Mercor profile, upload your CV and complete "
        "the steps the listing asks for, which usually include a short interview. Mercor "
        "decides who is selected, and pay is agreed with Mercor.</p>",
        apply_btn,
        more,
    ])


def job_schema(j):
    posted = j["posted"] or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": j["title"],
        "description": md_to_html(j["description"]) or html.escape(j["title"]),
        "datePosted": posted,
        "validThrough": (datetime.strptime(posted, "%Y-%m-%d") + timedelta(days=45)).strftime("%Y-%m-%dT23:59:59Z"),
        "employmentType": ["CONTRACTOR"] + (["PART_TIME"] if "part" in j["commitment"] else []),
        "hiringOrganization": {"@type": "Organization", "name": "Mercor", "sameAs": "https://www.mercor.com"},
        "jobLocationType": "TELECOMMUTE",
        "applicantLocationRequirements": {"@type": "Country", "name": "India"},
        "directApply": False,
        "identifier": {"@type": "PropertyValue", "name": "Mercor", "value": j["id"]},
    }
    if j["frequency"] == "hourly" and (j["rate_min"] or j["rate_max"]):
        data["baseSalary"] = {
            "@type": "MonetaryAmount", "currency": "USD",
            "value": {"@type": "QuantitativeValue",
                      "minValue": j["rate_min"] or j["rate_max"],
                      "maxValue": j["rate_max"] or j["rate_min"], "unitText": "HOUR"},
        }
    # "</" inside a script block would end it early.
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")


def hub_page(platforms, count):
    cards = []
    for p in platforms:
        cards.append(
            f'<div style="{BOX}"><h2 style="margin:0 0 6px">{html.escape(p["name"])}</h2>'
            f'<p style="margin:0 0 12px">{html.escape(p["blurb"])}</p>'
            f'<a href="{html.escape(p["url"])}" target="_blank" rel="sponsored nofollow noopener" '
            f'style="{BTN}">Join {html.escape(p["name"])} &rarr;</a></div>')
    return "\n".join([
        "<p>Remote contract work for AI labs, paid in US dollars and open to people in India. "
        "Companies building AI models pay professionals to check, grade and write training data "
        "in their own field: software, data, engineering, finance, medicine, law, languages and more.</p>",
        f'<p><a href="{WP_URL}/category/{CATEGORY_SLUG}/">See all {count} open Remote AI Jobs &rarr;</a></p>',
        (f'<p style="{BOX}"><strong>Referral disclosure:</strong> the Join buttons below and the Apply '
         "buttons on our Remote AI Jobs are TechJobs360 referral links. If you are hired through one, "
         "TechJobs360 may receive a referral bonus from that platform. You sign up on the platform's own "
         "site, in the same way as signing up there directly.</p>"),
        *cards,
        "<h2>Before you apply</h2>",
        "<ul><li>Use your real name and real experience. These platforms verify identity and test your "
        "skills, and a false profile gets removed.</li>"
        "<li>No genuine platform charges you to apply or to get work. Do not pay anyone who asks.</li>"
        "<li>Pay, hours and selection are decided by the platform, not by TechJobs360.</li>"
        "<li>Income from these platforms is taxable in India.</li></ul>",
    ])


# ---------------------------------------------------------------------------
# WordPress
# ---------------------------------------------------------------------------

def ensure_post_category():
    found = _req("GET", f"/wp/v2/categories?slug={CATEGORY_SLUG}") or []
    if found:
        return found[0]["id"]
    made = _req("POST", "/wp/v2/categories", {
        "name": CATEGORY_NAME, "slug": CATEGORY_SLUG,
        "description": "Remote AI training jobs paid in US dollars and open to people in India: "
                       "software, data, engineering, finance, medicine, languages and more."})
    log(f"Created post category '{CATEGORY_SLUG}' ({made['id']}).")
    return made["id"]


def post_title(j):
    """"<role> (Remote) at Mercor": the category cards read the company after " at "."""
    role = j["title"] if "remote" in j["title"].lower() else f"{j['title']} (Remote)"
    return f"{role} at Mercor"


def publish(j, post_cat, job_cat, ethos):
    title = post_title(j)
    body = job_body(j, ethos)
    cats = [post_cat] + ([REMOTE_TECH_CATEGORY] if j["domain"] in TECH_DOMAINS else [])
    post = _req("POST", "/wp/v2/posts", {
        "title": title, "content": body + "\n" + job_schema(j), "status": "publish",
        "categories": cats,
        "meta": {"_company_name": "Mercor", "_job_location": "Remote (India eligible)"},
    })
    media_id = attach_featured_card(post["id"], "Mercor", j["title"])
    listing = _req("POST", "/wp/v2/job-listings", {
        "title": title,
        # WP Job Manager runs this through wp_kses_post, which would print a
        # JSON-LD block as visible text, so the listing gets the body alone.
        "content": body,
        "status": "publish",
        "featured_media": media_id or 0,
        TAX_CATEGORY: [job_cat] if job_cat else [],
        "job-types": [REMOTE_JOB_TYPE],
        "meta": {"_company_name": "Mercor", "_job_location": "Remote (India eligible)",
                 "_application": j["apply_url"], "_remote_position": 1, "_filled": 0},
    })
    submit_to_indexnow(post.get("link"))
    return post["id"], listing["id"], post.get("link")


def retire(entry):
    for route, key in (("posts", "post"), ("job-listings", "listing")):
        if entry.get(key):
            try:
                _req("POST", f"/wp/v2/{route}/{entry[key]}", {"status": "draft"})
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise


def upsert_hub(platforms, count, apply):
    content = hub_page(platforms, count)
    existing = _req("GET", f"/wp/v2/pages?slug={HUB_SLUG}&status=publish,draft&context=edit&_fields=id") or []
    body = {"title": "Remote AI Work: Paid AI Training Jobs Open to India",
            "slug": HUB_SLUG, "content": content, "status": "publish"}
    if not apply:
        log(f"[DRY] would {'update' if existing else 'create'} /{HUB_SLUG}/ with "
            f"{len(platforms)} platform cards and a link to {count} jobs.")
        return
    page = _req("POST", f"/wp/v2/pages/{existing[0]['id']}" if existing else "/wp/v2/pages", body)
    log(f"Hub page {'updated' if existing else 'created'}: {page.get('link')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=12, help="New roles to publish this run.")
    ap.add_argument("--page-only", action="store_true", help="Only rebuild the hub page.")
    args = ap.parse_args()

    platforms = load_platforms()
    mercor = next(p for p in platforms if p["key"] == "mercor")
    ethos = next((p for p in platforms if p["key"] == "ethos"), None)
    code = os.getenv("MERCOR_REFERRAL_CODE") or mercor["referral_code"]
    ledger = load_ledger()

    raw = fetch_mercor()
    live = [x for x in raw if is_live(x)]
    jobs = sorted((to_job(x, code) for x in live if open_to_india(x)), key=rank)
    live_ids = {j["id"] for j in jobs}
    log(f"Mercor: {len(raw)} listings, {len(live)} live, {len(jobs)} open to India.")

    if not args.page_only:
        gone = [k for k, v in ledger.items() if v.get("status") == "live" and k not in live_ids]
        log(f"{len(gone)} published roles closed on Mercor; taking them down.")
        for k in gone:
            if args.apply:
                retire(ledger[k])
                ledger[k]["status"] = "retired"
                ledger[k]["retired"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            else:
                log(f"  [DRY] retire {ledger[k].get('title')}")

        new = [j for j in jobs if j["id"] not in ledger
               and not job_exists(post_title(j), j["apply_url"])]
        log(f"{len(new)} new roles not on the site yet; publishing up to {args.limit}.")
        post_cat = job_cat = None
        if args.apply and new:
            post_cat = ensure_post_category()
            job_cat = _term_id(TAX_CATEGORY, CATEGORY_NAME, CATEGORY_SLUG)
        for j in new[:args.limit]:
            if not args.apply:
                log(f"  [DRY] {j['title'][:60]:60} {j['pay']:28} {j['open_to']}")
                continue
            try:
                post_id, listing_id, link = publish(j, post_cat, job_cat, ethos)
                ledger[j["id"]] = {"title": j["title"], "post": post_id, "listing": listing_id,
                                   "status": "live", "published": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
                log(f"  published {j['title'][:60]} -> {link}")
            except urllib.error.HTTPError as e:
                log(f"  [FAIL] {j['title']}: HTTP {e.code} {e.read()[:160]!r}")
            except Exception as e:
                log(f"  [ERR] {j['title']}: {e}")
        if args.apply:
            save_ledger(ledger)

    live_count = sum(1 for v in ledger.values() if v.get("status") == "live")
    upsert_hub(platforms, live_count or len(jobs), args.apply)
    if not args.apply:
        log("[DRY RUN] Nothing published. Re-run with --apply.")


if __name__ == "__main__":
    main()
