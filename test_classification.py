#!/usr/bin/env python3
"""
Offline unit tests for job role/seniority classification.

No network or API keys required — exercises job_scraper.classify_job and the
ROLE_CATEGORY_LABELS mapping directly. Run with:

    python3 test_classification.py

Exits non-zero if any case fails. These lock in the fix for the substring bug
(every "JavaScript Developer" used to be filed under Backend because "java" is a
substring of "javascript") and the families that used to fall through to "other"
with no category at all (Cybersecurity, Systems/Networking, Game, Design, AI…).
"""

import sys

from job_scraper import classify_job, ROLE_CATEGORY_LABELS

passed = 0
failed = 0


def check_role(title, description, expected_role, note=""):
    global passed, failed
    cls = classify_job(title, description)
    got = cls["role"]
    label = ROLE_CATEGORY_LABELS.get(got, "(none)")
    if got == expected_role:
        passed += 1
        print(f"  PASS  {title[:42]:42} -> {got} ({label})")
    else:
        failed += 1
        exp_label = ROLE_CATEGORY_LABELS.get(expected_role, "(none)")
        print(f"  FAIL  {title[:42]:42} -> got {got!r} ({label}); "
              f"expected {expected_role!r} ({exp_label}). {note}")


def check_category_assigned(title, description):
    """A real tech/engineering job must land in SOME category (not 'other')."""
    global passed, failed
    cls = classify_job(title, description)
    if cls["role"] != "other" and cls["role"] in ROLE_CATEGORY_LABELS:
        passed += 1
        print(f"  PASS  {title[:42]:42} -> categorised as {ROLE_CATEGORY_LABELS[cls['role']]}")
    else:
        failed += 1
        print(f"  FAIL  {title[:42]:42} -> NO category (role={cls['role']!r})")


def check_seniority(title, description, expected):
    global passed, failed
    got = classify_job(title, description)["seniority"]
    if got == expected:
        passed += 1
        print(f"  PASS  seniority {title[:38]:38} -> {got}")
    else:
        failed += 1
        print(f"  FAIL  seniority {title[:38]:38} -> got {got!r}, expected {expected!r}")


print("\n[1] Regression: substring bug must not misfile frontend/fullstack as backend")
check_role("Senior JavaScript Developer", "Build UIs in React and TypeScript",
           "frontend", "'java' must NOT match inside 'javascript'")
check_role("Frontend Developer", "HTML, CSS and modern JavaScript",
           "frontend", "title says frontend; must win over a JS mention")
check_role("Full Stack Engineer", "Work across a Python backend and a React frontend",
           "fullstack", "Full Stack must beat Backend+Frontend")
check_role("Full Stack Developer (Python/React)", "", "fullstack")

print("\n[2] Core software roles classify correctly")
check_role("Backend Engineer", "Design REST APIs in Go and Python", "backend")
check_role("React Developer", "Build component libraries", "frontend")
check_role("React Native Developer", "Ship cross-platform mobile apps", "mobile")
check_role("DevOps Engineer", "Kubernetes, Terraform, CI/CD pipelines", "devops")
check_role("Cloud Engineer", "AWS infrastructure and automation", "devops")
check_role("Data Scientist", "Statistical modelling and Python", "data")
check_role("Machine Learning Engineer", "Train and deploy deep learning models", "data")
check_role("AI Engineer", "Build LLM and generative AI products", "data")
check_role("QA Automation Engineer", "Selenium and Cypress test suites", "qa")

print("\n[3] Families that used to fall through to 'other' now get a category")
check_category_assigned("Cybersecurity Engineer", "Penetration testing and threat detection")
check_category_assigned("Network Engineer", "Configure Cisco routers and firewalls")
check_category_assigned("Systems Engineer", "Linux administration and automation")
check_category_assigned("UX Designer", "Design product flows in Figma")
check_category_assigned("Game Developer", "Build gameplay systems in Unity")
check_category_assigned("Engineering Manager", "Lead a team of 8 engineers")
check_category_assigned("AI Engineer", "Generative AI products")
check_role("Cybersecurity Engineer", "Penetration testing", "security")
check_role("Network Engineer", "Cisco, firewalls", "systems")
check_role("Engineering Manager", "Lead a backend team", "engineering_management",
           "must not be plain project_management")

print("\n[4] Classic engineering disciplines")
check_role("Mechanical Engineer", "SolidWorks, HVAC design", "mechanical")
check_role("Electrical Engineer", "PCB design and power systems", "electrical")
check_role("Civil Engineer", "Structural design for bridges", "civil")
check_role("Aerospace Engineer", "Aircraft structures", "mechanical", "folded into mechanical")
check_role("Chemical Engineer", "Process design for a refinery", "chemical")

print("\n[5] Substring false-positives must NOT create wrong categories")
# 'html' must not trigger data via 'ml'; a plain HTML/markup role is frontend.
check_role("HTML Email Developer", "Hand-code responsive HTML email templates", "frontend",
           "'ml' inside 'html' must not classify as Data")

print("\n[6] Generic software titles get the neutral fallback, specifics still win")
check_role("Software Engineer", "We are hiring", "software", "generic -> Software Engineering")
check_role("Software Developer", "", "software")
check_role("Senior Software Engineer (Remote)", "", "software")
check_role("Backend Software Engineer", "Build APIs in Go", "backend",
           "specific role must beat the generic fallback")
check_role("Software Engineer - Machine Learning", "Train models", "data",
           "ML signal must beat the generic fallback")
check_role("Business Development Manager", "Drive sales pipeline", "other",
           "sales title must NOT be swept into Software Engineering")

print("\n[7] Non-tech roles must NOT be mis-tagged via a stray description keyword")
# The live backfill exposed sales listings tagged Data & AI because the JD said "data".
check_role("Core Enterprise Account Executive", "Sell our data platform to enterprises",
           "other", "sales role + 'data' in JD must stay 'other'")
check_role("Enterprise Account Executive", "Experience selling to React teams a plus",
           "other", "lone 'react' in a sales JD must not become Frontend")
check_role("Recruiter", "Hire data engineers and Python developers", "other",
           "a recruiter JD listing tech terms must stay 'other'")
# But a title-less role with a genuinely specific description signal still classifies.
check_role("Engineer", "Senior data scientist building ML pipelines", "data",
           "specific multi-word desc signal still assigns a category")

print("\n[8] Seniority detection (word-boundary)")
check_seniority("Senior Software Engineer", "", "senior")
check_seniority("Junior Developer", "Entry level role", "junior")
check_seniority("Graduate Engineer Trainee", "Campus hiring", "junior")
check_seniority("Software Engineer", "We are a fast-growing startup", "unspecified")

print("\n" + "=" * 70)
print(f"RESULT: {passed} passed, {failed} failed")
print("=" * 70)
sys.exit(1 if failed else 0)
