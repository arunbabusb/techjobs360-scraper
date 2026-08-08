#!/usr/bin/env python3
"""Tests for the positive tech/engineering gate on ingest.

Everything else in job_quality_filter is a blocklist — reject titles matching
known-bad patterns. That is why a board called TechJobs360 published "Canine
Nutritionalist", "Yard Hygiene Operator", "Tax Senior Associate" and "Group
Financial Controller": nobody had written a pattern for them. The gate inverts
it, so a title has to read as a tech or engineering role to publish at all.

Scope is tech plus every engineering discipline — mechanical, civil,
structural, electrical, manufacturing — matching the categories config.yaml
already classifies against.

The gate is ingest-only. cleanup_junk_jobs.py and repair_half_posted_jobs.py
pin require_tech=False, because maintenance.yml runs the cleanup with --execute
unattended every night and would otherwise sweep every non-tech listing already
published into the Trash with nobody watching.

Run: python test_tech_gate.py    (exits non-zero on any failure)
"""
import sys

from job_quality_filter import is_high_quality_job, _is_tech_or_engineering_title

FAIL = 0


def check(label, got, want):
    global FAIL
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}: {label}" + ("" if ok else f" -> got {got!r}, want {want!r}"))
    if not ok:
        FAIL += 1


def accepts(title):
    return _is_tech_or_engineering_title(title.lower())


ACCEPT = [
    # software / data / IT
    "Senior Software Engineer", "React Native Developer", "Full Stack Developer",
    "DevOps Engineer", "Site Reliability Engineer", "Cloud Architect",
    "Data Engineer", "Machine Learning Engineer", "Computer Vision Engineer",
    "Chief Information Security Officer", "Penetration Tester",
    "QA Automation Engineer", "SDET", "Performance Tester",
    "Network Administrator", "Database Administrator", "IT Support Technician",
    "Salesforce CPQ Developer", "ServiceNow Technical Architect",
    "Technical Product Manager - Code Quality", "Engineering Manager",
    "UX Designer", "Product Designer", "Scrum Master", "Blockchain Developer",
    # every engineering discipline — the scope chosen for this board
    "Plant Electrical Engineer", "Civil Engineer (Woodland Creation)",
    "Mechanical Design Engineer", "Manufacturing Engineer",
    "Structural Engineer", "Process Engineer", "Aerospace Stress Engineer",
    "Embedded Firmware Engineer", "FPGA Design Engineer", "PCB Layout Engineer",
    "HVAC Project Engineer", "BIM Modeler", "Draughtsman", "Metallurgical Engineer",
    "Project manager Highway", "Robotics Technician",
    # shapes that broke earlier versions
    "IN_Associate_React & NodeJS developer_AI in Delivery_Advisory_Gurgaon",
    "Full-time | Management / Technology Consultant",
    "node.js developer", "C++ Developer", "Software Engineers",
    "Mesh & WIFI Device Tester", "QAD Techno functional Consultant",
    "Manager IT Masterdata - KH AMS", "Game Designer, Combat",
]

REJECT = [
    # the tail a blocklist never catches — all seen live on the site
    "Canine Nutritionalist", "Yard Hygiene Operator", "Tax Senior Associate",
    "Senior Payroll Analyst", "Group Financial Controller",
    "Account Development Representative", "Regional Sales Manager - South",
    "Head of Communications", "Assistant Professor", "hotel manager",
    "Senior Case Manager", "Media Relations Manager", "Sales Intern",
    "Customer Support Manager", "Compliance Analyst", "Agency Producer",
    "Retail Shipment Processing Associate", "Peer Worker - Illawarra",
    "Global Treasury Analyst", "Career Consultant OPEN RANK",
]

print("\naccepted — tech and engineering roles")
for t in ACCEPT:
    check(t[:58], accepts(t), True)

print("\nrejected — the non-tech tail")
for t in REJECT:
    check(t[:58], accepts(t), False)

print("\nseparator normalisation")
# Underscore is a word character, so \bdeveloper\b cannot see "developer_AI".
check("underscore-separated title", accepts("Senior_Backend_Developer_Remote"), True)
check("pipe-separated title", accepts("Hiring || ESRI Desktop Developer"), True)
check("dot survives for node.js", accepts("Node.js Engineer"), True)
check("plus survives for c++", accepts("C++ Engineer"), True)

print("\nthe gate is wired into is_high_quality_job")
FULL = ("We are hiring for this role to build and operate our distributed data "
        "platform. You will design services, own them in production, and work "
        "with product teams on the roadmap across a broad surface area. ") * 6

def verdict(title, **kw):
    return is_high_quality_job(
        {"title": title, "company": "Acme Corp", "description": FULL,
         "url": "https://example.com/j", "location": "Remote"}, **kw)

ok, reason, _ = verdict("Senior Payroll Analyst")
check("non-tech title rejected by default (ingest)", ok, False)
check("rejected for the right reason", "tech or engineering" in reason, True)

ok, _, _ = verdict("Senior Software Engineer")
check("tech title still accepted", ok, True)

ok, _, _ = verdict("Plant Electrical Engineer")
check("other-discipline engineering accepted", ok, True)

# The trap this parameter exists to avoid: maintenance.yml runs the cleanup
# with --execute unattended, so the delete path must not inherit the gate.
ok, _, _ = verdict("Senior Payroll Analyst", require_tech=False)
check("non-tech kept when require_tech=False (delete path)", ok, True)

print("\ncallers that must NOT inherit the gate")
import inspect
import cleanup_junk_jobs
import repair_half_posted_jobs

for mod in (cleanup_junk_jobs, repair_half_posted_jobs):
    src = inspect.getsource(mod)
    # Every call these modules make must opt out. Counting rather than a
    # substring test so adding a second call without the flag fails here
    # instead of on the live site at 03:00.
    calls = src.count("is_high_quality_job(")
    optouts = src.count("require_tech=False")
    check(f"{mod.__name__}: all {calls} call(s) opt out", optouts >= calls and calls > 0, True)

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All tech-gate tests passed.")
