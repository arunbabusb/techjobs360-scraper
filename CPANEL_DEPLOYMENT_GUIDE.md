# 🚀 cPanel Deployment Guide - TechJobs360 Fixes

**No SSH Required!** Everything through cPanel web interface.

**Time Required:** 20-30 minutes
**Updated:** December 16, 2025

---

## 📋 WHAT YOU'LL DEPLOY

1. **Modal Ad Blocker** (stops popup spam)
2. **Job Quality Filter** (removes spam jobs)
3. **Enhanced Scraper** (better job quality)

---

## 🎯 PART 1: DOWNLOAD FILES FROM GITHUB

### Step 1: Get the Files

1. **Go to GitHub repository:**
   ```
   https://github.com/arunbabusb/techjobs360-scraper
   ```

2. **Switch to the fix branch:**
   - Click the **branch dropdown** (says "main" or current branch)
   - Select: **`claude/fix-job-scraping-quality-3s5oS`**

3. **Download files individually:**

   Click on each file and download:
   - `modal-ad-blocker.js` → Click "Raw" → Right-click → "Save As"
   - `modal-ad-blocker.css` → Click "Raw" → Right-click → "Save As"
   - `job_quality_filter.py` → Click "Raw" → Right-click → "Save As"
   - `job_scraper.py` → Click "Raw" → Right-click → "Save As"

   **OR Download entire branch as ZIP:**
   - Click green **"Code"** button
   - Click **"Download ZIP"**
   - Extract the ZIP on your computer

4. **Save to your computer** (remember where you saved them!)

---

## 🎯 PART 2: FIX MODAL AD SPAM (WordPress)

### Step 1: Add CSS Blocker via WordPress Admin

1. **Log into WordPress Admin:**
   ```
   https://techjobs360.com/wp-admin/
   ```
   Enter your username and password

2. **Navigate to Customize:**
   - Left sidebar → **Appearance**
   - Click **Customize**

3. **Open Additional CSS:**
   - In the Customizer panel (left side)
   - Scroll down and click **Additional CSS**

4. **Add the blocking CSS:**
   - Open `modal-ad-blocker.css` in a text editor (Notepad, TextEdit, etc.)
   - **Select ALL** (Ctrl+A / Cmd+A)
   - **Copy** (Ctrl+C / Cmd+C)
   - Go back to WordPress Additional CSS box
   - **Paste** (Ctrl+V / Cmd+V)

5. **Publish changes:**
   - Click the blue **Publish** button (top of left panel)
   - Wait for "Published" confirmation

6. **Exit Customizer:**
   - Click the **X** or **← Back** to exit

✅ **CSS blocker is now active!**

---

### Step 2: Upload JavaScript Blocker via cPanel

#### 2A. Log into cPanel

1. **Go to your Heroxhost cPanel:**
   ```
   https://your-domain.com:2083
   ```
   Or check your Heroxhost welcome email for cPanel URL

2. **Enter your cPanel username and password**

3. **You should see the cPanel dashboard**

#### 2B. Open File Manager

1. **Find "Files" section** in cPanel
2. **Click "File Manager"**
3. **A new tab/window opens** with File Manager interface

#### 2C. Navigate to WordPress Theme Folder

1. **In File Manager left sidebar:**
   - Click **public_html**
   - Click **wp-content**
   - Click **themes**
   - Click your theme folder (e.g., **astra**, **twentytwentyfour**, etc.)
     - Not sure which? It's the one WITHOUT "-child" and is usually the only folder not grayed out

2. **Check if `js` folder exists:**
   - Look for a folder named **js** or **javascript**

   **If `js` folder EXISTS:**
   - Click on the **js** folder to open it
   - Skip to "2D. Upload JavaScript File" below

   **If `js` folder DOESN'T exist:**
   - Continue to next step to create it

#### 2C-1. Create `js` Folder (if needed)

1. **Click "+ Folder" button** (top toolbar)
2. **Enter folder name:** `js`
3. **Click "Create New Folder"**
4. **Double-click the new `js` folder** to open it

#### 2D. Upload JavaScript File

1. **Inside the `js` folder, click "Upload" button** (top toolbar)
2. **Click "Select File"**
3. **Browse to where you saved `modal-ad-blocker.js`**
4. **Select `modal-ad-blocker.js`**
5. **Upload starts automatically**
6. **Wait for "Upload complete"**
7. **Click "Go Back to..."** to return to File Manager

