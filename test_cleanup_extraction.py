#!/usr/bin/env python3
"""Tests for the card-template stripping that cleanup_junk_jobs.py applies
before it hands a post to the quality filter.

Cleanup run 31229481603 dry-ran with --purge-truncated and flagged 0 truncated
listings out of 20,000 scanned. The bodies it scored were not the descriptions:
job_scraper.py bakes a card into post_content — header block, description,
apply CTA, related links — and the ~600 characters of chrome both pushed every
excerpt past MIN_FULL_DESCRIPTION_LENGTH and moved the source's trailing
ellipsis off the end of the string. Both truncation checks passed on exactly
the posts they exist to catch.

The extraction is also load-bearing for the *unattended* path: maintenance.yml
runs `cleanup_junk_jobs.py --execute` nightly. That run leaves
require_full_description at False, so it must keep flagging excerpt listings as
fine no matter how thin they get.

Run: python test_cleanup_extraction.py    (exits non-zero on any failure)
"""
import sys

from cleanup_junk_jobs import extract_description, post_to_filter_job
from job_quality_filter import is_high_quality_job

FAIL = 0


def check(label: str, got, want) -> None:
    global FAIL
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}: {label}" + ("" if ok else f" -> got {got!r}, want {want!r}"))
    if not ok:
        FAIL += 1


# A real card, shortened: the shape is what matters — chrome on both sides of
# the description, and the ellipsis buried in the middle of the document.
CARD = (
    '<div class="tjobs-header-card">\n'
    '<div class="tjobs-company-name">ExxonMobil</div>\n'
    '<div class="tjobs-badges"><span class="tjobs-badge tjobs-loc">&#128205; Bengaluru, Karnataka</span> '
    '<span class="tjobs-badge tjobs-level">Senior</span></div>\n'
    '</div>\n'
    '<div class="tjobs-description">\n'
    '<p>About us At ExxonMobil, our vision is to lead in energy innovations that '
    'advance modern living. They bring solutions every day to optimize our s&#8230;</p>\n'
    '</div>\n'
    '<div class="tjobs-apply-cta">\n'
    '<p class="tjobs-apply-msg">Ready to apply? Click below to view the full job posting '
    'on the company&#8217;s website.</p>\n'
    '<p><a href="https://www.adzuna.in/details/5831359243" target="_blank" rel="noopener nofollow" '
    'class="tjobs-apply-btn">Apply for this Position &#8594;</a></div>\n'
    '<p class="tjobs-related-links"><a href="/jobs/?search=ExxonMobil">See all ExxonMobil jobs &#8594;</a></p>\n'
)

print("\nextract_description")
desc = extract_description(CARD)
check("drops the header card", "ExxonMobil" in desc and "tjobs-badge" not in desc, True)
check("drops the apply CTA", "Ready to apply?" not in desc, True)
check("drops the related-links line", "See all ExxonMobil jobs" not in desc, True)
check("keeps the posting text", desc.startswith("About us At ExxonMobil"), True)
# The whole point: the entity-encoded ellipsis has to survive decoding and land
# at the end, or job_quality_filter's check 4a cannot see it.
check("ends in a decoded ellipsis", desc.endswith("…"), True)
check("shorter than the card it came from", len(desc) < len(CARD) // 2, True)

# Tag substitution must not weld words together across a </p><p> boundary, and
# must not pad the result either — length is compared against a character floor.
two_paras = '<div class="tjobs-description"><p>First para.</p><p>Second para.</p></div>'
check("no word welding across tags", extract_description(two_paras), "First para. Second para.")

print("\nfallback for bodies without the card")
plain = "<p>A hand-written posting with no template around it.</p>"
check("falls back to the whole body", extract_description(plain),
      "A hand-written posting with no template around it.")
check("empty body stays empty", extract_description(""), "")
check("None body stays empty", extract_description(None), "")

print("\npost_to_filter_job feeds the filter the extracted text")
post = {"id": 1, "title": {"rendered": "Senior Software Engineer"},
        "content": {"rendered": CARD}, "meta": {"_company_name": "ExxonMobil"},
        "link": "https://techjobs360.com/job/1"}
job = post_to_filter_job(post)
check("description is the extracted text", job["description"].endswith("…"), True)
check("company comes from meta", job["company"], "ExxonMobil")

print("\nthe purge path now sees the excerpt (--purge-truncated)")
ok, reason, _ = is_high_quality_job(job, require_full_description=True)
check("excerpt-only card is rejected", ok, False)
check("rejected for truncation, not something else", "runcated" in reason, True)

print("\nthe nightly unattended path still keeps it (no --purge-truncated)")
ok, reason, _ = is_high_quality_job(job, require_full_description=False)
check("excerpt-only card is kept", ok, True)

# A genuine full posting must survive the strict path, or --purge-truncated
# would take the good listings out along with the backlog.
full = ("We are hiring a Senior Software Engineer to build and operate our "
        "distributed data platform. You will design services in Python and Go, "
        "own them in production, and work with product teams on the roadmap. ") * 6
full_post = {"id": 2, "title": {"rendered": "Senior Software Engineer"},
             "content": {"rendered": f'<div class="tjobs-description"><p>{full}</p></div>'},
             "meta": {"_company_name": "Acme Corp"}, "link": "https://techjobs360.com/job/2"}
ok, reason, _ = is_high_quality_job(post_to_filter_job(full_post), require_full_description=True)
check("full posting survives the strict path", ok, True)

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All cleanup-extraction tests passed.")
