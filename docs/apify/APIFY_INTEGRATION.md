# Apify Integration for TechJobs360

This document explains how TechJobs360 integrates with Apify's **Career Site Job Listing API** to scrape job postings from large enterprise ATS platforms that don't expose public APIs.

## Overview

The TechJobs360 scraper has two data sources:

### 1. **Free ATS Scraper** (`ats_scraper.py`)
Covers companies that publish public JSON endpoints:
- **Platforms:** Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee
- **Companies:** Startup tech companies, scale-ups (Databricks, GitLab, Twilio, etc.)
- **Cost:** $0 — unlimited volume
- **Limitation:** Cannot reach large IT employers that use proprietary ATS platforms

### 2. **Paid Apify Source** (`apify_source.py`)
Covers large IT employers (MNCs) using enterprise ATS platforms:
- **Platforms:** Workday, iCIMS, SuccessFactors, Taleo, Oracle Cloud, Phenom, and more
- **Companies:** TCS, Infosys, Wipro, Cognizant, Accenture, Capgemini, etc.
- **Cost:** ~$0.012 per job returned (only pay for what you use)
- **Benefit:** AI-enriched job data (summary, responsibilities, key skills)

## Architecture

```
GitHub Actions Workflow (Daily)
    ↓
collect_and_publish.py
    ├─→ ats_scraper.scrape_all()        [Free sources]
    └─→ apify_source.fetch_jobs()        [Paid source, optional]
    ↓
Deduplicate & publish to WordPress
```

## Setup

### Prerequisites

1. **Apify Account** with credits
   - Sign up at https://apify.com
   - Add credits to your account (starts with free tier)
   - Get your API token from Settings → Integrations → API

2. **GitHub Secrets** (if using workflow automation)
   - `APIFY_TOKEN` — your Apify API token

3. **GitHub Variables** (optional)
   - `APIFY_MAX_JOBS` — max jobs per run (default: 35)

### Local Setup

```bash
# 1. Set the Apify token
export APIFY_TOKEN="your-apify-api-token"

# 2. (Optional) Set spending limit
export APIFY_MAX_JOBS=35

# 3. Run with Apify source
python collect_and_publish.py --with-apify --dry-run
```

### Workflow Setup

The workflow is already configured in `.github/workflows/scrape_jobs.yml`. To enable Apify:

1. Go to **Settings → Secrets and variables → Actions**
2. Add secret `APIFY_TOKEN` with your Apify API token
3. Add variable `APIFY_MAX_JOBS` with your desired job limit (default: 35)

When running the workflow manually:
- Check the **"Also pull MNC jobs from the paid Apify source"** checkbox
- Or the scheduled daily run can enable it via workflow code changes

## Configuration

### Budget Management

The `apify_source.py` module is designed to prevent overspending:

```python
MAX_JOBS_PER_RUN = int(os.getenv("APIFY_MAX_JOBS", "35"))
```

This is a **hard spend guard**. Cost calculation:
- **Per-job cost:** ~$0.012 (Apify free tier rate)
- **Example:** 35 jobs × $0.012 = $0.42 per run
- **Daily run:** $0.42 × 1 = $0.42/day
- **Monthly:** ~$12.60

To adjust spending:
```bash
# Spend less: reduce max jobs per run
export APIFY_MAX_JOBS=20

# Spend more: increase max jobs per run
export APIFY_MAX_JOBS=50
```

### Targeting ATS Platforms

By default, `apify_source.py` targets these platforms (where free sources cannot reach):

```python
DEFAULT_ATS = [
    "workday", "icims", "successfactors", "taleo", "oraclecloud",
    "phenompeople", "csod", "eightfold", "jobvite", "smartrecruiters",
]
```

To customize, edit `apify_source.py` or pass custom platforms when calling:

```python
from apify_source import fetch_jobs

# Get jobs from only Workday and iCIMS
jobs = fetch_jobs(ats=["workday", "icims"])
```

### Location & Skill Filtering

Jobs are automatically filtered for:
- **Location:** India or Remote
- **Domain:** Software, Technology, Data & Analytics, Engineering
- **Time Range:** Last 7 days (configurable)

