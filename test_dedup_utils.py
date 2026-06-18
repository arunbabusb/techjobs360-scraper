#!/usr/bin/env python3
"""Unit checks for dedup_utils. Run: python3 test_dedup_utils.py"""

import sys

from dedup_utils import (
    canonical_url,
    content_fingerprint,
    is_probable_duplicate,
    looks_job_specific,
    norm_compact,
)


def check(name, got, expected):
    ok = got == expected
    print(f"  [{'ok' if ok else 'FAIL'}] {name}: got={got!r} expected={expected!r}")
    return ok


def main() -> int:
    ok = True

    # canonical_url — strips tracking + www + trailing slash, keeps the job id,
    # sorts remaining params, so the same job under different links collapses.
    a = canonical_url("https://www.boards.greenhouse.io/acme/jobs/123?utm_source=li&gh_src=abc")
    b = canonical_url("http://boards.greenhouse.io/acme/jobs/123/?gh_src=xyz")
    ok &= check("canonical strips tracking -> equal", a == b, True)
    ok &= check("canonical keeps job id", a, "boards.greenhouse.io/acme/jobs/123")
    # Different job ids must NOT collapse.
    c = canonical_url("https://jobs.lever.co/acme/111")
    d = canonical_url("https://jobs.lever.co/acme/222")
    ok &= check("distinct lever ids differ", c != d, True)
    ok &= check("empty url -> empty", canonical_url(""), "")

    # content_fingerprint — stable for the same body, empty for thin bodies.
    body = "We are hiring a backend engineer to build scalable services. " * 4
    f1 = content_fingerprint("Acme Inc", body)
    f2 = content_fingerprint("Acme  Inc.", body)  # company punctuation/case
    ok &= check("fingerprint stable across company formatting", f1 == f2, True)
    ok &= check("fingerprint non-empty for real body", bool(f1), True)
    ok &= check("fingerprint empty for thin body", content_fingerprint("Acme", "too short"), "")

    # is_probable_duplicate — merges punctuation variants, never different levels.
    ok &= check(
        "en-dash vs hyphen merges",
        is_probable_duplicate(
            "Senior Machine Learning Engineer - Platform",
            "Senior Machine Learning Engineer – Platform",
        ),
        True,
    )
    ok &= check(
        "senior vs junior never merge",
        is_probable_duplicate("Senior Backend Engineer", "Junior Backend Engineer"),
        False,
    )
    ok &= check(
        "different discipline not merged",
        is_probable_duplicate("Backend Engineer", "Frontend Engineer"),
        False,
    )

    # looks_job_specific — used by the deletion path.
    ok &= check("greenhouse job url is specific", looks_job_specific("boards.greenhouse.io/acme/jobs/123"), True)
    ok &= check("generic careers page is not specific", looks_job_specific("acme.com/careers"), False)

    ok &= check("norm_compact", norm_compact("Sr. Data/AI Engineer!"), "srdataaiengineer")

    print("\ndedup_utils:", "ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
