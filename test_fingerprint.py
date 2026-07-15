#!/usr/bin/env python3
"""Focused tests for the content dedup fingerprint. Covers the three
duplicate patterns the third-party vendor flagged on the live homepage:

  1. "Backend Developer — The Dash Group Ltd"        (entity-suffix noise)
  2. "Looking for Java Backend Developer at New York F2F"  (title contains loc)
  3. "Java Backend Developer (Kotlin)"               (identical repeats)

Run: python test_fingerprint.py    (exits non-zero on any failure)
"""
import sys

from job_scraper import (
    job_fingerprint,
    _normalize_company_for_fp,
    _normalize_title_for_fp,
    _normalize_location_for_fp,
)

FAIL = 0


def _check(label, actual, expected):
    global FAIL
    ok = actual == expected
    print(f"  {'PASS' if ok else 'FAIL'}: {label}")
    if not ok:
        print(f"    expected: {expected!r}")
        print(f"    actual:   {actual!r}")
        FAIL += 1


print("Company normalisation")
_check("entity suffix stripped", _normalize_company_for_fp("The Dash Group Ltd"), "dashgroup")
_check("alt suffix stripped",    _normalize_company_for_fp("Dash Group Limited"), "dashgroup")
_check("no suffix",              _normalize_company_for_fp("Dash Group"), "dashgroup")
_check("descriptive words kept", _normalize_company_for_fp("Acme Technologies"), "acmetechnologies")
_check("unicode folded",         _normalize_company_for_fp("Café Inc"), "cafe")
_check("empty input",            _normalize_company_for_fp(""), "")

print("\nTitle normalisation")
_check("basic collapse",  _normalize_title_for_fp("Backend Developer"), "backenddeveloper")
_check("punctuation",     _normalize_title_for_fp("Backend Developer (Kotlin)"), "backenddeveloperkotlin")
_check("with location",   _normalize_title_for_fp("Looking for Java Backend Developer at New York F2F"),
       "lookingforjavabackenddeveloperatnewyorkf2f")

print("\nLocation normalisation")
_check("comma trims tail", _normalize_location_for_fp("Bengaluru, Karnataka, India"), "bengaluru")
_check("state variant",    _normalize_location_for_fp("Bengaluru"), "bengaluru")
_check("empty",            _normalize_location_for_fp(""), "")

print("\nVendor case #1: 'Backend Developer — The Dash Group Ltd' duplicates")
fp_a = job_fingerprint("Backend Developer", "The Dash Group Ltd", "London")
fp_b = job_fingerprint("Backend Developer", "Dash Group Ltd",     "London, UK")
fp_c = job_fingerprint("Backend Developer", "Dash Group Limited", "London")
_check("A == B (suffix / trailing country vary)", fp_a, fp_b)
_check("A == C (Ltd vs Limited)",                  fp_a, fp_c)
_check("non-empty",                                bool(fp_a), True)

print("\nVendor case #2: 'Looking for Java Backend Developer at New York F2F'")
fp_a = job_fingerprint("Looking for Java Backend Developer at New York F2F",
                       "Acme Staffing", "New York")
fp_b = job_fingerprint("Looking for Java Backend Developer at New York F2F",
                       "Acme Staffing", "New York, NY, USA")
_check("A == B (city vs city+state+country)", fp_a, fp_b)

print("\nVendor case #3: 'Java Backend Developer (Kotlin)' duplicates")
fp_a = job_fingerprint("Java Backend Developer (Kotlin)", "Foo Corp", "Remote")
fp_b = job_fingerprint("Java Backend Developer (Kotlin)", "Foo Corporation", "Remote")
_check("A == B (Corp vs Corporation)", fp_a, fp_b)

print("\nSanity: different jobs must NOT collide")
frontend = job_fingerprint("Frontend Developer", "Dash Group Ltd", "London")
backend  = job_fingerprint("Backend Developer",  "Dash Group Ltd", "London")
_check("different titles -> different fp", frontend != backend, True)

# Two different companies both called 'Dash' should NOT collide. Descriptive
# tokens (Group, Systems) stay in the fingerprint precisely to prevent this.
dash_group = job_fingerprint("Backend Developer", "Dash Group Ltd", "London")
dash_sys   = job_fingerprint("Backend Developer", "Dash Systems Ltd", "London")
_check("Dash Group vs Dash Systems -> different fp", dash_group != dash_sys, True)

# Different cities should be different jobs (a global company hiring in two
# offices really is two roles, and the vendor asked for location in the key).
london = job_fingerprint("Backend Developer", "Dash Group Ltd", "London")
paris  = job_fingerprint("Backend Developer", "Dash Group Ltd", "Paris")
_check("London vs Paris -> different fp", london != paris, True)

print("\nEdge case: blank title AND company -> empty fingerprint")
_check("empty fingerprint", job_fingerprint("", "", "London"), "")

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All fingerprint tests passed.")
