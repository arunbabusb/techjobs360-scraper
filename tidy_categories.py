#!/usr/bin/env python3
"""Tidy TechJobs360's blog categories (Arun, 22 Nov 2026: "category should be cleaned up").

Old job-copy posts stay where they are (Arun chose to keep them). This:
  * creates the career sections under Career Guide, with descriptions, so the
    blog has a clear structure (the daily career articles file into them);
  * gives Career Guide a description;
  * deletes categories with no posts (empty company pages that Google can
    still crawl), never the default category or Career Guide's sections;
  * moves posts out of "Uncategorized" into Career Guide when they are
    career articles, and lists the rest.
Dry run by default; --execute applies.
"""
import argparse, html, sys
import career_articles as ca

CAREER_GUIDE = 245
DESC = {
    "salary-offers": "Understand pay, offers, CTC, appraisals and negotiation.",
    "interview-prep": "Prepare for coding, system design and behavioural interviews.",
    "skills-roadmaps": "Roadmaps and skills to learn for in-demand tech roles.",
    "job-search-cv": "CVs, LinkedIn, referrals and finding the right openings.",
    "career-switch-freshers": "First jobs, career changes, gaps and moving between companies.",
    "ai-careers": "Careers in AI, machine learning and prompt engineering.",
    "life-at-work": "Growing at work: first 90 days, promotions, remote work and burnout.",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    cats = ca.wp("GET", "categories", params={"per_page": 100, "_fields": "id,name,slug,count,parent"})
    by_slug = {c["slug"]: c for c in cats}
    keep = {CAREER_GUIDE, 1}
    for cl in ca.ORDER:
        name, slug, _ = ca.TOPICS[cl]
        c = by_slug.get(slug)
        if c:
            keep.add(c["id"])
            print(f"exists  {name}")
            if a.execute:
                ca.wp("POST", f"categories/{c['id']}", {"description": DESC[slug], "parent": CAREER_GUIDE})
        else:
            print(f"create  {name} (under Career Guide)")
            if a.execute:
                keep.add(ca.wp("POST", "categories", {"name": name, "slug": slug, "parent": CAREER_GUIDE,
                                                      "description": DESC[slug]})["id"])
    if a.execute:
        ca.wp("POST", f"categories/{CAREER_GUIDE}", {"description":
              "Career guides for tech job seekers in India: pay and offers, interviews, skills, CVs, switching careers and AI careers."})
    for c in cats:
        if c["count"] == 0 and c["id"] not in keep and c["parent"] != CAREER_GUIDE:
            print(f"delete  empty category {html.unescape(c['name'])} ({c['slug']})")
            if a.execute:
                ca.wp("DELETE", f"categories/{c['id']}", params={"force": "true"})
    for p in ca.wp("GET", "posts", params={"categories": 1, "per_page": 50, "_fields": "id,title,categories"}):
        t = html.unescape(p["title"]["rendered"])
        career = any(w in t.lower() for w in ("salary", "career", "interview", "resume", "cv", "ctc", "lpa", "job search"))
        print(f"uncategorised: {t[:70]} -> {'Career Guide' if career else 'left as is'}")
        if a.execute and career:
            ca.wp("POST", f"posts/{p['id']}", {"categories": [CAREER_GUIDE]})
    print("Applied." if a.execute else "Dry run: nothing changed.")


if __name__ == "__main__":
    sys.exit(main())
