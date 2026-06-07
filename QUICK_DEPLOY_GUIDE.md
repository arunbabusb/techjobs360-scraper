# 🚀 Quick Deployment Guide for Heroxhost Server

**Target:** Fix modal ad spam + enhance job quality
**Time Required:** 15-30 minutes
**Updated:** December 16, 2025

---

## 📦 FILES TO DEPLOY

You need to upload these files to your Heroxhost server:

### 1. Modal Ad Blocker Files (Upload to WordPress)
- `modal-ad-blocker.js` → Upload to `public_html/wp-content/themes/your-theme/js/`
- `modal-ad-blocker.css` → Add to WordPress → Appearance → Customize → Additional CSS

### 2. Job Scraper Enhancement (Upload to scraper directory)
- `job_quality_filter.py` → Upload to `~/techjobs360-scraper/`
- `job_scraper.py` (updated) → Upload to `~/techjobs360-scraper/`

---

## 🎯 DEPLOYMENT STEPS

### PART 1: Fix Modal Ad Spam (15 minutes)

#### Step 1: Upload CSS via cPanel

1. **Log into WordPress Admin**
   - Go to: https://techjobs360.com/wp-admin/

2. **Add CSS Blocker**
   - Navigate to: **Appearance → Customize → Additional CSS**
   - **Copy entire contents** of `modal-ad-blocker.css`
   - **Paste** into the Additional CSS box
   - Click **Publish**

#### Step 2: Upload JavaScript via cPanel

