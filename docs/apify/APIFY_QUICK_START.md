# Apify Integration — Quick Start Guide

This is a step-by-step setup guide for adding Apify's paid job source to TechJobs360.

## 30-Second Overview

TechJobs360 scrapes jobs from 100+ ATS platforms. Free sources reach startups. **Apify reaches large IT employers** (TCS, Infosys, Wipro, Cognizant, Accenture, etc.) using enterprise ATS that have no public API.

**Cost:** ~$0.012 per job (only pay for what you use)  
**Benefit:** AI-enriched job data + MNC coverage

## Step 1: Get Apify Credits

1. Go to https://apify.com
2. Sign up or log in
3. Go to **Settings** → **Billing**
4. Add credits (starts with free tier: ~$5 free monthly credits)
5. Note your balance

## Step 2: Get Your API Token

1. Go to https://apify.com/settings/integrations
2. Under **API tokens**, click **Create token**
3. Name it "techjobs360" or similar
4. Copy the token (looks like: `apify_xxx...`)
5. **Keep this secret** — don't share or commit to git

## Step 3: Add to GitHub

1. Go to your GitHub repository
2. Settings → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Name: `APIFY_TOKEN`
5. Value: Paste your API token
6. Click **Add secret**

### Optional: Set Spending Limit

1. Settings → **Secrets and variables** → **Variables**
2. Click **New repository variable**
3. Name: `APIFY_MAX_JOBS`
4. Value: `35` (or your preferred limit; default if not set)
5. Click **Add variable**

**Cost example:**
- 35 jobs × $0.012 = $0.42 per run
- Daily run = ~$12.60/month
- Weekly run = ~$1.68/month

## Step 4: Test Locally (Optional)

```bash
# Export your token
export APIFY_TOKEN="apify_xxxx..."

# Test with dry-run (no publishing)
python collect_and_publish.py --dry-run --with-apify --limit 5

# Expected output:
# [2026-08-29 12:00:00] Apify: requesting up to 5 jobs from 10 MNC ATS platforms (~$0.06 at free-tier rates).
# [2026-08-29 12:00:15] Apify: 42 rows returned, 5 usable after India/tech filtering.
# [DRY RUN] Would publish 5 jobs:
```

## Step 5: Run Workflow

1. Go to **Actions** tab
2. Select **"TechJobs360 — Daily Job Scraper & Publisher"**
3. Click **"Run workflow"**
4. Toggle: **"Also pull MNC jobs from the paid Apify source"** → ON
5. Click **"Run workflow"**
6. Monitor the run (refresh page)
7. Check the output in the **Collect and publish jobs** step

## Verify It Works

Check the workflow log. You should see:

```
[2026-08-29 12:00:00] Apify: requesting up to 35 jobs from 10 MNC ATS platforms (~$0.42 at free-tier rates).
[2026-08-29 12:00:15] Apify: run ended as SUCCEEDED after 15s. Skipping.
[2026-08-29 12:00:16] Apify: 128 rows returned, 42 usable after India/tech filtering.
[2026-08-29 12:00:17] Free ATS sources returned 67 jobs.
[2026-08-29 12:00:17] Apify source returned 42 jobs.
[2026-08-29 12:00:18] 109 collected, 0 already published, 109 new.
```

### Troubleshooting

| Error | Fix |
|-------|-----|
| `APIFY_TOKEN not set — skipping paid source.` | Token not in secrets; re-add to GitHub secrets |
| `run ended as FAILED` | Check Apify account has credits; add if needed |
| `usage hard limit reached` | Account out of credits; add more on Apify |
| `HTTP 401` | Token expired or invalid; regenerate on Apify |

## Disable Apify (Anytime)

**Option 1:** Don't toggle it in workflow runs  
**Option 2:** Remove the `APIFY_TOKEN` secret from GitHub  
**Option 3:** Just don't run with `--with-apify`

The system gracefully falls back to free sources. No code changes needed.

## Monitoring Costs

### Check Spending

```bash
curl -s "https://api.apify.com/v2/users/me?token=$APIFY_TOKEN" | jq '.data.limitedCreditMonthlyUsdLimit'
```

### See Job Cost

Every run logs the estimated cost:
```
Apify: requesting up to 35 jobs ... (~$0.42 at free-tier rates).
```

This is: `jobs_requested × $0.012 = estimated cost`

## Frequently Asked Questions

### Q: What if I run out of credits?
**A:** Add more at https://apify.com/settings/billing. Free tier renews monthly ($5 free).

### Q: Will jobs be published twice (free + Apify)?
**A:** No. The `dedupe()` function removes duplicates. If a job appears in both sources, it's published once.

### Q: Can I adjust which ATS platforms to target?
**A:** Yes. Edit `DEFAULT_ATS` in `apify_source.py`, or see [APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md#targeting-ats-platforms).

### Q: What if Apify fails?
**A:** Free sources continue working. The script logs the error and carries on with what it has. You never lose jobs.

### Q: Do I have to use Apify?
**A:** No. It's optional. Free sources alone provide unlimited jobs at zero cost.

### Q: How often should I run Apify?
**A:** Daily (current default) or weekly to save costs. Edit `.github/workflows/scrape_jobs.yml` to change.

### Q: Can I limit jobs to save money?
**A:** Yes. Set `APIFY_MAX_JOBS=20` (or lower) in GitHub variables.

## Next Steps

1. ✅ Add `APIFY_TOKEN` to GitHub secrets
2. ✅ (Optional) Add `APIFY_MAX_JOBS` to GitHub variables
3. ✅ Run workflow with Apify enabled
4. ✅ Verify jobs publish to your site
5. ✅ Monitor spending on Apify dashboard

## Additional Resources

- **Apify Dashboard:** https://apify.com/dashboard
- **Apify Account:** https://apify.com/settings
- **Apify Billing:** https://apify.com/settings/billing
- **Full Documentation:** See [APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md)

---

**Having trouble?** Check the workflow logs in GitHub Actions → your workflow run.

**Need help?** See [APIFY_INTEGRATION.md](./APIFY_INTEGRATION.md#troubleshooting) or create an issue.
