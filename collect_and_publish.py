"""
TechJobs360 job collector — scrape ATS boards, then publish to WordPress.

This is the entry point the scheduled workflow runs. It replaces the previous
arrangement, where scrape_jobs.yml invoked techjobs360_pipeline.run_pipeline(),
which only loaded categories and warmed the cache — it never fetched or
published a single job.

SOURCES
-------
1. ats_scraper  — free public ATS APIs (Greenhouse, Lever, Ashby, Workable,
                  SmartRecruiters, Recruitee). Unlimited volume, zero cost.
                  Covers product companies and startups.
2. apify_source — paid, optional, off by default. Covers the large IT employers
                  (Workday / iCIMS / SuccessFactors / Taleo) that publish no
                  public API, so the free tier structurally cannot reach them.
                  Enabled only when APIFY_TOKEN is set.

Every job from either source carries a real employer apply URL; anything that
does not is dropped before publishing.

USAGE
-----
    python collect_and_publish.py --dry-run          # collect, publish nothing
    python collect_and_publish.py --limit 40         # publish at most 40
    python collect_and_publish.py --with-apify       # include the paid source
"""

import argparse
import json
import os
import sys

import ats_scraper
import job_listing_publisher
from techjobs360_pipeline import (
    get_or_create_category_ids,
    log,
    prewarm_litespeed_cache,
    publish_job_post,
)

# Monthly publishing target, spread across domains so no single large board can
# flood the site with one category. Sums to 1000/month; the per-run caps below
# are derived from it and how often the workflow fires.
MONTHLY_DOMAIN_TARGETS = {
    "software-engineering": 250,
    "data-science-ai": 200,
    "backend-developer": 150,
    "cloud-devops": 150,
    "frontend-developer": 100,
    "android-mobile-developer": 60,
    "qa-automation-testing": 50,
    "full-stack-developer": 40,
}

RUNS_PER_MONTH = 30  # workflow fires daily

# Path used to remember which apply URLs have already been published, so a role
# that stays open for weeks is not re-posted every night. Persisted as a
# workflow artifact / committed file rather than held in memory.
SEEN_PATH = "published_jobs.json"