1. **Log into cPanel** at Heroxhost
2. **Open File Manager**
3. **Navigate to:** `public_html/wp-content/themes/YOUR-THEME-NAME/`
4. **Create folder** (if doesn't exist): `js/`
5. **Upload** `modal-ad-blocker.js` to the `js/` folder

#### Step 3: Activate JavaScript in WordPress

1. **Go to:** Appearance → Theme Editor
2. **Select:** `functions.php` (right side panel)
3. **Scroll to bottom** and add this code:

```php
<?php
/**
 * TechJobs360 - Load Modal Ad Blocker
 * Added: 2025-12-16
 */
function techjobs360_enqueue_modal_blocker() {
    wp_enqueue_script(
        'techjobs360-modal-blocker',
        get_stylesheet_directory_uri() . '/js/modal-ad-blocker.js',
        array(),
        '1.0.0',
        true
    );
}
add_action('wp_enqueue_scripts', 'techjobs360_enqueue_modal_blocker', 999);
?>
```

4. **Click "Update File"**

#### Step 4: Test Modal Blocking

1. **Visit your site:** https://techjobs360.com
2. **Check:**
   - ✅ No modal popups
   - ✅ No countdown timers
   - ✅ Content loads immediately
   - ✅ Page scrolls normally

3. **Clear cache if needed:**
   - Browser: Ctrl+Shift+Delete → Clear cache
   - WordPress: If you have a caching plugin, clear it

---

### PART 2: Enhance Job Scraping Quality (15 minutes)

#### Step 1: Upload Quality Filter via cPanel

1. **Log into cPanel**
2. **Open File Manager**
3. **Navigate to:** `home/username/techjobs360-scraper/`
4. **Upload these files:**
   - `job_quality_filter.py`
   - `job_scraper.py` (overwrites existing)

#### Step 2: Update via SSH (Alternative)

If you have SSH access:

```bash
# Connect to server
ssh your-username@heroxhost-server.com

# Navigate to scraper directory
cd ~/techjobs360-scraper

# Pull latest changes from GitHub
git pull origin claude/fix-job-scraping-quality-3s5oS

# Or manually upload files via scp:
# scp job_quality_filter.py user@server:~/techjobs360-scraper/
# scp job_scraper.py user@server:~/techjobs360-scraper/
```

#### Step 3: Test Quality Filter

```bash
# SSH into server
ssh your-username@heroxhost-server.com

# Navigate to scraper
cd ~/techjobs360-scraper

# Activate virtual environment
source venv/bin/activate

# Test quality filter
python3 job_quality_filter.py

# Test full scraper (dry run)
python3 test_scraper.py
```

#### Step 4: Verify Cron Job is Running

```bash
# Check cron job exists
crontab -l

# Should show:
# 0 */6 * * * /home/username/techjobs360-scraper/run_scraper.sh

# Check recent logs
tail -n 50 ~/techjobs360-scraper/logs/scraper.log

# Check for quality filter messages
grep "Quality filter" ~/techjobs360-scraper/logs/scraper.log | tail -20
```

---

## ✅ VERIFICATION CHECKLIST

After deployment, verify everything works:

### Modal Ad Blocking:
- [ ] Visit https://techjobs360.com in incognito mode
- [ ] No popups or modal ads appear
- [ ] No countdown/timer overlays
- [ ] Content is immediately accessible
- [ ] Page scrolls normally
- [ ] No forced ad viewing

### Job Quality:
- [ ] Go to WordPress Admin → Posts → All Posts
- [ ] Check recent job postings
- [ ] Verify:
  - [ ] Professional job titles (not spam)
  - [ ] Valid company names (not "N/A" or "Unknown")
  - [ ] Detailed descriptions (not just snippets)
  - [ ] Working apply URLs
  - [ ] No spam keywords

### Scraper Performance:
```bash
# Check last run was successful
grep "Run complete" ~/techjobs360-scraper/logs/scraper.log | tail -5

# Check quality filter stats
grep "accepted.*rejected" ~/techjobs360-scraper/logs/scraper.log | tail -10

# Check posting success
grep "Posted" ~/techjobs360-scraper/logs/scraper.log | tail -20
```

---

## 🔧 TROUBLESHOOTING

### Problem: Modal ads still appear

**Solution 1:** Clear all caches
```bash
# Clear browser cache: Ctrl+Shift+Del
# Clear WordPress cache: WP Admin → Clear Cache (if plugin exists)
# Clear CloudFlare/CDN cache if applicable
```

**Solution 2:** Check JavaScript loaded
```bash
# Open browser DevTools (F12)
# Go to Console tab
# Look for: "TechJobs360 Modal Blocker Loaded"
# If missing, check functions.php was updated correctly
```

**Solution 3:** Check for conflicting plugins
```bash
# Deactivate ad-related plugins:
# WP Admin → Plugins → Deactivate AdSense/ad plugins one by one
```

### Problem: Quality filter not working

**Solution 1:** Check import
```bash
cd ~/techjobs360-scraper
python3 -c "from job_quality_filter import is_high_quality_job; print('OK')"
# Should print: OK
```

**Solution 2:** Check logs
```bash
grep "Quality filter" ~/techjobs360-scraper/logs/scraper.log
# Should see: "Quality filter: X accepted, Y rejected"
```

**Solution 3:** Verify file permissions
```bash
chmod 644 ~/techjobs360-scraper/job_quality_filter.py
chmod 644 ~/techjobs360-scraper/job_scraper.py
```

### Problem: Scraper not posting jobs

**Solution 1:** Check WordPress credentials
```bash
# Edit run_scraper.sh
nano ~/techjobs360-scraper/run_scraper.sh

# Verify:
# - WP_URL is correct
# - WP_USERNAME is correct
# - WP_APP_PASSWORD is valid

# Test manual run
./run_scraper.sh
```

**Solution 2:** Check dedup file
```bash
# Dedup file might be too large
ls -lh ~/techjobs360-scraper/posted_jobs.json

# If very large (>5MB), back up and reduce age:
cp posted_jobs.json posted_jobs.json.backup

# Edit config.yaml:
nano config.yaml
# Change: max_age_days: 30  (from 60)
```

---

## 📊 EXPECTED RESULTS

### Before Fixes:
- ❌ Modal ads interrupting browsing
- ❌ Spam jobs getting posted
- ❌ Low-quality job listings
- ❌ User complaints

### After Fixes:
- ✅ Clean, professional website
- ✅ High-quality tech jobs only
- ✅ Better user experience
- ✅ Improved SEO
- ✅ Higher traffic retention

---

## 📈 MONITORING

### Daily Checks (First Week):
```bash
# SSH into server
ssh your-username@heroxhost-server.com

# Check scraper ran successfully
tail -n 100 ~/techjobs360-scraper/logs/scraper.log | grep "Run complete"

# Check quality stats
tail -n 100 ~/techjobs360-scraper/logs/scraper.log | grep "Quality filter"

# Check posting success rate
posted=$(grep "Posted job" ~/techjobs360-scraper/logs/scraper.log | wc -l)
echo "Total jobs posted: $posted"
```

### Weekly Checks:
- Check WordPress job count growing steadily
- Verify no spam jobs getting through
- Monitor user feedback/complaints
- Check website load speed

---

## 🚀 PERFORMANCE TIPS

### 1. Optimize Quality Filter Thresholds

If too many good jobs are rejected:
```python
# Edit job_quality_filter.py
MIN_DESCRIPTION_LENGTH = 80  # Reduced from 100
MIN_SCORE = 40  # Reduced from 50
```

If spam getting through:
```python
# Edit job_quality_filter.py
MIN_DESCRIPTION_LENGTH = 150  # Increased from 100
MIN_SCORE = 60  # Increased from 50
# Add more spam keywords to SPAM_KEYWORDS list
```

### 2. Increase Scraping Limits

If you want more jobs per run:
```yaml
# Edit config.yaml
posting:
  max_results_per_run: 200  # Increased from 150

sources:
  remoteok:
    limit: 120  # Increased from 100
  # Increase other source limits too
```

### 3. Run Scraper More Frequently

```bash
# Edit cron schedule
crontab -e

# Change from every 6 hours to every 4 hours:
0 */4 * * * /home/username/techjobs360-scraper/run_scraper.sh
```

---

## 📞 NEED HELP?

### Common Issues:

1. **Can't upload files to server?**
   - Use cPanel File Manager (web interface)
   - Or use FTP client like FileZilla

2. **Don't have SSH access?**
   - Use cPanel Terminal instead
   - Or ask Heroxhost support to enable SSH

3. **WordPress theme doesn't have js/ folder?**
   - Create it in File Manager
   - Or use a child theme

4. **Modal ads still appearing?**
   - Check which ad network is being used (F12 → Console)
   - Add specific blocking rules
   - Contact support with details

---

## 📚 ADDITIONAL RESOURCES

- **Full Documentation:** TECHJOBS360_COMPLETE_FIX.md
- **Heroxhost Cron Setup:** HEROXHOST_CRON_SETUP.md
- **Ad Monetization Guide:** AD_MONETIZATION_GUIDE.md

---

**🎉 CONGRATULATIONS!**

You've successfully:
- ✅ Blocked all modal ad spam
- ✅ Enhanced job scraping quality
- ✅ Improved user experience
- ✅ Set up automated quality control

Your job board should now be running smoothly with high-quality jobs and no intrusive ads!

---

**Generated:** December 16, 2025
**Support:** Check logs first, then contact Heroxhost support if needed