Edit `build_input()` in `apify_source.py` to customize:

```python
def build_input(limit, time_range="7d", ats=None, locations=None):
    return {
        "timeRange": time_range,          # Change to "30d" for 30 days
        "locationSearch": locations or ["India"],  # Add more locations
        "ats": ats or DEFAULT_ATS,
        "aiTaxonomiesPrimaryFilter": [...],  # Customize skills
        # ... other fields
    }
```

## Usage

### Dry Run (No Publishing)

```bash
# Free sources only
python collect_and_publish.py --dry-run

# Including Apify
python collect_and_publish.py --dry-run --with-apify
```

### Publish Jobs

```bash
# Free sources only
python collect_and_publish.py

# Including Apify, max 40 jobs
python collect_and_publish.py --with-apify --limit 40

# Refresh ATS board registry first
python collect_and_publish.py --with-apify
python discover_ats_boards.py  # Run before publishing
```

### GitHub Actions Workflow

Use the **"TechJobs360 — Daily Job Scraper & Publisher"** workflow:

1. Go to **Actions** tab
2. Select "TechJobs360 — Daily Job Scraper & Publisher"
3. Click **"Run workflow"**
4. Configure inputs:
   - **Also pull MNC jobs from the paid Apify source:** `true` (to enable Apify)
   - **Max jobs to publish:** Leave blank for domain caps, or enter a number
   - **Collect and report without publishing:** Toggle for dry-run

## Actor Details

The Apify actor used: **`fantastic-jobs~career-site-job-listing-api`**

### What It Returns

Per job, the actor returns:
- `title` — Job title
- `organization` — Company name
- `location_type` — Job location
- `locations_derived` — List of location details
- `url` — Apply URL (direct link to employer)
- `date_posted` — When posted
- `date_valid_through` — Application deadline
- `source` — Which ATS platform
- `ai_core_responsibilities` — AI-extracted responsibilities
- `ai_requirements_summary` — AI-extracted requirements
- `ai_key_skills` — AI-extracted skill list
- `ai_work_arrangement` — Remote/hybrid/office
- `ai_experience_level` — Junior/mid/senior
- `ai_salary_min_value`, `ai_salary_max_value` — Salary range
- `ai_salary_currency` — Currency (e.g., INR, USD)
- `ai_salary_unit_text` — "YEAR", "MONTH", etc.

### Example Output

```json
{
  "title": "Senior Software Engineer",
  "organization": "TCS",
  "location_type": "India",
  "locations_derived": ["Bangalore", "Pune"],
  "url": "https://careers.tcs.com/careers/apply/senior-engineer",
  "date_posted": "2026-08-28T00:00:00Z",
  "ai_core_responsibilities": "Lead development of microservices...",
  "ai_requirements_summary": "5+ years Python, experience with Kubernetes...",
  "ai_key_skills": ["Python", "Kubernetes", "Docker", "Microservices"],
  "ai_work_arrangement": "hybrid",
  "ai_experience_level": "senior",
  "ai_salary_min_value": 1200000,
  "ai_salary_max_value": 1800000,
  "ai_salary_currency": "INR"
}
```

## Monitoring & Troubleshooting

### Check Credit Balance

```bash
curl -s "https://api.apify.com/v2/users/me?token=$APIFY_TOKEN" | jq '.data.limitedCreditMonthlyUsdLimit'
```

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| "usage hard limit reached" | Account credits depleted | Add more credits to Apify account |
| No jobs returned | Token invalid or incorrect ATS | Check `APIFY_TOKEN`, verify ATS platforms |
| Run times out (>5 min) | Too many jobs requested | Reduce `APIFY_MAX_JOBS` |
| High cost | Too many jobs per run | Reduce `APIFY_MAX_JOBS` or run less frequently |

### Logs

The script logs every step:

```
[2026-08-29 12:00:00] Apify: requesting up to 35 jobs from 10 MNC ATS platforms (~$0.42 at free-tier rates).
[2026-08-29 12:00:15] Apify: run ended as SUCCEEDED after 15s. Skipping.
[2026-08-29 12:00:16] Apify: 128 rows returned, 42 usable after India/tech filtering.
```

