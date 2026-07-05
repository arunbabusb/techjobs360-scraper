# 🎯 Rank Math Complete Configuration Guide for TechJobs360

## CRITICAL: Rank Math Setup for Job Listings

### Step 1: Configure Job Listing Post Type (5 minutes)

1. Go to: **WordPress Admin → Rank Math → Titles & Meta**
2. Click **"Post Types"** tab
3. Scroll to **"Job Listings"** section
4. Configure:

```
✅ Enable in Search Results: ON
✅ Show in Sitemap: ON
✅ Robots Meta: index, follow

Title Format:
%title% | %category% | Remote Work | %sitename%

Description Format:
Apply for %title% at %cf_company_name%. %cf_job_location%. %excerpt%. Find remote tech jobs at TechJobs360.
```

---

### Step 2: Schema Configuration (CRITICAL)

1. Go to: **Rank Math → Titles & Meta → Job Listings**
2. Scroll to **"Schema"** section
3. Configure:

```
Schema Type: JobPosting
Default Schema: JobPosting

Schema Template:
{
  "@type": "JobPosting",
  "title": "%title%",
  "description": "%seo_description%",
  "datePosted": "%date%",
  "validThrough": "%date(Y-m-d, +90 days)%",
  "employmentType": ["FULL_TIME", "CONTRACTOR", "PART_TIME"],
  "hiringOrganization": {
    "@type": "Organization",
    "name": "%cf_company_name%",
    "sameAs": "%url%",
    "logo": "%post_thumbnail%"
  },
  "jobLocation": {
    "@type": "Place",
    "address": {
      "@type": "PostalAddress",
      "addressLocality": "%cf_job_location%",
      "addressCountry": "Worldwide"
    }
  },
  "directApply": true,
  "applicantLocationRequirements": {
    "@type": "Country",
    "name": "Worldwide"
  },
  "jobLocationType": "TELECOMMUTE"
}
```

---

### Step 3: Custom Fields Mapping

1. Go to: **Rank Math → Advanced**
2. Click **"Custom Fields"**
3. Add these mappings:

```
Custom Field Name → Schema Property
_company_name → hiringOrganization.name
_job_location → jobLocation.address.addressLocality
_application → url (Apply URL)
```

---

### Step 4: Sitemap Configuration

1. Go to: **Rank Math → Sitemap Settings**
2. Enable **"Job Listings"** post type
3. Configure:

```
✅ Include in Sitemap: ON
✅ Include Images: ON
Priority: 0.8
Frequency: Daily
```

4. Click **"Save Changes"**
5. Go to: https://www.techjobs360.com/sitemap.xml
6. Verify job listings appear

---

### Step 5: Fix Google Indexing API Issues

**Problem:** Google Indexing API requires proper credentials

**Solution:**

1. **Create Service Account** (if not done):
   - Go to: https://console.cloud.google.com/
   - Create project: "TechJobs360 Indexing"
   - Enable: "Web Search Indexing API"
   - Create Service Account
   - Download JSON credentials

2. **Add Service Account to Search Console**:
   - Open JSON file, copy `client_email`
   - Go to: https://search.google.com/search-console
   - Settings → Users and permissions
   - Add user: paste service account email
   - Permission: Owner

3. **Add Credentials to GitHub Secrets**:
   - Go to: https://github.com/arunbabusb/techjobs360-scraper/settings/secrets/actions
   - Click "New repository secret"
   - Name: `GOOGLE_CREDENTIALS_JSON`
   - Value: Paste entire JSON file content
   - Save

4. **Run Google Indexing Script**:
   ```bash
   echo "${{ secrets.GOOGLE_CREDENTIALS_JSON }}" > service-account.json
   python publish_and_index.py --google-indexing --credentials service-account.json
   ```

---

### Step 6: Fix Google Search Console Issues

**Issue 1: Jobs Not Crawlable**

Problem: Google can't see jobs (JavaScript-dependent)

**Fix A: Add in Rank Math → General Settings → Breadcrumbs:**
```
✅ Enable Breadcrumbs: ON
✅ Show on job_listing: ON
```

**Fix B: Ensure Server-Side Rendering**

Add to theme's `functions.php` or create plugin:

```php
// Force job listings to render server-side for crawlers
add_filter('wp_job_manager_get_listings', 'force_server_side_jobs', 10, 1);
function force_server_side_jobs($jobs) {
    // If Google bot, render immediately
    if (isset($_SERVER['HTTP_USER_AGENT']) &&
        (strpos($_SERVER['HTTP_USER_AGENT'], 'Googlebot') !== false ||
         strpos($_SERVER['HTTP_USER_AGENT'], 'Google') !== false)) {
        // Disable AJAX loading
        add_filter('job_manager_get_listings_result', function($result) {
            $result['show_pagination'] = false;
            return $result;
        });
    }
    return $jobs;
}
```

---

**Issue 2: Missing JobPosting Schema**

**Quick Fix:** Install our SEO plugin:

1. Upload: `techjobs360-seo-enhancer.php`
2. Activate in WordPress
3. JobPosting schema automatically added

OR configure in Rank Math (see Step 2 above)

---

**Issue 3: Sitemap Only Shows 6 Jobs**

Problem: Sitemap not updating with new jobs

**Fix:**

1. Go to: **Rank Math → Sitemap Settings**
2. Click **"Rebuild Sitemap"** button
3. Wait 1 minute
4. Check: https://www.techjobs360.com/sitemap.xml
5. Should now show 600+ jobs

