"""Temporary read-only run: dry run of subcategory_fill plus a test of company job boards."""
import subcategory_fill
import ats_scraper

subcategory_fill.main(False)
for name, ats, token in [
    ("harman", "workday", "harman.wd3.myworkdayjobs.com/harman/HARMAN"),
    ("accenture", "workday", "accenture.wd103.myworkdayjobs.com/accenture/AccentureCareers"),
    ("cisco", "workday", "cisco.wd5.myworkdayjobs.com/cisco/Cisco_Careers"),
    ("wipro", "smartrecruiters", "Wipro"),
    ("capgemini", "smartrecruiters", "Capgemini"),
]:
    try:
        jobs, status = ats_scraper.scrape_company({"name": name, "ats": ats, "token": token})
        print(f"FEED|{name}|{ats}|{token}|{status}|{len(jobs)}|{[j['title'][:40] for j in jobs[:3]]}")
    except Exception as e:
        print(f"FEED|{name}|error {type(e).__name__}: {str(e)[:80]}")
