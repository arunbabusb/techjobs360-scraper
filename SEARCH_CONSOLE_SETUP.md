# Search Console & Auto Indexer — One-Time Setup (5 min)

After completing these steps every new job is automatically submitted to Google and Bing within seconds of publishing.

---

## Step 1 — Upload WordPress plugins

Upload both files to `wp-content/plugins/` (via cPanel File Manager or FTP) then activate in **WP Admin → Plugins**:

| File | What it does |
|---|---|
| `techjobs360-seo-enhancer.php` | JobPosting schema, noindex expired jobs, canonical tags, WebSite schema, FAQPage, OG tags |
| `techjobs360-auto-indexer.php` | Auto-submits each published job URL to Google Indexing API + Bing |

---

## Step 2 — Create a Google Cloud service account

1. Go to [console.cloud.google.com](https://console.cloud.google.com/) → select your project (or create one)
2. **APIs & Services → Library** → search "Indexing API" → **Enable**
3. **IAM & Admin → Service Accounts** → **Create Service Account**
   - Name: `techjobs360-indexer`
   - Role: none required at project level
4. Click the service account → **Keys** tab → **Add Key → Create new key → JSON** → Download

---

## Step 3 — Add the service account to Search Console

1. Open [Google Search Console](https://search.google.com/search-console) for your property
2. **Settings → Users and permissions → Add user**
3. Paste the `client_email` from the JSON file (looks like `techjobs360-indexer@your-project.iam.gserviceaccount.com`)
4. Set permission to **Owner** → Add

---

## Step 4 — Configure the WordPress plugin

1. **WP Admin → Settings → Auto Indexer**
2. Paste the entire contents of the downloaded JSON file into the **Google Service Account JSON** field
3. Click **Save Changes**
4. Click **Test Google Credentials** — you should see ✅ valid
5. (Optional) Paste your [Bing Webmaster Tools API key](https://www.bing.com/webmasters/tools) → Settings → API Access

---

## Step 5 — Add the GitHub secret

So the scraper workflow can also submit URLs:

1. GitHub → your repo → **Settings → Secrets and variables → Actions → New repository secret**
2. Name: `GOOGLE_CREDENTIALS_JSON`
3. Value: paste the entire JSON file contents
4. Save

---

## What happens automatically after setup

| Trigger | Action |
|---|---|
| Job published on WordPress | Plugin submits URL to Google Indexing API + Bing immediately |
| Scraper runs (4×/day) | Workflow pings `sitemap_index.xml` to Google + Bing |
| Scraper runs (4×/day) | Workflow submits all jobs published in the last 2 hours to Google Indexing API |
| Drafts published manually | `publish-drafts.yml` pings sitemaps after bulk publish |

---

## Troubleshooting

**"403 Forbidden" from Indexing API**
→ Make sure the service account email is added as **Owner** in Search Console (not just Viewer).

**"Token error" in plugin test**
→ Check that you pasted the *entire* JSON file, including the `private_key` field.

**Sitemap ping returns non-200**
→ Check that `WP_URL` secret matches your actual WordPress domain (e.g. `https://techjobs360.com`).

**Jobs still "Discovered — not indexed"**
→ After setup, allow 24-48 h for Google to process the Indexing API submissions. Check the plugin's **Submission Log** to confirm submissions are going through.