✅ **JavaScript file uploaded!**

---

### Step 3: Activate JavaScript in WordPress

#### 3A. Edit functions.php

1. **Still in File Manager (cPanel):**
   - Navigate to: **public_html/wp-content/themes/YOUR-THEME-NAME/**
   - Look for **functions.php**

2. **Right-click `functions.php`**
3. **Select "Edit"**
4. **Confirmation dialog appears** → Click **"Edit"** again

5. **Code editor opens** with functions.php content

#### 3B. Add Code to functions.php

1. **Scroll to the VERY BOTTOM** of the file
2. **Find the last `?>` tag** (if it exists)
3. **Place cursor BEFORE the `?>` or at the very end**

4. **Add this code:**

```php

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
```

5. **Important:** Make sure there's a blank line before your new code

6. **Click "Save Changes"** (top right)

7. **Click "Close"** to exit editor

✅ **Modal ad blocker fully activated!**

---

### Step 4: Test Modal Blocking

1. **Open your website in INCOGNITO/PRIVATE mode:**
   - Chrome: Ctrl+Shift+N (Windows) / Cmd+Shift+N (Mac)
   - Firefox: Ctrl+Shift+P (Windows) / Cmd+Shift+P (Mac)

2. **Visit:** https://techjobs360.com

3. **Check for:**
   - ✅ NO popup modals
   - ✅ NO countdown timers
   - ✅ NO "wait X seconds" messages
   - ✅ Content loads immediately
   - ✅ Page scrolls normally

4. **If modals still appear:**
   - Clear your browser cache: Ctrl+Shift+Delete
   - Try different browser
   - Check Step 3B code was added correctly

---

## 🎯 PART 3: ENHANCE JOB SCRAPING QUALITY

### Step 1: Navigate to Scraper Directory

1. **In cPanel File Manager:**
   - Click **home** icon (top left) OR **Go Back** until you see home folder
   - Look for `techjobs360-scraper` folder

   **Common locations:**
   - `/home/USERNAME/techjobs360-scraper/`
   - `/home/USERNAME/public_html/techjobs360-scraper/`
   - `/home/USERNAME/scripts/techjobs360-scraper/`

2. **Double-click `techjobs360-scraper` folder** to open it

3. **You should see files like:**
   - config.yaml
   - job_scraper.py
   - posted_jobs.json
   - run_scraper.sh
   - logs/ folder

✅ **Found the scraper directory!**

---

### Step 2: Backup Existing Files

**IMPORTANT:** Always backup before replacing files!

1. **Find `job_scraper.py`**
2. **Right-click** → **Copy**
3. **Right-click in empty space** → **Paste**
4. **Rename the copy to:** `job_scraper.py.backup`

✅ **Backup created!**

---

### Step 3: Upload New Quality Filter

1. **Still in `/techjobs360-scraper/` folder**

2. **Click "Upload" button** (top toolbar)

3. **Upload BOTH files:**

   **File 1: job_quality_filter.py**
   - Click "Select File"
   - Choose `job_quality_filter.py`
   - Upload completes

   **File 2: job_scraper.py**
   - Click "Select File"
   - Choose `job_scraper.py`
   - Upload completes
   - **Confirm "Overwrite"** when asked

4. **Click "Go Back to..."** to return to File Manager

5. **Verify files are there:**
   - You should see: `job_quality_filter.py` (NEW)
   - You should see: `job_scraper.py` (UPDATED)
   - You should see: `job_scraper.py.backup` (YOUR BACKUP)

✅ **Quality filter uploaded!**

---

### Step 4: Set File Permissions

**Make sure Python can read the files:**

1. **Right-click `job_quality_filter.py`**
2. **Select "Change Permissions"**
3. **Set permissions:**
   - Owner: ✅ Read ✅ Write ⬜ Execute
   - Group: ✅ Read ⬜ Write ⬜ Execute
   - World: ✅ Read ⬜ Write ⬜ Execute
   - **Code should be: 644**

4. **Click "Change Permissions"**

5. **Repeat for `job_scraper.py`:**
   - Right-click → Change Permissions → 644

✅ **Permissions set correctly!**

---

### Step 5: Verify Cron Job is Running

1. **In cPanel main page:**
   - Find **"Advanced"** section
   - Click **"Cron Jobs"**

2. **Check existing cron jobs:**
   - Look for a job that runs: `/home/USERNAME/techjobs360-scraper/run_scraper.sh`

   **If you see it:**
   - ✅ Great! It's already set up
   - Note the schedule (e.g., "0 */6 * * *" = every 6 hours)
   - No changes needed!

   **If you DON'T see it:**
   - You'll need to set up the cron job
   - See "Optional: Set Up Cron Job" section below