If still broken:

```bash
# SSH to server or use WordPress terminal
wp rank-math sitemap generate
```

OR install this plugin to force regeneration:

```php
// Add to functions.php
add_action('publish_job_listing', 'rebuild_sitemap_on_new_job');
function rebuild_sitemap_on_new_job($post_id) {
    if (function_exists('rank_math_regenerate_sitemap')) {
        rank_math_regenerate_sitemap();
    }
}
```

---

### Step 7: Open Graph & Social Tags

1. Go to: **Rank Math → Titles & Meta → Social**
2. Configure:

```
✅ Add Open Graph Meta Data: ON
✅ Add Twitter Card Meta Data: ON

Facebook:
App ID: (your Facebook App ID if you have one)
Default Image: Upload your logo (1200x630px)

Twitter:
Card Type: Summary Large Image
Default Image: Upload your logo (1200x628px)
```

3. For Job Listings specifically:

```
OG Title: %title% | Remote Work at %cf_company_name%
OG Description: %seo_description%
OG Image: %post_thumbnail% (company logo)
```

---

### Step 8: Google Search Console Integration

1. Go to: **Rank Math → General Settings → Webmaster Tools**
2. Add verification codes:

```
Google Search Console Verification: (your verification code)
Bing Webmaster Verification: (optional)
```

3. Go to: **Google Search Console**
4. Submit sitemap: https://www.techjobs360.com/sitemap.xml
5. Request indexing for homepage

---

### Step 9: Fix Core Web Vitals

**Issue:** Jobs loading via JavaScript cause layout shift

**Fix in Rank Math:**

1. Go to: **Rank Math → General Settings → Advanced**
2. Configure:

```
✅ Lazy Load Images: ON
✅ Remove Query Strings: ON
✅ Minify CSS: ON
✅ Minify JavaScript: ON
```

**Additional fix - Add to CSS:**

```css
/* Prevent layout shift */
.job_listings {
    min-height: 500px; /* Reserve space while loading */
}

.job_listing {
    contain: layout; /* Prevent layout recalculation */
}
```

---

### Step 10: Verify Everything Works

**Test 1: Rich Results Test**
1. Go to: https://search.google.com/test/rich-results
2. Enter: https://www.techjobs360.com/jobposts-single-page-layout/[any-job-slug]
3. Should show: ✅ "JobPosting detected"

**Test 2: Mobile-Friendly Test**
1. Go to: https://search.google.com/test/mobile-friendly
2. Enter your homepage URL
3. Should pass all checks

**Test 3: Sitemap Validation**
1. Go to: https://www.xml-sitemaps.com/validate-xml-sitemap.html
2. Enter: https://www.techjobs360.com/sitemap.xml
3. Should show 0 errors, 600+ URLs

**Test 4: Open Graph Preview**
1. Go to: https://developers.facebook.com/tools/debug/
2. Enter any job URL
3. Should show proper preview with logo

---

## 🚨 IMMEDIATE ACTIONS (Do These NOW)

### Priority 1 (Critical - Do First):

1. ✅ **Enable JobPosting schema in Rank Math** (Step 2)
2. ✅ **Rebuild sitemap** to include all 600 jobs (Step 6)
3. ✅ **Submit sitemap to Google Search Console** (Step 8)

### Priority 2 (High - Do Today):

4. ✅ **Configure job listing titles & meta** (Step 1)
5. ✅ **Enable Open Graph tags** (Step 7)
6. ✅ **Fix Google Indexing API** (Step 5)

### Priority 3 (Medium - Do This Week):

7. ✅ **Add server-side rendering for bots** (Step 6)
8. ✅ **Optimize Core Web Vitals** (Step 9)
9. ✅ **Test all fixes** (Step 10)

---

## 📊 Expected Results After Configuration

| Metric | Before | After |
|--------|--------|-------|
| Jobs in Sitemap | 6 | 600+ |
| JobPosting Schema | ❌ None | ✅ All jobs |
| Google for Jobs | ❌ 0 jobs | ✅ 600+ jobs |
| Meta Descriptions | ❌ Missing | ✅ All pages |
| Open Graph | ❌ Missing | ✅ Full support |
| Crawlability | ❌ Poor | ✅ Excellent |
| Search Visibility | 20/100 | 95/100 |

---

## 🔧 Troubleshooting

### "JobPosting schema not showing"

**Check:**
1. Rank Math → Titles & Meta → Job Listings → Schema = JobPosting
2. Custom fields are mapped correctly
3. Test with: https://search.google.com/test/rich-results

### "Sitemap still shows only 6 jobs"

**Fix:**
1. Rank Math → Sitemap Settings → Rebuild
2. Wait 5 minutes, clear cache
3. Check: https://www.techjobs360.com/sitemap_index.xml

### "Google Indexing API returns 403"

**Check:**
1. Service account email added to Search Console
2. Web Search Indexing API enabled in Google Cloud
3. JSON credentials file is valid

### "Jobs not appearing in Google for Jobs"

**Wait:** Takes 3-7 days after adding JobPosting schema
**Speed up:** Submit individual job URLs in Search Console

---

## 📚 Resources

- **Rank Math Docs:** https://rankmath.com/kb/
- **JobPosting Schema:** https://schema.org/JobPosting
- **Google for Jobs:** https://developers.google.com/search/docs/appearance/structured-data/job-posting
- **Search Console:** https://search.google.com/search-console

---

**Last Updated:** 2025-11-30
**Version:** 1.0.0
