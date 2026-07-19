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
DESC = (
    "Join our technology-driven company. You will collaborate with teams "
    "across the business, manage stakeholder relationships and support our "
    "growth. We use modern software and offer competitive compensation, "
    "flexible working and career development opportunities for everyone."
)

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

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All quality-filter tests passed.")
