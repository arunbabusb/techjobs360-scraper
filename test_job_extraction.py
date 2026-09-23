from techjobs360_pipeline import fetch_apify_jobs
jobs = fetch_apify_jobs()
for i, j in enumerate(jobs[:15]):
    company = j.get('organization') or j.get('org_linkedin_name') or j.get('company')
    loc = j.get('locations_derived')
    if isinstance(loc, list) and len(loc) > 0:
        loc_str = loc[0]
    else:
        loc_str = j.get('location') or 'India'
    print(f"{i+1}. {j.get('title')} at {company} ({loc_str})")