✅ **Cron job verified!**

---

### Step 6: Test Quality Filter (Optional)

**If you want to test before next cron run:**

1. **In cPanel main page:**
   - Find **"Advanced"** section
   - Click **"Terminal"**

2. **Terminal opens** (black screen with command prompt)

3. **Type these commands:**
   ```bash
   cd ~/techjobs360-scraper
   source venv/bin/activate
   python3 job_quality_filter.py
   ```

4. **You should see:**
   ```
   Quality jobs: 1
     - Senior Python Developer at TechCorp Inc (score: XX)

   Rejected jobs: 2
     - Job - Low quality title pattern: job (score: 0)
     - Frontend Developer - Invalid company: n/a (score: 0)
   ```

5. **Type `exit`** to close terminal

✅ **Quality filter is working!**

---

## 🎯 OPTIONAL: Set Up Cron Job (If Not Already Running)

**Only do this if you DON'T have a cron job set up!**

### Step 1: Create Run Script

1. **In File Manager, go to:** `/home/USERNAME/techjobs360-scraper/`

2. **Create new file:**
   - Click "+ File" button
   - Name: `run_scraper.sh`
   - Click "Create New File"

3. **Edit the file:**
   - Right-click `run_scraper.sh` → Edit
   - Paste this content:

```bash
#!/bin/bash
# TechJobs360 Scraper - Cron Run Script

# Set working directory
cd /home/USERNAME/techjobs360-scraper

# Activate virtual environment
source venv/bin/activate

# Set environment variables
export WP_URL="http://127.0.0.1"
export WP_USERNAME="YOUR_WORDPRESS_USERNAME"
export WP_APP_PASSWORD="xxxx xxxx xxxx xxxx"
export JSEARCH_API_KEY="your-api-key-if-you-have-one"
export AUTO_ROTATE="true"

# Run scraper
python3 job_scraper.py >> logs/scraper.log 2>&1

# Deactivate
deactivate
```

4. **IMPORTANT: Replace these:**
   - `USERNAME` → Your cPanel username
   - `YOUR_WORDPRESS_USERNAME` → Your WP admin username
   - `xxxx xxxx xxxx xxxx` → Your WordPress App Password

5. **Save and Close**

6. **Set permissions:**
   - Right-click `run_scraper.sh` → Change Permissions
   - Set to **755** (Owner: Read, Write, Execute; Group/World: Read, Execute)

### Step 2: Add Cron Job

1. **In cPanel main page:**
   - Click **"Cron Jobs"**

2. **Scroll to "Add New Cron Job"**

3. **Set schedule:**
   - Common Settings: **Custom**
   - Minute: `0`
   - Hour: `*/6` (every 6 hours)
   - Day: `*`
   - Month: `*`
   - Weekday: `*`

4. **Set command:**
   ```
   /home/USERNAME/techjobs360-scraper/run_scraper.sh
   ```
   Replace `USERNAME` with your cPanel username

5. **Click "Add New Cron Job"**

6. **You should see confirmation:**
   "The cron job has been added."

✅ **Cron job created!**

---

## ✅ FINAL VERIFICATION

### Check Modal Blocking (5 minutes after deployment):

1. **Visit https://techjobs360.com** (incognito mode)
2. **Verify:**
   - ⬜ No modal popups
   - ⬜ No countdown timers
   - ⬜ No forced ad viewing
   - ⬜ Content immediately accessible
   - ⬜ Page scrolls normally

### Check Job Quality (after next cron run):

1. **Wait for cron to run** (check cron schedule)

2. **Log into WordPress Admin:**
   ```
   https://techjobs360.com/wp-admin/
   ```

3. **Go to: Posts → All Posts**

4. **Check recent job posts:**
   - ⬜ Professional job titles
   - ⬜ Valid company names (not "N/A")
   - ⬜ Detailed descriptions
   - ⬜ No spam keywords
   - ⬜ Working apply URLs

### Check Scraper Logs (via cPanel):

1. **File Manager → `/home/USERNAME/techjobs360-scraper/logs/`**

