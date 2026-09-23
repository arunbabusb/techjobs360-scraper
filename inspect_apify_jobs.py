from techjobs360_pipeline import fetch_apify_jobs
jobs = fetch_apify_jobs()
print(f"Total jobs: {len(jobs)}")
for i, j in enumerate(jobs[:10]):
    print(f"{i+1}. Title: {j.get('title')} | Company: {j.get('company')} | Location: {j.get('location')} | URL: {j.get('url') or j.get('link')}")
