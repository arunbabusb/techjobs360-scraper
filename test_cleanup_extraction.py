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

import requests

import cleanup_junk_jobs
from cleanup_junk_jobs import (
    ScanIncomplete,
    extract_description,
    fetch_page,
    post_to_filter_job,
)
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

# Regression: the sibling backfill scripts match the description with a greedy
# <div>...</div> expression, which runs to the last </div> in the document and
# takes the apply CTA with it — 100 of 100 posts on page 61 measured that way.
# The stored HTML is also not well formed: descriptions open with a bare <div>
# and close with </p>, so there is no closing tag to anchor to. This card has
# that exact shape.
MALFORMED_CARD = (
    '<div class="tjobs-header-card">\n'
    '<div class="tjobs-company-name">Burjline Builders</div>\n'
    '<div class="tjobs-badges"><span class="tjobs-badge tjobs-loc">&#128205; Arlington, VA</span></div>\n'
    '</div>\n'
    '<div class="tjobs-skills"><span class="tjobs-skill">rag</span></div>\n'
    '<div class="tjobs-description">US Energy Windows is seeking a Remote Data Entry '
    'Specialist to maintain customer and project information.</p>\n'
    '<p>Key Responsibilities</p>\n'
    '<p>&#8226; Enter and verify records&#8230;</p>\n'
    '<div class="tjobs-apply-cta">\n'
    '<p class="tjobs-apply-msg">Ready to apply? Click below to view the full job posting '
    'on the company&#8217;s website.</p>\n'
    '<p><a class="tjobs-apply-btn">Apply for this Position &#8594;</a></div>\n'
    '<p class="tjobs-related-links"><a href="/jobs/">See all jobs &#8594;</a></p>\n'
)

print("\nmalformed card (no closing tag to anchor to)")
mal = extract_description(MALFORMED_CARD)
check("apply CTA does not leak in", "Apply for this Position" not in mal, True)
check("apply prompt does not leak in", "Ready to apply" not in mal, True)
check("related links do not leak in", "See all jobs" not in mal, True)
check("header card is dropped", "Burjline Builders" not in mal, True)
check("skills row is dropped", mal.startswith("US Energy Windows"), True)
# The CTA is ~600 characters of boilerplate; leaving it in was enough on its own
# to push a 500-character excerpt over the 900-character floor.
check("ends on the posting's own ellipsis", mal.endswith("…"), True)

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


# ---------------------------------------------------------------------------
# fetch_page: a slow host must not end the scan, and a broken one must not be
# mistaken for an exhausted one.
# ---------------------------------------------------------------------------
cleanup_junk_jobs.FETCH_BACKOFF = 0          # no real waiting in tests
cleanup_junk_jobs.SLEEP_BETWEEN_PAGES = 0


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("no payload")
        return self._payload


class FakeSession:
    """Replays a scripted list of outcomes; exceptions are raised, else returned."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


print("\nfetch_page retries transient failures")
posts = [{"id": 1}]
s = FakeSession([requests.exceptions.ReadTimeout("read timed out"),
                 FakeResponse(200, posts)])
check("recovers after a read timeout", fetch_page(s, 1), posts)
check("took two attempts", s.calls, 2)

s = FakeSession([FakeResponse(502, text="bad gateway"), FakeResponse(200, posts)])
check("recovers after a 502", fetch_page(s, 1), posts)

s = FakeSession([FakeResponse(200, None), FakeResponse(200, posts)])
check("recovers after malformed JSON", fetch_page(s, 1), posts)

print("\nfetch_page distinguishes 'no more pages' from 'could not read'")
s = FakeSession([FakeResponse(400, text='{"code":"rest_post_invalid_page_number"}')])
check("exhausted pagination returns []", fetch_page(s, 999), [])
check("exhaustion is not retried", s.calls, 1)

# The regression that mattered: a persistent 502 used to return [], which
# scan_for_junk reads as end-of-corpus — a short scan reported as a total.
s = FakeSession([FakeResponse(502, text="bad gateway")] * cleanup_junk_jobs.FETCH_ATTEMPTS)
try:
    fetch_page(s, 5)
    check("persistent 502 raises instead of returning []", "no exception", "ScanIncomplete")
except ScanIncomplete as e:
    check("persistent 502 raises ScanIncomplete", "502" in str(e), True)
check("exhausted every attempt", s.calls, cleanup_junk_jobs.FETCH_ATTEMPTS)

s = FakeSession([requests.exceptions.ConnectionError("refused")] * cleanup_junk_jobs.FETCH_ATTEMPTS)
try:
    fetch_page(s, 5)
    check("persistent connection error raises", "no exception", "ScanIncomplete")
except ScanIncomplete:
    check("persistent connection error raises ScanIncomplete", True, True)

print("\nan aborted scan never reaches the delete phase")
s = FakeSession([FakeResponse(200, [{"id": 1, "title": {"rendered": "Senior Software Engineer"},
                                     "content": {"rendered": CARD}, "meta": {}, "date": "2026-01-01"}]),
                 *([FakeResponse(503, text="unavailable")] * cleanup_junk_jobs.FETCH_ATTEMPTS)])
try:
    cleanup_junk_jobs.scan_for_junk(s, max_pages=10)
    check("scan_for_junk propagates the failure", "returned", "raised ScanIncomplete")
except ScanIncomplete:
    check("scan_for_junk propagates ScanIncomplete", True, True)

print("\ndelete_junk honours a time budget instead of being killed")
cleanup_junk_jobs.SLEEP_BETWEEN_DELETES = 0
cleanup_junk_jobs.WP_URL = "https://example.invalid"


class DeleteSession:
    def __init__(self):
        self.deleted = []

    def delete(self, url, params=None, timeout=None):
        self.deleted.append(url)
        return FakeResponse(200)


items = [{"id": i, "title": f"Job {i}"} for i in range(10)]

s = DeleteSession()
removed, failed, remaining = cleanup_junk_jobs.delete_junk(s, items)
check("no budget deletes everything", (removed, failed, remaining), (10, 0, 0))

# A budget already spent must stop before the first delete, not after it.
s = DeleteSession()
removed, failed, remaining = cleanup_junk_jobs.delete_junk(s, items, time_budget_min=-1)
check("expired budget deletes nothing", removed, 0)
check("expired budget reports all remaining", remaining, 10)
check("expired budget issued no requests", s.deleted, [])

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All cleanup-extraction tests passed.")
