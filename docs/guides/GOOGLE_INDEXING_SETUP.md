# Google Instant Indexing Setup Guide

This guide shows you how to set up Google Instant Indexing API to get your job posts indexed by Google within minutes instead of days.

## Prerequisites

- Google account with Search Console access
- Website verified in Google Search Console
- Python 3.11+

## Step 1: Enable Google Indexing API

1. Go to **[Google Cloud Console](https://console.cloud.google.com/)**
2. Create a new project or select existing one
3. Go to **APIs & Services → Library**
4. Search for **"Web Search Indexing API"** or **"Indexing API"**
5. Click **"ENABLE"**

## Step 2: Create Service Account

1. In Google Cloud Console, go to **APIs & Services → Credentials**
2. Click **"Create Credentials"** → **"Service Account"**
3. Enter details:
   - **Name:** `TechJobs360 Indexing Bot`
   - **Description:** `Service account for instant job indexing`
4. Click **"Create and Continue"**
5. **Grant role:** Select **"Owner"** (or just leave it blank)
6. Click **"Done"**

## Step 3: Download Credentials JSON

1. In **Credentials** page, click on the service account you just created
2. Go to **"Keys"** tab
3. Click **"Add Key"** → **"Create new key"**
4. Choose **JSON** format
5. Click **"Create"**
6. **Save the downloaded JSON file** as `service-account.json` in your scraper directory

## Step 4: Add Service Account to Search Console

**CRITICAL:** You must add the service account email to Search Console!

1. Open the downloaded JSON file and copy the **"client_email"** value
   - It looks like: `techjobs360-indexing-bot@your-project.iam.gserviceaccount.com`

2. Go to **[Google Search Console](https://search.google.com/search-console)**

3. Select your property (techjobs360.com)

4. Go to **Settings → Users and permissions**

5. Click **"Add user"**

6. Paste the service account email

7. Set permission to **"Owner"** or **"Full"**

8. Click **"Add"**

## Step 5: Install Google Auth Library

```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2
```

Or add to `requirements.txt`:
```
google-auth>=2.23.0
google-auth-oauthlib>=1.1.0
google-auth-httplib2>=0.1.1
```

## Step 6: Test the Setup

Run the script in dry-run mode first:

```bash
export WP_URL="https://techjobs360.com"
export WP_USERNAME="your-username"
export WP_APP_PASSWORD="xxxx xxxx xxxx xxxx"

python publish_and_index.py --dry-run
```

## Usage

### Option 1: Just Publish Drafts (No Google Indexing)

```bash
python publish_and_index.py
```

This will:
- ✅ Fetch all draft job_listing posts
- ✅ Publish them (draft → publish)
- ✅ Display published URLs

### Option 2: Publish + Submit to Google (RECOMMENDED)

```bash
python publish_and_index.py --google-indexing --credentials service-account.json
```

This will:
- ✅ Fetch all draft job_listing posts
- ✅ Publish them (draft → publish)
- ✅ Submit each URL to Google Indexing API
- ✅ Google crawls within minutes (instead of days)

### Option 3: Check What Will Be Published (Dry Run)

```bash
python publish_and_index.py --dry-run
```

This will:
- ✅ Show all draft jobs
- ❌ NOT publish anything (just preview)

## Expected Results

After running with `--google-indexing`:

1. **Immediate:** All jobs appear on techjobs360.com homepage
2. **Within 1 hour:** Google starts crawling submitted URLs
3. **Within 24 hours:** Jobs appear in Google Search results
4. **SEO Benefit:** Faster indexing = faster traffic!

## Quota Limits

**Google Indexing API limits:**
- **200 requests per day** (free tier)
- **Per-user quota:** May vary by project

If you have more than 200 draft jobs:
- Run the script in batches
- Or request quota increase in Google Cloud Console

## Troubleshooting

### "Failed to load Google credentials"

**Check:**
- JSON file path is correct
- JSON file is valid (open it in text editor)
- Service account email is added to Search Console

### "Google API returned: HTTP 403"

**Check:**
- Indexing API is enabled in Google Cloud Console
- Service account email is added to Search Console with Owner/Full permissions
- Website is verified in Search Console

### "Google API returned: HTTP 429 (Too Many Requests)"

**Solution:**
- You've hit the daily quota (200 requests)
- Wait 24 hours or request quota increase

### "No draft jobs found"

**Check:**
- Jobs might already be published
- Check WordPress admin: `/wp-admin/edit.php?post_type=job_listing&post_status=draft`

## Automation (Optional)

Add this to your GitHub Actions workflow to auto-publish and index after scraping:

```yaml
- name: Publish drafts and submit to Google
  env:
    WP_URL: ${{ secrets.WP_URL }}
    WP_USERNAME: ${{ secrets.WP_USERNAME }}
    WP_APP_PASSWORD: ${{ secrets.WP_APP_PASSWORD }}
    GOOGLE_CREDENTIALS: ${{ secrets.GOOGLE_CREDENTIALS_JSON }}
  run: |
    echo "$GOOGLE_CREDENTIALS" > service-account.json
    python publish_and_index.py --google-indexing --credentials service-account.json
```

Then add `GOOGLE_CREDENTIALS_JSON` to GitHub Secrets with the contents of your service-account.json file.

## Resources

- [Google Indexing API Documentation](https://developers.google.com/search/apis/indexing-api/v3/quickstart)
- [Google Search Console](https://search.google.com/search-console)
- [Google Cloud Console](https://console.cloud.google.com/)

## Support

If you encounter issues:
1. Check the error message carefully
2. Verify all setup steps above
3. Check Google Cloud Console logs
4. Test with a single URL first

---

**Created:** 2025-11-30
**Version:** 1.0
