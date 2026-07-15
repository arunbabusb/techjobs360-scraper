#!/usr/bin/env python3
"""Tests for build_job_posting_jsonld() — the schema.org JobPosting JSON-LD
that Google Jobs indexes off. Bad values in this block can silently disqualify
the whole posting from rich results, so the tests focus on:

  * fields that were WRONG on main (directApply, employmentType, applicantLocationRequirements)
  * fields that were MISSING (baseSalary, skills, identifier)
  * fields we must NEVER emit empty (baseSalary with no numbers, skills=[])

Run: python test_jobposting_schema.py    (exits non-zero on any failure)
"""
import sys

from job_scraper import build_job_posting_jsonld

FAIL = 0


def _check(label, cond, detail=""):
    global FAIL
    print(f"  {'PASS' if cond else 'FAIL'}: {label}")
    if not cond:
        FAIL += 1
        if detail:
            print(f"    {detail}")


def _make(**overrides):
    defaults = dict(
        title="Senior Backend Engineer",
        plain_desc="Build APIs in Go.",
        company="Acme Corp",
        location="Bengaluru",
        apply_url="https://acme.example/careers/be",
        date_posted="2026-07-15",
        valid_through="2026-08-14",
        job_type_id=2,
        work_type="onsite",
        region_name="India",
        skills=["Go", "PostgreSQL"],
        salary_min=None,
        salary_max=None,
        salary_currency="",
        fingerprint="a" * 40,
        source="jsearch",
    )
    defaults.update(overrides)
    return build_job_posting_jsonld(**defaults)


print("Baseline schema shape")
s = _make()
_check("@context",              s.get("@context") == "https://schema.org")
_check("@type",                 s.get("@type") == "JobPosting")
_check("title present",         s.get("title") == "Senior Backend Engineer")
_check("hiringOrganization",    s["hiringOrganization"]["name"] == "Acme Corp")
_check("datePosted",            s["datePosted"] == "2026-07-15")
_check("validThrough",          s["validThrough"] == "2026-08-14")
_check("url = apply_url",       s.get("url") == "https://acme.example/careers/be")
_check("jobLocation.locality",  s["jobLocation"]["address"]["addressLocality"] == "Bengaluru")

print("\ndirectApply — WAS True hardcoded on main; must be False")
_check("directApply=False", s["directApply"] is False,
       detail=f"got {s['directApply']!r}")

print("\nemploymentType — WAS hardcoded FULL_TIME on main; must map from job_type_id")
_check("FT   → FULL_TIME",   _make(job_type_id=2)["employmentType"] == "FULL_TIME")
_check("PT   → PART_TIME",   _make(job_type_id=3)["employmentType"] == "PART_TIME")
_check("Cont → CONTRACTOR",  _make(job_type_id=248)["employmentType"] == "CONTRACTOR")
_check("Frl  → CONTRACTOR",  _make(job_type_id=5)["employmentType"] == "CONTRACTOR")
_check("Intn → INTERN",      _make(job_type_id=6)["employmentType"] == "INTERN")
_check("Temp → TEMPORARY",   _make(job_type_id=4)["employmentType"] == "TEMPORARY")
_check("unknown → FULL_TIME default", _make(job_type_id=9999)["employmentType"] == "FULL_TIME")

print("\nRemote location handling — WAS hardcoded 'Worldwide' on main")
s = _make(work_type="remote", region_name="India")
_check("jobLocationType=TELECOMMUTE",           s.get("jobLocationType") == "TELECOMMUTE")
_check("applicantLocationRequirements = India", s["applicantLocationRequirements"]["name"] == "India")

s = _make(work_type="remote", region_name="")
_check("empty region falls back to Worldwide",  s["applicantLocationRequirements"]["name"] == "Worldwide")

s = _make(work_type="onsite")
_check("onsite has no jobLocationType",              "jobLocationType" not in s)
_check("onsite has no applicantLocationRequirements", "applicantLocationRequirements" not in s)

print("\nbaseSalary — must be omitted when no numbers (empty is worse than missing)")
s = _make(salary_min=None, salary_max=None)
_check("no salary → no baseSalary key", "baseSalary" not in s)

s = _make(salary_min=100000, salary_max=140000, salary_currency="USD")
_check("baseSalary present",       "baseSalary" in s)
_check("MonetaryAmount",           s["baseSalary"]["@type"] == "MonetaryAmount")
_check("currency USD",             s["baseSalary"]["currency"] == "USD")
_check("QuantitativeValue.min",    s["baseSalary"]["value"]["minValue"] == 100000)
_check("QuantitativeValue.max",    s["baseSalary"]["value"]["maxValue"] == 140000)
_check("unitText YEAR",            s["baseSalary"]["value"]["unitText"] == "YEAR")

s = _make(salary_min=None, salary_max=140000, salary_currency="EUR")
_check("only max → only maxValue", "minValue" not in s["baseSalary"]["value"])
_check("EUR passthrough",          s["baseSalary"]["currency"] == "EUR")

s = _make(salary_min=100000, salary_currency="")
_check("no currency → USD default", s["baseSalary"]["currency"] == "USD")

print("\nskills — comma-joined string (Google accepts either form; string is safer)")
s = _make(skills=["Go", "PostgreSQL", "Kubernetes"])
_check("skills joined",     s["skills"] == "Go, PostgreSQL, Kubernetes")
_check("empty skills omit", "skills" not in _make(skills=[]))

s = _make(skills=[f"skill{i}" for i in range(20)])
_check("skills capped at 12", s["skills"].count(",") == 11)

print("\nidentifier — Google's dedup hint across the same posting at different URLs")
s = _make(fingerprint="abc123def456ghi789jkl012mno345", source="adzuna")
_check("identifier present",     "identifier" in s)
_check("identifier @type",       s["identifier"]["@type"] == "PropertyValue")
_check("identifier name=source", s["identifier"]["name"] == "adzuna")
_check("identifier value truncated to 24", len(s["identifier"]["value"]) == 24)

s = _make(fingerprint="", source="adzuna")
_check("no fingerprint → no identifier", "identifier" not in s)

print("\nEdge case: location missing → address minimally valid")
s = _make(location="")
_check("empty location still emits jobLocation.Place",     s["jobLocation"]["@type"] == "Place")
_check("no addressLocality when location empty", "addressLocality" not in s["jobLocation"]["address"])

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All JobPosting schema tests passed.")
