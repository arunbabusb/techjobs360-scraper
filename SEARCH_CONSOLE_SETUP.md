# TechJobs360 — Search Console & SEO Auto-Fix Setup

One-time setup. After this, everything runs automatically with zero intervention.

---

## What Was Fixed (automatically)

| Issue | Fix Applied |
|-------|-------------|
| Missing JobPosting schema | ✅ `techjobs360-seo-enhancer.php` v2.0 |
| Short/missing meta descriptions | ✅ Full descriptions with job count |
| No Open Graph / Twitter Card | ✅ Added with fallback image |
| Duplicate content / no canonicals | ✅ Canonical tags + pagination rel prev/next |
| Expired jobs causing soft-404 | ✅ Auto noindex past expiry |
| Search results indexed (thin content) | ✅ Noindex on `is_search()` |
| No WebSite schema | ✅ Added (enables Google Sitelinks Search Box) |
| No Organisation schema | ✅ Added |
| Sitemap never pinged | ✅ Pinged on every scraper run + on job publish |
| Google never notified of new jobs | ✅ Indexing API auto-submit (see below) |
| No salary structured data | ✅ Auto-parsed from description |
| Breadcrumb missing | ✅ BreadcrumbList schema on every job page |
| FAQ schema | ✅ 5-question FAQPage on homepage |

---

## One-Time Steps (5–10 minutes)

### Step 1 — Upload the two plugins to WordPress

Upload both files to `/wp-content/plugins/` and activate them:

1. `techjobs360-seo-enhancer.php` — put in its own folder: `techjobs360-seo-enhancer/`
2. `techjobs360-auto-indexer.php` — put in its own folder: `techjobs360-auto-indexer/`

**Or** use WP Admin → Plugins → Add New → Upload Plugin.

---

### Step 2 — Set up Google Indexing API (gets jobs indexed within minutes)

**2a. Enable the API**
1. Go to https://console.cloud.google.com/
2. Create a project (or pick existing one)
3. APIs & Services → Library → search **"Web Search Indexing API"** → Enable

**2b. Create Service Account**
1. APIs & Services → Credentials → Create Credentials → Service Account
2. Name: `TechJobs360 Indexer`
3. Click Done (no role needed)
4. Click the service account → Keys tab → Add Key → JSON → Download

**2c. Add service account to Search Console**
1. Open the downloaded JSON, copy `client_email` value
2. Go to https://search.google.com/search-console → your property → Settings → Users and permissions
3. Add user → paste email → set **Owner**

**2d. Configure the WordPress plugin**
1. WP Admin → Settings → Auto Indexer
2. Paste the full JSON file content into the "Google Service Account JSON" field
3. Tick "Enable Auto Indexing"
4. Click **Test Google Credentials** → should say ✅ valid
5. Click **Submit ALL Published Jobs Now** to backfill existing jobs

**2e. Add secret to GitHub Actions** (for CI auto-indexing)
1. GitHub repo → Settings → Secrets and variables → Actions → New repository secret
2. Name: `GOOGLE_CREDENTIALS_JSON`
3. Value: paste the full JSON file content
4. Save

After this, every time the scraper runs (4× daily), new job URLs are automatically submitted to Google for instant indexing.

---

### Step 3 — Bing Webmaster Tools (optional but recommended)

1. Go to https://www.bing.com/webmasters/
2. Add your site and verify ownership
3. Settings → API Access → copy the API key
4. WP Admin → Settings → Auto Indexer → paste Bing API Key → Save

---

### Step 4 — Verify in Search Console

After uploading the SEO plugin:

1. **Rich Results Test**: https://search.google.com/test/rich-results
   - Enter a job URL — should show "JobPosting" detected

2. **URL Inspection**: In Search Console, inspect any job URL → Request Indexing

3. **Coverage report**: Check for drops in "Discovered - currently not indexed"

---

## How the Auto-Indexing Works

```
GitHub Actions scraper (4× daily)
  │
  ├─ Scrapes & posts jobs to WordPress
  │
  ├─ Calls submit_new_jobs.py
  │     └─ Fetches URLs published in last 7 hours
  │     └─ Sends each to Google Indexing API (≤200/day free)
  │
  └─ Pings sitemap to Google + Bing

WordPress (real-time)
  │
  └─ techjobs360-auto-indexer plugin
        └─ transition_post_status → publish
        └─ Submits URL to Google Indexing API
        └─ Submits URL to Bing
        └─ Daily cron: pings sitemap
```

---

## Troubleshooting

**"HTTP 403 from Google Indexing API"**
- Service account email not added to Search Console as Owner
- Indexing API not enabled in Google Cloud Console

**"Could not obtain Google token"**
- JSON pasted incorrectly (make sure it's the full file, including `{ }`)
- Private key formatting issue (copy-paste the file, don't retype it)

**"No recent jobs found"**
- WordPress credentials might be wrong
- Jobs may already be published and older than the look-back window

**Jobs still not indexed after 48 hours**
- Check Search Console → URL Inspection → Last crawl date
- Verify the Indexing API submission log: WP Admin → Settings → Auto Indexer → Submission Log
