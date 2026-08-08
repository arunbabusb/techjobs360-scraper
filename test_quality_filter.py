#!/usr/bin/env python3
"""Focused tests for the strong non-tech title rejection added after the
2026-07-18 live audit, which found these passing the filter (all seen
published on the site):

  Merchandiser (florist company), Patient Care Specialist,
  Learning and Development Coordinator, Business Development Executive
  Fresher, Senior Director Procurement.

The strong patterns reject on the TITLE alone — company boilerplate like
"we're a technology-driven team" in the description must not rescue them —
while a tech term in the title itself always wins.

Run: python test_quality_filter.py    (exits non-zero on any failure)
"""
import sys

from job_quality_filter import is_high_quality_job

# Realistic description: long enough, English, no spam markers, and it
# contains tech words ("technology", "software") the way real non-tech
# listings' company boilerplate does.
#
# It must also clear MIN_FULL_DESCRIPTION_LENGTH and not end in an ellipsis,
# or every case below is rejected on description length before the title logic
# these tests exist to exercise ever runs.
DESC = (
    "Join our technology-driven company. You will collaborate with teams "
    "across the business, manage stakeholder relationships and support our "
    "growth. We use modern software and offer competitive compensation, "
    "flexible working and career development opportunities for everyone. "
    "In this role you will own delivery end to end, from shaping the initial "
    "brief through to launch and the review that follows it. You will work "
    "closely with colleagues in operations, finance and marketing, and report "
    "into a supportive manager who invests in the people on the team. We hold "
    "regular one-to-ones, run a generous training budget and encourage staff "
    "to spend time each month on learning. Our benefits include private "
    "healthcare, a pension contribution above the statutory minimum, "
    "twenty-eight days of annual leave plus public holidays, and a hybrid "
    "arrangement of two days a week in the office. We are an equal "
    "opportunities employer and welcome applications from every background."
)
assert len(DESC) >= 900, f"fixture too short for the length gate: {len(DESC)}"
assert not DESC.rstrip().endswith(("…", "...", "..")), "fixture must not look truncated"

REJECT_TITLES = [
    "Merchandiser",
    "Patient Care Specialist",
    "Learning and Development Coordinator (Hybrid / Remote)",
    "Business Development Executive Fresher (Remote)",
    "Senior Director, Procurement",
    "Talent Acquisition Partner",
    "Recruitment Consultant",
    "Customer Success Manager",
    "Account Executive",
    "Inside Sales Representative",
    "Registered Nurse",
]

KEEP_TITLES = [
    "Procurement Systems Engineer",         # tech term in title vetoes
    "Customer Success Engineer",
    "Nurse Scheduling Software Developer",
    "Senior React JS Developer",
    "DevOps Engineer",
    "Java Developer ( Low Latency )",
    "SAP BO Consultant (SAP Analytics Cloud)",
    "Salesforce AgentForce Specialist/Developer(5-6yrsmust)",
    "Data Engineer - Multiple",
    "Staff Design Engineer",
    "QA & Testing Lead",
    "Practice Manager - Cloud, DevOps & AI Practice",
]

FAIL = 0


def job(title):
    return {"title": title, "company": "Acme Ltd", "description": DESC,
            "url": "https://example.com/job/1"}


print("Titles that must be REJECTED")
for t in REJECT_TITLES:
    ok, reason, _ = is_high_quality_job(job(t))
    status = "PASS" if not ok else "FAIL"
    print(f"  {status}: {t!r} -> {reason[:60]}")
    if ok:
        FAIL += 1

print("\nTitles that must be KEPT")
for t in KEEP_TITLES:
    ok, reason, _ = is_high_quality_job(job(t))
    status = "PASS" if ok else "FAIL"
    print(f"  {status}: {t!r} -> {reason[:60]}")
    if not ok:
        FAIL += 1

print("\nExcerpt-only descriptions must be rejected on ingest")
# A real Adzuna /search description: ~500 chars, cut mid-word, ellipsis-closed.
ADZUNA_EXCERPT = (
    "About the role In the position of Head of Product for Cloud Engineering, "
    "you will define the strategic direction for our essential platform "
    "functionalities. You will guide and support product engineering teams to "
    "provide significant value to our worldwide customer base. This leadership "
    "role involves overseeing a team of product managers, fostering a cohesive "
    "product approach across our development and operational, cloud "
    "capabilities, and database eng…"
)
EXCERPT_CASES = [
    ("truncated Adzuna snippet", ADZUNA_EXCERPT, False),
    ("short body, no ellipsis", "We need a Python developer. " * 8, False),
    ("full posting", DESC, True),
]
for label, desc, want_ok in EXCERPT_CASES:
    ok, reason, _ = is_high_quality_job(
        {"title": "Senior Software Engineer", "company": "Acme Corp",
         "description": desc, "location": "Remote", "url": "https://example.com/j"}
    )
    status = "PASS" if ok == want_ok else "FAIL"
    print(f"  {status}: {label} ({len(desc)} chars) -> {'accepted' if ok else reason[:52]}")
    if ok != want_ok:
        FAIL += 1

# The delete path must NOT inherit the ingest strictness: maintenance.yml runs
# cleanup_junk_jobs.py --execute nightly and would otherwise trash the whole
# published Adzuna backlog unattended.
ok, reason, _ = is_high_quality_job(
    {"title": "Senior Software Engineer", "company": "Acme Corp",
     "description": ADZUNA_EXCERPT, "location": "Remote", "url": "https://example.com/j"},
    require_full_description=False,
)
status = "PASS" if ok else "FAIL"
print(f"  {status}: same snippet with require_full_description=False -> "
      f"{'kept (no unattended purge)' if ok else reason[:52]}")
if not ok:
    FAIL += 1

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All quality-filter tests passed.")
