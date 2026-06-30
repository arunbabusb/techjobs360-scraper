#!/usr/bin/env python3
"""Offline unit tests for job categorisation + canonical category names.

No network / WordPress credentials required: classify_job(),
seniority_category_terms() and the CANONICAL_CATEGORY_NAMES map are all pure.
Run with:  python3 test_categories.py
"""
import sys

import job_scraper as js


def _role(title, desc=""):
    return js.classify_job(title, desc)["role"]


# (title, expected role_key) — titles that previously fell into "other"/"software"
# and should now route to a specific category thanks to the expanded keywords.
ROLE_CASES = [
    ("Senior Backend Engineer (.NET Developer)", "backend"),
    ("Rust Developer", "backend"),
    ("Network Engineer", "devops"),
    ("Linux Systems Administrator", "devops"),
    ("Database Administrator (PostgreSQL)", "devops"),
    ("Security Architect", "security"),
    ("DevSecOps Engineer", "security"),
    ("Data Architect", "data"),
    ("Design Systems Lead", "design"),
    ("Technical Project Manager", "project_management"),
    ("Software Development Engineer II", "software"),
    ("Next.js Developer", "frontend"),
    # Regression: well-known cases must keep their existing buckets.
    ("Full Stack Developer", "fullstack"),
    ("AI Engineer - LLM / RAG", "genai"),
    ("Senior Mechanical Engineer", "mechanical"),
    ("QA Automation Engineer (SDET)", "qa"),
    ("Random Office Coordinator", "other"),
]


def test_role_routing():
    failures = []
    for title, expected in ROLE_CASES:
        got = _role(title)
        if got != expected:
            failures.append(f"  {title!r}: expected {expected!r}, got {got!r}")
    assert not failures, "Role routing mismatches:\n" + "\n".join(failures)


def test_canonical_names_cover_every_assignable_slug():
    """Every slug classify_job / seniority can assign must have a canonical
    display name, so name-healing can fix any auto-title-cased term."""
    missing = []
    for slug in js.ROLE_CATEGORY_SLUGS.values():
        if slug not in js.CANONICAL_CATEGORY_NAMES:
            missing.append(slug)
    for _name, slug in (js.OFF_CAMPUS_CATEGORY, js.FRESHER_CATEGORY):
        if slug not in js.CANONICAL_CATEGORY_NAMES:
            missing.append(slug)
    assert not missing, f"slugs with no canonical name: {missing}"


def test_genai_name_is_canonical():
    """The flagship fix: the 'genai' slug must map to 'GenAI & LLM', not the
    auto-title-cased 'Genai' the live site was showing."""
    assert js.CANONICAL_CATEGORY_NAMES["genai"] == "GenAI & LLM"
    assert js.CANONICAL_CATEGORY_NAMES["qa-testing"] == "QA & Testing"
    assert js.CANONICAL_CATEGORY_NAMES["ui-ux-design"] == "UI/UX Design"


def test_rename_helper_skips_when_name_matches():
    """_rename_job_category_if_stale must be a no-op (no HTTP) when the live
    name already equals the desired one."""
    js._JOB_CATEGORY_NAME_OK.clear()

    class _Boom:
        def post(self, *a, **k):
            raise AssertionError("should not POST when name already matches")

    changed = js._rename_job_category_if_stale(_Boom(), 999, "GenAI & LLM", "GenAI & LLM")
    assert changed is False
    assert 999 in js._JOB_CATEGORY_NAME_OK  # marked reconciled so it's not retried


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL  {t.__name__}\n{e}")
    print(f"\n{passed}/{len(tests)} tests passed")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