## Integration in `collect_and_publish.py`

The main entry point automatically:
1. Collects from free ATS sources
2. If `--with-apify` flag and `APIFY_TOKEN` set, adds Apify results
3. Deduplicates (multiple sources might return the same job)
4. Applies domain caps (spread across Software, Data Science, DevOps, etc.)
5. Publishes to WordPress

```python
def collect(use_apify=False, per_run_caps=None):
    jobs = ats_scraper.scrape_all()  # Free sources
    
    if use_apify:
        import apify_source
        extra = apify_source.fetch_jobs()
        jobs.extend(extra)
    
    jobs = ats_scraper.dedupe(jobs)  # Remove duplicates
    # ... apply caps and publish
```

## Cost Optimization

### Strategies to Minimize Costs

1. **Run Less Frequently**
   - Current: Daily (30 runs/month)
   - Alternative: Weekly (4 runs/month) — saves 85%
   - Set in workflow cron: `0 0 * * 0` (weekly, Sundays)

2. **Reduce Jobs Per Run**
   - Current: 35 jobs/run × $0.012 = $0.42/run
   - Set `APIFY_MAX_JOBS=20` → $0.24/run (43% savings)

3. **Target Specific ATS Platforms**
   - Instead of all 10, target only high-value ones:
   ```python
   # Only Workday and iCIMS (largest IT employers)
   DEFAULT_ATS = ["workday", "icims"]
   ```

4. **Conditional Enabling**
   - Use only when budget allows
   - Enable only on weekends for fresher data
   - Disable during low-traffic months

### Cost Examples

| Scenario | Jobs/Run | Runs/Month | Cost/Month |
|----------|----------|------------|-----------|
| Daily, 35 jobs | 35 | 30 | $12.60 |
| Weekly, 35 jobs | 35 | 4 | $1.68 |
| Daily, 20 jobs | 20 | 30 | $7.20 |
| Weekly, 20 jobs | 20 | 4 | $0.96 |

## Disabling Apify Temporarily

If you need to pause Apify (e.g., budget constraints):

### Workflow Level
Don't pass `--with-apify` flag in workflow runs

### Code Level
Comment out in `collect_and_publish.py`:
```python
# if use_apify:
#     import apify_source
#     extra = apify_source.fetch_jobs()
#     jobs.extend(extra)
```

The system gracefully degrades — free sources continue working.

## Next Steps

1. **Get Apify Token:**
   - Go to https://apify.com/login
   - Settings → Integrations → Copy API token

2. **Add to GitHub:**
   - Repository Settings → Secrets and variables
   - Add `APIFY_TOKEN` secret

3. **Test:**
   ```bash
   export APIFY_TOKEN="your-token"
   python collect_and_publish.py --dry-run --with-apify --limit 5
   ```

4. **Monitor:**
   - Check workflow logs in Actions tab
   - Verify jobs are published to techjobs360.com

## API Reference

### `fetch_jobs(limit=None, time_range="7d", ats=None, locations=None)`

Fetch jobs from Apify actor.

**Parameters:**
- `limit` (int): Max jobs to return (capped at `MAX_JOBS_PER_RUN`)
- `time_range` (str): "7d", "30d", "90d"
- `ats` (list): ATS platforms to query (defaults to `DEFAULT_ATS`)
- `locations` (list): Locations to search (defaults to ["India"])

**Returns:**
- List of normalized job dicts, ready for `publish_job_post()`
- Empty list if Apify not configured or request fails

**Example:**
```python
from apify_source import fetch_jobs

# Get up to 50 jobs from Workday and iCIMS in India, last 30 days
jobs = fetch_jobs(
    limit=50,
    time_range="30d",
    ats=["workday", "icims"],
    locations=["India"]
)
```

## References

- **Apify Platform:** https://apify.com
- **Fantastic Jobs Actor:** https://apify.com/actors/fantastic-jobs~career-site-job-listing-api
- **Apify Documentation:** https://docs.apify.com
- **Apify API Reference:** https://docs.apify.com/api/v2

---

**Last Updated:** 2026-08-29
**Status:** Production-ready