2. **Right-click `scraper.log` → View**

3. **Look for (in recent lines):**
   ```
   Quality filter: X accepted, Y rejected
   Posted job: [job title]
   Run complete. New jobs posted: X
   ```

✅ **Everything working!**

---

## 🔧 TROUBLESHOOTING

### Problem: Modal ads still appear

**Solution 1: Clear Cache**
```
Browser: Ctrl+Shift+Del → Clear cache
WordPress: Install "WP Super Cache" plugin → Clear cache
```

**Solution 2: Check CSS was added**
```
WordPress Admin → Appearance → Customize → Additional CSS
Should see the modal-ad-blocker CSS code
```

**Solution 3: Check JavaScript loaded**
```
Visit your site → Press F12 → Console tab
Look for: "TechJobs360 Modal Blocker Loaded"
If missing, check functions.php was edited correctly
```

### Problem: No new jobs posted

**Solution 1: Check cron is running**
```
cPanel → Cron Jobs
Verify job exists with correct path
```

**Solution 2: Check WordPress credentials**
```
Edit run_scraper.sh
Verify WP_USERNAME and WP_APP_PASSWORD are correct
```

**Solution 3: Check logs**
```
File Manager → techjobs360-scraper/logs/scraper.log
Look for errors at the bottom
```

### Problem: Quality filter not working

**Solution 1: Check file uploaded**
```
File Manager → techjobs360-scraper/
Should see: job_quality_filter.py
```

**Solution 2: Check permissions**
```
Right-click job_quality_filter.py → Properties
Should be: 644 (rw-r--r--)
```

**Solution 3: Check import**
```
Look at scraper.log
Should see: "Quality filter enabled" near start
If not, file might not be in correct location
```

### Problem: Website is broken after changes

**Solution: Restore backup**
```
cPanel File Manager → techjobs360-scraper/
Find: job_scraper.py.backup
Right-click → Rename → job_scraper.py
(Overwrite when asked)

For functions.php:
WordPress Admin → Appearance → Theme Editor → functions.php
Remove the code block you added
Click "Update File"
```

---

## 📊 WHAT TO EXPECT

### Immediately After Deployment:
- ✅ Modal ads stop appearing
- ✅ Website loads faster
- ✅ Better user experience

### After Next Cron Run (6 hours):
- ✅ High-quality jobs only
- ✅ No spam in job listings
- ✅ Professional job board

### Within 1 Week:
- ✅ 50-100 high-quality jobs posted
- ✅ Better SEO (no spam content)
- ✅ Higher user retention

---

## 📞 NEED HELP?

### Can't find a file/folder?
- Use File Manager **Search** (top right)
- Search for: `job_scraper.py` or `wp-content`

### Can't edit functions.php?
- Make sure you're editing YOUR theme, not parent theme
- If using child theme, edit child theme's functions.php
- Check file permissions (should be 644)

### Cron job not working?
- Check cPanel → Cron Jobs → Email settings
- Cron sends error emails if something fails
- Check your cPanel email for messages

### Modal ads still appearing after 1 hour?
- Clear CloudFlare cache (if using)
- Clear LiteSpeed cache (if using)
- Disable any "optimization" plugins temporarily
- Check browser console (F12) for JavaScript errors

---

## ✅ SUCCESS CHECKLIST

Before closing this guide, verify:

- ⬜ Modal ad blocker CSS added to WordPress
- ⬜ Modal ad blocker JS uploaded to theme/js/
- ⬜ functions.php updated to load JS
- ⬜ Tested site - no modals appear
- ⬜ job_quality_filter.py uploaded to scraper folder
- ⬜ job_scraper.py uploaded to scraper folder
- ⬜ File permissions set to 644
- ⬜ Cron job verified/created
- ⬜ Tested quality filter (optional)
- ⬜ Bookmarked scraper log location

---

## 🎉 CONGRATULATIONS!

You've successfully deployed:
- ✅ Aggressive modal ad blocker
- ✅ Job quality filter system
- ✅ Enhanced scraper with spam protection

Your job board is now:
- 🚀 Professional and spam-free
- 💎 High-quality jobs only
- 👥 Better user experience
- 📈 Ready to scale

---

**Deployment Date:** _____________
**Deployed By:** _____________
**Notes:** _____________

---

**Generated:** December 16, 2025
**Support:** Refer to TECHJOBS360_COMPLETE_FIX.md for technical details
