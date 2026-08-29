# TechJobs360 — Automated ATS Job Scraper & Publisher

Automatically scrapes and publishes high-quality tech jobs from **100+ ATS platforms** to [techjobs360.com](https://www.techjobs360.com) — **fully automated via GitHub Actions**.

Combines two sources:
1. **Free ATS Scraper** — Public APIs (Greenhouse, Lever, Ashby, etc.) for startups and scale-ups
2. **Paid Apify Source** (optional) — Enterprise ATS platforms (Workday, iCIMS, etc.) for MNCs

## How It Works

```
GitHub Actions (Daily)
    ↓
collect_and_publish.py
    ├─→ ats_scraper.py          [Free: Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee]
    └─→ apify_source.py         [Paid: Workday, iCIMS, SuccessFactors, Taleo, Oracle, Phenom, ...]
    ↓
Deduplicate → Filter (India/Tech) → Publish to WordPress
```

## Features

### 📌 Dual Source Coverage
- **Free Sources:** Public JSON endpoints, zero cost, unlimited volume
- **Paid Source (Apify):** Enterprise ATS platforms, ~$0.012 per job, AI-enriched data

### 🎯 Smart Filtering
- **Geographic:** India-only + Remote options
- **Technical:** Software, Data Science, Cloud/DevOps, Mobile, QA roles
- **Deduplication:** Never publishes the same job twice
- **Time-based:** Configurable time window (7d/30d/90d)

### 📊 AI Enrichment (Apify)
- Core responsibilities (extracted and summarized)
- Skills required (structured list)
- Experience level (Junior/Mid/Senior)
- Work arrangement (Remote/Hybrid/Office)
- Salary ranges (when available)

### 🚀 Automatic Publishing
- Daily scheduled runs (6 AM IST / 00:30 UTC)
- Per-domain caps (spread jobs across categories)
- Duplicate prevention via ledger
- WordPress REST API integration

## Data Quality

Every job published:
- ✅ Has a **real employer apply URL** (direct link, not aggregator)
- ✅ Verified location (India or Remote)
- ✅ Verified tech domain
- ✅ Structured data for SEO (JSON-LD JobPosting)

## Setup

### 1️⃣ Prerequisites

- GitHub repository (fork this repo)
- WordPress with REST API enabled
- WordPress user with Editor+ role and App Password

Optional (for Apify):
- Apify account (https://apify.com) with credits

### 2️⃣ Add GitHub Secrets

Go to **Settings → Secrets and variables → Actions → New repository secret:**

| Secret | Value |
|--------|-------|
| `TECHJOBS_WP_URL` | `https://yoursite.com` |
| `TECHJOBS_WP_USERNAME` | WordPress username (not email) |
| `TECHJOBS_WP_APP_PASSWORD` | WordPress App Password |
| `TELEGRAM_BOT_TOKEN` | (Optional) Telegram bot token for alerts |
| `TELEGRAM_CHAT_ID` | (Optional) Telegram chat ID for alerts |
| `INDEXNOW_KEY` | (Optional) IndexNow key for search indexing |
| `APIFY_TOKEN` | (Optional) Apify API token for paid source |

### 3️⃣ Add GitHub Variables (Optional)

Go to **Settings → Secrets and variables → Variables → New repository variable:**

| Variable | Value | Default |
|----------|-------|---------|
| `APIFY_MAX_JOBS` | Max jobs per Apify run | 35 |

### 4️⃣ Enable GitHub Actions

Go to **Actions** tab → Click **"I understand my workflows, go ahead and enable them"**

### 5️⃣ Test

Go to **Actions** → **TechJobs360 — Daily Job Scraper & Publisher** → **Run workflow**

Optionally:
- Check **"Collect and report without publishing"** for a dry-run
- Check **"Also pull MNC jobs from the paid Apify source"** to include paid jobs

## Usage

### Manual Run (Local)

```bash
# Set credentials
export TECHJOBS_WP_URL="https://your-site.com"
export TECHJOBS_WP_USERNAME="wp_user"
export TECHJOBS_WP_APP_PASSWORD="xxxx xxxx xxxx xxxx"

# Set optional Apify token
export APIFY_TOKEN="your-apify-token"

# Dry-run (free sources only)
python collect_and_publish.py --dry-run

# Dry-run with Apify
python collect_and_publish.py --dry-run --with-apify

# Publish (free sources only)
python collect_and_publish.py --limit 50

# Publish with Apify
python collect_and_publish.py --with-apify --limit 50
```

### Workflow Run

1. Go to **Actions** tab
2. Select **"TechJobs360 — Daily Job Scraper & Publisher"**
3. Click **"Run workflow"** and configure:
   - **Collect and report without publishing:** Toggle for dry-run
   - **Max jobs to publish:** Leave blank or set a number
   - **Also pull MNC jobs from the paid Apify source:** Toggle to include Apify
   - **Re-probe ATS boards:** Toggle to refresh company registry (slow, ~5min)

## Configuration

### Scheduled Runs

The workflow runs **daily at 6 AM IST** (cron: `30 0 * * *`). To change:

Edit `.github/workflows/scrape_jobs.yml`:
```yaml
schedule:
  - cron: '30 0 * * *'  # Change to your preferred time (UTC)
```

### Domain Caps

Jobs are spread across domains to avoid flooding one category. Edit `collect_and_publish.py`:

```python
MONTHLY_DOMAIN_TARGETS = {
    "software-engineering": 250,      # Adjust per domain
    "data-science-ai": 200,
    "backend-developer": 150,
    # ... more domains
}
```

### Apify Configuration

For details on customizing:
- ATS platforms to target
- Job filtering (location, skills, time range)
- Budget management
- Cost optimization

See **[APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md)**

## Costs

### Free Sources
- **Cost:** $0
- **Volume:** Unlimited (depends on ATS board activity)
- **Update frequency:** Daily

### Paid Source (Apify)
- **Cost:** ~$0.012 per job returned
- **Example:** 35 jobs/day × $0.012 = $0.42/day = ~$12.60/month
- **Update frequency:** Configurable (daily/weekly)

### Cost Reduction
- Run weekly instead of daily → 85% savings
- Reduce `APIFY_MAX_JOBS` from 35 to 20 → 43% savings
- Target only essential ATS platforms → 20-40% savings

See [Cost Optimization](./APIFY_INTEGRATION.md#cost-optimization) in Apify docs.

## Architecture

### Source: `ats_scraper.py`
Scrapes free, public ATS JSON endpoints:
- Greenhouse API
- Lever API
- Ashby API
- Workable API
- SmartRecruiters API
- Recruitee API

### Source: `apify_source.py`
Uses Apify's **fantastic-jobs** actor for enterprise ATS:
- Workday
- iCIMS
- SuccessFactors
- Taleo
- Oracle Cloud
- Phenom
- CSoD, Eightfold, JobVite

See [APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md) for full details.

### Publishing: `techjobs360_pipeline.py`
Publishes jobs to WordPress:
- Creates post via REST API
- Assigns categories based on domain
- Sets featured image (AI-generated if not provided)
- Optimizes for SEO (JSON-LD JobPosting)

## Files

| File | Purpose |
|------|---------|
| `collect_and_publish.py` | Main entry point (orchestrates collection & publishing) |
| `ats_scraper.py` | Free ATS platforms scraper |
| `apify_source.py` | Apify actor wrapper (paid source) |
| `techjobs360_pipeline.py` | WordPress publisher |
| `discover_ats_boards.py` | Scans for new ATS boards to add |
| `.github/workflows/scrape_jobs.yml` | GitHub Actions workflow |
| `APIFY_INTEGRATION.md` | Detailed Apify setup & configuration |

## Monitoring

### Logs
Workflow logs appear in **Actions** → workflow run → **Collect and publish jobs** step

### Alerts (Optional)
If `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set:
- Receives alerts on publish completion
- Shows job counts per domain
- Notifies of errors

### Search Indexing (Optional)
If `INDEXNOW_KEY` is set:
- Automatically notifies Bing of new jobs
- Accelerates indexing

## Troubleshooting

### Workflow Fails
1. Check **Actions** → workflow run → logs
2. Verify GitHub secrets are set correctly
3. Verify WordPress credentials and API access

### Apify Not Working
1. Verify `APIFY_TOKEN` is set correctly
2. Check Apify account credit balance
3. See [Troubleshooting](./APIFY_INTEGRATION.md#monitoring--troubleshooting)

### No Jobs Published
1. Run with `--dry-run` to check collection
2. Verify WordPress URL and credentials
3. Check for duplicate-prevention ledger (`published_jobs.json`)

### Low Job Volume
1. Try enabling Apify for MNC jobs
2. Run `discover_ats_boards.py` to find new boards
3. Check filtering criteria (location, domain)

## Contributing

Found a bug? Missing a platform? Have ideas?

1. Check existing issues
2. Create a new issue with details
3. Submit a pull request

## Support

- **Issues & Questions:** GitHub Issues
- **Setup Help:** See setup section above
- **Apify-specific:** See [APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md)

## License

[Specify your license here, e.g., MIT]

---

**Last Updated:** 2026-08-29
**Status:** Production-ready
**Maintainer:** TechJobs360
