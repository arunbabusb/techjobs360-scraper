#!/usr/bin/env python3
"""Aggregate the posting history into original, citable market statistics.

Why this exists
---------------
Every indexable page on this site was a republished job posting — the same text
as the employer's own careers page and every other aggregator. That is why the
site has no organic traffic: there is nothing here that does not exist
elsewhere, so nothing to rank.

posted_jobs.json is the one asset that IS original: 51,807 postings observed
over time, with the company, location and date each was first seen. No other
site has this exact dataset. Aggregating it produces pages that answer real
questions ("what tech skills are most in demand?") with numbers nobody else
can copy, which is the opposite of what we spent a night deleting.

Data honesty
------------
The corpus carries no salary field, so this deliberately makes no salary
claims. Everything here is derived from job TITLES, which understates any
skill that tends to live in the description rather than the title — a Python
role advertised as "Backend Engineer" is not counted as Python. Every rendered
page states the sample size, the date range and that caveat, because a stats
page that hides its methodology is not credible and does not deserve to rank.

Usage:
    python job_market_stats.py --out market_stats.json
    python job_market_stats.py --print
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import json
import os
import re
import sys
from typing import Dict, List, Tuple

HISTORY_FILE = os.environ.get("TJ360_HISTORY_FILE", "posted_jobs.json")

# Minimum postings before a slice is reported. A "top city" built on nine
# listings is noise dressed as data, and publishing it would earn the thin
# -content reputation this work is meant to undo.
MIN_SAMPLE = 40

# Skill taxonomy. Each entry is (label, pattern).
#
# Ambiguous bare tokens are deliberately absent. A first pass used \bgo\b,
# \bai\b, \bml\b and \bjs\b: "go" matched "Go-To-Market Manager", and bare "ai"
# inflated AI to 6.27% of all postings — the single largest "skill" in the
# corpus, which was a measurement artefact rather than a finding. Anything
# whose name is also an English word needs a qualifier.
SKILL_PATTERNS: List[Tuple[str, str]] = [
    ("Python",           r"\bpython\b"),
    ("Java",             r"\bjava\b(?!script)"),
    ("JavaScript",       r"\bjavascript\b"),
    ("TypeScript",       r"\btypescript\b"),
    ("React",            r"\breact(?:\.?js|\s+native)?\b"),
    ("Angular",          r"\bangular\b"),
    ("Vue",              r"\bvue(?:\.?js)?\b"),
    ("Node.js",          r"\bnode\.?js\b"),
    (".NET",             r"\.net\b|\bdotnet\b"),
    ("C++",              r"c\+\+"),
    ("C#",               r"c#"),
    ("Go",               r"\bgolang\b|\bgo\s+developer\b|\bgo\s+engineer\b"),
    ("Rust",             r"\brust\s+(?:developer|engineer)\b|\brust\b(?=.*\b(?:developer|engineer)\b)"),
    ("PHP",              r"\bphp\b"),
    ("Ruby",             r"\bruby\b"),
    ("Kotlin",           r"\bkotlin\b"),
    ("Swift",            r"\bswift\b"),
    ("Scala",            r"\bscala\b"),
    ("SQL",              r"\bsql\b"),
    ("AWS",              r"\baws\b"),
    ("Azure",            r"\bazure\b"),
    ("Google Cloud",     r"\bgcp\b|\bgoogle cloud\b"),
    ("Kubernetes",       r"\bkubernetes\b|\bk8s\b"),
    ("Docker",           r"\bdocker\b"),
    ("Terraform",        r"\bterraform\b"),
    ("Salesforce",       r"\bsalesforce\b"),
    ("SAP",              r"\bsap\b"),
    ("ServiceNow",       r"\bservicenow\b"),
    ("Workday",          r"\bworkday\b"),
    ("Snowflake",        r"\bsnowflake\b"),
    ("Databricks",       r"\bdatabricks\b"),
    ("Spark",            r"\bspark\b"),
    ("Power BI",         r"\bpower\s?bi\b"),
    ("Tableau",          r"\btableau\b"),
]

# Role families, matched in order — first hit wins, so the specific ones lead.
ROLE_PATTERNS: List[Tuple[str, str]] = [
    ("Data Engineering",      r"\bdata engineer|\betl\b|\bdata platform\b"),
    ("Data Science & ML",     r"\bdata scientist|machine learning|\bml engineer\b|deep learning|computer vision|\bnlp\b|artificial intelligence"),
    ("DevOps & SRE",          r"\bdevops\b|\bsre\b|site reliability|\bplatform engineer\b|\binfrastructure engineer\b"),
    ("Cloud",                 r"\bcloud (?:engineer|architect|consultant)\b"),
    ("Security",              r"\bcyber|\binformation security\b|\bsecurity (?:engineer|analyst|architect)\b|\bciso\b|penetration test"),
    ("QA & Test",             r"\bqa\b|quality assurance|\bsdet\b|test (?:engineer|automation)|\btester\b"),
    ("Mobile",                r"\b(?:ios|android|mobile|flutter|react native)\s+(?:developer|engineer)\b"),
    ("Frontend",              r"\bfront[-\s]?end\b|\bui developer\b"),
    ("Backend",               r"\bback[-\s]?end\b"),
    ("Full Stack",            r"\bfull[-\s]?stack\b"),
    ("Database & BI",         r"\bdba\b|\bdatabase (?:administrator|engineer)\b|business intelligence|\bpower ?bi\b|\btableau\b"),
    ("ERP & Enterprise Apps", r"\bsap\b|\bsalesforce\b|\bservicenow\b|\bworkday\b|\boracle\b|\berp\b"),
    ("Hardware & Embedded",   r"\bembedded\b|\bfirmware\b|\bfpga\b|\basic\b|\bpcb\b|\bhardware engineer\b"),
    ("Engineering (other)",   r"\bmechanical\b|\bcivil\b|\bstructural\b|\belectrical\b|\bmanufacturing\b|\bprocess engineer\b"),
    ("Software Engineering",  r"\bsoftware\b|\bdeveloper\b|\bprogrammer\b|\bengineer\b"),
]

SENIORITY_PATTERNS: List[Tuple[str, str]] = [
    ("Intern / Graduate", r"\bintern\b|\binternship\b|\bgraduate\b|\bfresher|\btrainee\b|\bentry[-\s]level\b|\bcampus\b"),
    ("Junior",            r"\bjunior\b|\bjr\.?\b|\bassociate\b"),
    ("Lead / Principal",  r"\blead\b|\bprincipal\b|\bstaff\b|\barchitect\b|\bhead of\b|\bdirector\b|\bvp\b|\bchief\b"),
    ("Senior",            r"\bsenior\b|\bsr\.?\b"),
]
# Titles matching none of the above. Named for what it is: most job titles
# simply do not state a level, and calling that bucket "Mid-level" would
# invent a finding — it is 63% of the corpus, so the mislabel would be the
# single most prominent number on the page.
SENIORITY_DEFAULT = "Not stated"

REMOTE_PATTERN = re.compile(r"\bremote\b|\bwork from home\b|\bwfh\b|\banywhere\b|\bdistributed\b", re.I)

# Job boards and staffing aggregators that appear in the company field. They are
# not employers, and a "top hiring companies" list topped by Jobgether and
# JobRadars tells a reader nothing true about the market.
NON_EMPLOYER_COMPANIES = {
    "jobgether", "jobradars", "jobradars - au", "jobradars - us", "jobradars - uk",
    "company", "confidential", "undisclosed", "n/a", "na", "unknown",
    "recruitment", "recruiter", "staffing", "consultancy", "consulting services",
    "hiring", "various", "multiple", "client of", "our client",
}

# Cities worth reporting on. Free-text location strings are far too noisy to
# group by raw value — 6,331 distinct strings over 51,807 rows — so match known
# cities as substrings instead of trusting the field's structure.
CITIES: List[Tuple[str, str]] = [
    ("Bengaluru", r"bengaluru|bangalore"), ("Hyderabad", r"hyderabad"),
    ("Pune", r"\bpune\b"), ("Chennai", r"chennai"), ("Mumbai", r"mumbai"),
    ("Delhi NCR", r"\bdelhi\b|noida|gurgaon|gurugram"), ("Kolkata", r"kolkata"),
    ("Ahmedabad", r"ahmedabad"), ("Kochi", r"kochi|cochin"),
    ("London", r"\blondon\b"), ("Berlin", r"\bberlin\b"), ("Amsterdam", r"amsterdam"),
    ("Dublin", r"\bdublin\b"), ("Warsaw", r"warsaw"), ("Madrid", r"madrid"),
    ("New York", r"new york|\bnyc\b"), ("San Francisco", r"san francisco|bay area"),
    ("Seattle", r"seattle"), ("Austin", r"\baustin\b"), ("Boston", r"\bboston\b"),
    ("Chicago", r"chicago"), ("Los Angeles", r"los angeles"), ("Denver", r"denver"),
    ("Toronto", r"toronto"), ("Vancouver", r"vancouver"),
    ("Sydney", r"sydney"), ("Melbourne", r"melbourne"), ("Singapore", r"singapore"),
    ("Dubai", r"dubai"),
]

_SKILLS = [(label, re.compile(p, re.I)) for label, p in SKILL_PATTERNS]
_ROLES = [(label, re.compile(p, re.I)) for label, p in ROLE_PATTERNS if p]
_SENIORITY = [(label, re.compile(p, re.I)) for label, p in SENIORITY_PATTERNS if p]
_CITIES = [(label, re.compile(p, re.I)) for label, p in CITIES]


def load_history(path: str = HISTORY_FILE) -> List[Dict]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError(f"{path} should hold a list of postings, got {type(data).__name__}")
    return data


def classify_role(title: str) -> str:
    for label, pat in _ROLES:
        if pat.search(title):
            return label
    return "Other"


def classify_seniority(title: str) -> str:
    for label, pat in _SENIORITY:
        if pat.search(title):
            return label
    return SENIORITY_DEFAULT


def skills_in(title: str) -> List[str]:
    return [label for label, pat in _SKILLS if pat.search(title)]


def city_of(location: str) -> str:
    for label, pat in _CITIES:
        if pat.search(location):
            return label
    return ""


def is_employer(company: str) -> bool:
    c = (company or "").strip().lower()
    if len(c) < 2:
        return False
    if c in NON_EMPLOYER_COMPANIES:
        return False
    return not any(bad in c for bad in ("jobgether", "jobradars", "our client", "client of"))


def build_stats(records: List[Dict]) -> Dict:
    total = len(records)
    stamps = [r["first_seen"] for r in records if r.get("first_seen")]
    first = dt.datetime.utcfromtimestamp(min(stamps)).date() if stamps else None
    last = dt.datetime.utcfromtimestamp(max(stamps)).date() if stamps else None

    skills = collections.Counter()
    roles = collections.Counter()
    seniority = collections.Counter()
    cities = collections.Counter()
    companies = collections.Counter()
    monthly = collections.Counter()
    remote = 0
    skill_by_city: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    for r in records:
        title = (r.get("title") or "").strip()
        if not title:
            continue
        location = (r.get("location") or "").strip()
        company = (r.get("company") or "").strip()

        found = skills_in(title)
        skills.update(found)
        roles[classify_role(title)] += 1
        seniority[classify_seniority(title)] += 1

        if REMOTE_PATTERN.search(f"{title} {location}"):
            remote += 1

        city = city_of(location)
        if city:
            cities[city] += 1
            skill_by_city[city].update(found)

        if is_employer(company):
            companies[company] += 1

        if r.get("first_seen"):
            monthly[dt.datetime.utcfromtimestamp(r["first_seen"]).strftime("%Y-%m")] += 1

    def top(counter: collections.Counter, n: int, floor: int = 0):
        return [{"name": k, "count": v, "share_pct": round(100 * v / total, 2)}
                for k, v in counter.most_common(n) if v >= floor]

    return {
        "generated_utc": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "sample_size": total,
        "date_range": {"from": str(first), "to": str(last)},
        "monthly_volume": dict(sorted(monthly.items())),
        "skills": top(skills, 25),
        "roles": top(roles, 20),
        "seniority": top(seniority, 10),
        "cities": top(cities, 20, floor=MIN_SAMPLE),
        "companies": top(companies, 25, floor=5),
        "remote": {"count": remote, "share_pct": round(100 * remote / total, 2)},
        "skills_by_city": {
            city: [{"name": k, "count": v} for k, v in c.most_common(8)]
            for city, c in skill_by_city.items()
            if cities[city] >= MIN_SAMPLE
        },
    }


def _rows(items: List[Dict], label: str) -> str:
    out = []
    for i, it in enumerate(items, 1):
        out.append(
            f"<tr><td>{i}</td><td>{html.escape(it['name'])}</td>"
            f"<td>{it['count']:,}</td><td>{it['share_pct']}%</td></tr>"
        )
    return (
        f'<table class="tj360-stats"><thead><tr><th>#</th><th>{html.escape(label)}</th>'
        f"<th>Postings</th><th>Share</th></tr></thead><tbody>"
        + "".join(out) + "</tbody></table>"
    )


def render_html(stats: Dict) -> str:
    """Render the stats as a self-contained page body for WordPress."""
    s = stats
    rng = s["date_range"]
    methodology = (
        f'<p class="tj360-method"><strong>Method.</strong> Derived from '
        f'{s["sample_size"]:,} job postings collected between {rng["from"]} and '
        f'{rng["to"]}. Counts come from job <em>titles</em>, so a skill named only '
        f'in the body of a posting is not counted — a Python role advertised as '
        f'"Backend Engineer" does not appear under Python. Percentages are of all '
        f'postings in the sample, and a posting naming several skills counts once '
        f'for each. This dataset contains no salary information, so no pay figures '
        f'are given. Updated {s["generated_utc"]}.</p>'
    )
    parts = [
        "<h2>Most in-demand tech skills</h2>",
        _rows(s["skills"], "Skill / technology"),
        "<h2>Where the roles are</h2>",
        _rows(s["roles"], "Role family"),
        "<h2>Experience level</h2>",
        _rows(s["seniority"], "Level"),
        "<h2>Hiring by city</h2>",
        _rows(s["cities"], "City"),
        "<h2>Most active employers</h2>",
        "<p>Job boards and staffing aggregators are excluded — these are the "
        "organisations named as the hiring employer.</p>",
        _rows(s["companies"], "Employer"),
        f'<h2>Remote roles</h2><p>{s["remote"]["count"]:,} of {s["sample_size"]:,} '
        f'postings ({s["remote"]["share_pct"]}%) advertise remote or hybrid work.</p>',
        methodology,
    ]
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", default=HISTORY_FILE)
    ap.add_argument("--out", help="write stats JSON here")
    ap.add_argument("--html-out", help="write the rendered page body here")
    ap.add_argument("--print", action="store_true", dest="do_print")
    args = ap.parse_args()

    records = load_history(args.history)
    stats = build_stats(records)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(stats, fh, indent=2)
        print(f"wrote {args.out}")
    if args.html_out:
        with open(args.html_out, "w", encoding="utf-8") as fh:
            fh.write(render_html(stats))
        print(f"wrote {args.html_out}")
    if args.do_print or not (args.out or args.html_out):
        rng = stats["date_range"]
        print(f"{stats['sample_size']:,} postings, {rng['from']} to {rng['to']}")
        for section in ("skills", "roles", "seniority", "cities", "companies"):
            print(f"\n-- {section} --")
            for it in stats[section][:10]:
                print(f"  {it['count']:6,}  {it['share_pct']:5}%  {it['name']}")
        print(f"\nremote: {stats['remote']['count']:,} ({stats['remote']['share_pct']}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