def load_seen(path=SEEN_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_seen(seen, path=SEEN_PATH):
    with open(path, "w", encoding="utf-8") as f:
        # Bounded so the file cannot grow without limit; the newest entries are
        # the ones that matter for dedupe.
        json.dump(sorted(seen)[-20000:], f, indent=0)


def normalise_url(url):
    return (url or "").split("?")[0].rstrip("/").lower()


def collect(use_apify=False, per_run_caps=None):
    """Gather jobs from every enabled source. Returns a deduped list."""
    jobs = ats_scraper.scrape_all()
    log(f"Free ATS sources returned {len(jobs)} jobs.")

    if use_apify:
        try:
            import apify_source
            extra = apify_source.fetch_jobs()
            log(f"Apify source returned {len(extra)} jobs.")
            jobs.extend(extra)
        except ImportError:
            log("Apify source requested but apify_source.py is unavailable — skipping.")
        except Exception as e:
            # A paid source failing must never take down the free pipeline.
            log(f"Apify source failed ({e}) — continuing with free sources only.")

    return ats_scraper.dedupe(jobs)


def apply_caps(jobs, per_run_caps):
    """Keep at most per_run_caps[domain] jobs per domain, in list order.

    Apply this AFTER the published-jobs ledger filter, never before. Capping the
    raw list takes the same first N roles off each board every run - roles that
    were published days ago - so the cap is spent on the ledger and nothing new
    is ever reached. That is why 185 collected jobs produced 0 published for
    three days straight.
    """
    if not per_run_caps:
        return jobs
    counts = {}
    capped = []
    for j in jobs:
        d = j.get("domain", "software-engineering")
        if counts.get(d, 0) >= per_run_caps.get(d, 0):
            continue
        counts[d] = counts.get(d, 0) + 1
        capped.append(j)
    return capped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="Collect and report, but publish nothing.")
    ap.add_argument("--limit", type=int, default=None,
                    help="Hard cap on jobs published this run.")
    ap.add_argument("--with-apify", action="store_true",
                    help="Also pull from the paid Apify source (needs APIFY_TOKEN).")
    ap.add_argument("--ignore-seen", action="store_true",
                    help="Republish jobs already recorded as published.")
    ap.add_argument("--as-post", action="store_true",
                    help="Publish as plain WordPress posts instead of job_listing "
                         "entries. Posts are invisible to every job surface the "
                         "JobScout theme renders, so this is only for the archive "
                         "behaviour the site used before.")
    ap.add_argument("--no-caps", action="store_true",
                    help="Ignore the per-domain caps. The caps are sized for "
                         "steady-state drip publishing; a site being filled for "
                         "the first time needs the whole backlog.")
    args = ap.parse_args()

    use_apify = args.with_apify and bool(os.getenv("APIFY_TOKEN"))
    if args.with_apify and not use_apify:
        log("--with-apify given but APIFY_TOKEN is not set; using free sources only.")

    if args.no_caps:
        per_run_caps = None
        log("Per-domain caps disabled for this run.")
    else:
        per_run_caps = {
            d: max(1, round(n / RUNS_PER_MONTH))
            for d, n in MONTHLY_DOMAIN_TARGETS.items()
        }
        log(f"Per-run domain caps: {per_run_caps}")

    jobs = collect(use_apify=use_apify)

    # The ledger is always loaded, even with --ignore-seen. That flag means
    # "consider these jobs for publishing again", not "forget what was already
    # published": starting from an empty set and saving at the end truncates the
    # file to just this run's URLs, throwing away every earlier record.
    seen = load_seen()
    candidates = seen if not args.ignore_seen else set()
    fresh = [j for j in jobs if normalise_url(j["apply_url"]) not in candidates]
    log(f"{len(jobs)} collected, {len(jobs) - len(fresh)} already published, "
        f"{len(fresh)} new.")
    fresh = apply_caps(fresh, per_run_caps)
    if per_run_caps:
        log(f"{len(fresh)} left after per-run domain caps.")

    if args.limit:
        fresh = fresh[:args.limit]

    if args.dry_run:
        log(f"\n[DRY RUN] Would publish {len(fresh)} jobs "
            f"as {'posts' if args.as_post else 'job listings'}:")
        if args.as_post:
            for j in fresh[:25]:
                log(f"  [{j['domain']}] {j['title']} @ {j['company']} — {j['location']}")
        else:
            for j in fresh[:25]:
                job_listing_publisher.publish_job_listing(j, dry_run=True)
        if len(fresh) > 25:
            log(f"  ... and {len(fresh) - 25} more")
        return 0

    if not fresh:
        log("Nothing new to publish.")
        return 0

    # job_listing is what the theme renders. Plain posts are reachable by URL
    # but invisible to the homepage job block, the /jobs/ archive and every
    # filter, which is why the site showed leftover imported listings while its
    # own scraped jobs were published and unseen.
    if args.as_post:
        cat_map = get_or_create_category_ids()
        log(f"Loaded {len(cat_map)} WordPress categories.")
        publish = lambda j: publish_job_post(j, cat_map)
    else:
        publish = job_listing_publisher.publish_job_listing

    published = failed = 0
    for j in fresh:
        try:
            result = publish(j)
            if result == "exists":
                # Already on the site under this slug but missing from the
                # ledger, so every run re-checked it and burned a cap slot.
                seen.add(normalise_url(j["apply_url"]))
            elif result:
                published += 1
                seen.add(normalise_url(j["apply_url"]))
            else:
                failed += 1
        except Exception as e:
            log(f"  [ERR] {j['title']} @ {j['company']}: {e}")
            failed += 1

    save_seen(seen)
    log(f"\nPublished {published}, skipped/failed {failed}.")

    if published:
        prewarm_litespeed_cache()
    return 0


if __name__ == "__main__":
    sys.exit(main())
