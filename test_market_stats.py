#!/usr/bin/env python3
"""Tests for the market-stats aggregation.

These pages exist to replace syndicated job text with something original, so
the thing worth testing is not that the code runs — it is that the numbers are
honest. A stats page with a measurement artefact in it is the same thin-content
problem in a new costume, and it would be published under our own name rather
than an aggregator's.

Each test below pins a specific way the first version got a number wrong.

Run: python test_market_stats.py    (exits non-zero on any failure)
"""
import sys

import job_market_stats as m

FAIL = 0


def check(label, got, want):
    global FAIL
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}: {label}" + ("" if ok else f" -> got {got!r}, want {want!r}"))
    if not ok:
        FAIL += 1


print("\nskill matching does not fire on English words")
# The first pass used \bgo\b, \bai\b, \bml\b, \bjs\b. "Go" matched "Go-To-Market
# Manager" and bare "ai" made AI the largest skill in the corpus — an artefact,
# not a finding.
check("'Go-To-Market Manager' is not Go", "Go" in m.skills_in("go-to-market manager"), False)
check("'Golang Developer' is Go", "Go" in m.skills_in("golang developer"), True)
check("'Go Developer' is Go", "Go" in m.skills_in("go developer"), True)
check("'Retail Assistant' has no skills", m.skills_in("retail assistant"), [])
check("'Java Developer' is Java", "Java" in m.skills_in("java developer"), True)
check("'JavaScript Developer' is not Java",
      "Java" in m.skills_in("javascript developer"), False)
check("'JavaScript Developer' is JavaScript",
      "JavaScript" in m.skills_in("javascript developer"), True)
check("a title can carry several skills",
      sorted(m.skills_in("senior python developer with aws and kubernetes")),
      ["AWS", "Kubernetes", "Python"])

print("\naggregators are not reported as employers")
# A "top hiring companies" table topped by Jobgether and JobRadars tells the
# reader nothing true about who is hiring.
for bad in ("Jobgether", "JobRadars - AU", "Company", "Confidential", "our client Ltd"):
    check(f"{bad!r} excluded", m.is_employer(bad), False)
for good in ("Stripe", "GitLab", "L3Harris Technologies"):
    check(f"{good!r} kept", m.is_employer(good), True)

print("\nthe unmatched seniority bucket is named honestly")
# 63% of titles state no level. Calling that "Mid-level" would invent the
# single most prominent number on the page.
check("no level in title -> Not stated",
      m.classify_seniority("software engineer"), "Not stated")
check("'Senior' detected", m.classify_seniority("senior software engineer"), "Senior")
check("'Intern' detected", m.classify_seniority("software engineering intern"), "Intern / Graduate")

print("\nrole classification prefers the specific family")
check("data engineer", m.classify_role("senior data engineer"), "Data Engineering")
check("ml engineer", m.classify_role("machine learning engineer"), "Data Science & ML")
check("devops", m.classify_role("devops engineer"), "DevOps & SRE")
check("plain engineer falls through", m.classify_role("software engineer"), "Software Engineering")
check("non-tech falls to Other", m.classify_role("payroll analyst"), "Other")

print("\ncity matching")
check("Bangalore folds into Bengaluru", m.city_of("Bangalore, Karnataka"), "Bengaluru")
check("Noida folds into Delhi NCR", m.city_of("Noida, UP"), "Delhi NCR")
check("unknown location yields nothing", m.city_of("Elwyn, Delaware County"), "")
check("no duplicate city labels",
      len({c for c, _ in m.CITIES}), len(m.CITIES))

print("\nsmall slices are withheld")
records = (
    [{"title": "Python Developer", "company": "Acme", "location": "Bengaluru", "first_seen": 1781416962}] * 50
    + [{"title": "Java Developer", "company": "Acme", "location": "Kochi", "first_seen": 1781416962}] * 3
)
stats = m.build_stats(records)
cities = {c["name"] for c in stats["cities"]}
check("city above MIN_SAMPLE reported", "Bengaluru" in cities, True)
check("city below MIN_SAMPLE withheld", "Kochi" in cities, False)

print("\nrendered page carries its methodology")
htmlout = m.render_html(stats)
for needed in ("Method.", "job <em>titles</em>", "no salary information", "53"):
    check(f"page states {needed!r}", needed in htmlout, True)
check("no salary claim anywhere", "salary range" in htmlout.lower(), False)

print("\nreal corpus sanity")
try:
    real = m.load_history()
except FileNotFoundError:
    print("  SKIP: posted_jobs.json not present")
else:
    s = m.build_stats(real)
    check("sample size matches record count", s["sample_size"], len(real))
    check("shares never exceed 100%",
          all(i["share_pct"] <= 100 for i in s["skills"] + s["roles"] + s["cities"]), True)
    check("seniority buckets sum to the sample",
          sum(i["count"] for i in s["seniority"]), len(real))
    check("no aggregator in top employers",
          any(x["name"].lower().startswith(("jobgether", "jobradars")) for x in s["companies"]),
          False)

print()
if FAIL:
    print(f"{FAIL} test(s) FAILED")
    sys.exit(1)
print("All market-stats tests passed.")
