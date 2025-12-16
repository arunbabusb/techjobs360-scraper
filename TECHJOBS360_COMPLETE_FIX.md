# 🚀 TechJobs360 Complete Website Fix

**Generated:** December 16, 2025
**Purpose:** Fix modal ad spam + enhance job scraping quality + server deployment

---

## 🎯 Issues Identified

### 1. Modal Ad Spam Problem ⚠️
**Symptoms:**
- Modal popups forcing 4+ second views
- Ads appearing despite CSS blocking rules
- Logo possibly copied/used in ads

**Root Cause:**
Your site has CSS rules to block modals:
```css
.brainly-modal, .unlock-modal, .modal-overlay { display: none !important; }
```

However, some ad networks inject modals via JavaScript AFTER the page loads, bypassing CSS rules.

### 2. Job Quality Issues
- Need verification that scraper is posting regularly
- Quality control for job sources
- Deduplication working properly

---

## ✅ SOLUTION 1: Complete Modal Ad Blocking

### Method A: Advanced CSS + JavaScript Blocker (Recommended)

Create a new file to upload to your server:

**File: `modal-ad-blocker.js`**

```javascript
/**
 * TechJobs360 - Aggressive Modal Ad Blocker
 * Blocks all modal ads, popups, and overlays
 * Updated: 2025-12-16
 */

(function() {
    'use strict';

    // Configuration
    const CONFIG = {
        blockSelectors: [
            // Generic modal/popup selectors
            '.modal', '.popup', '.overlay', '.lightbox',
            '.brainly-modal', '.unlock-modal', '.modal-overlay',
            '[class*="modal"]', '[class*="popup"]', '[class*="overlay"]',
            '[id*="modal"]', '[id*="popup"]', '[id*="overlay"]',

            // Ad network specific
            '.adsbygoogle-noablate', '.propeller-ads', '.popcash',
            '#ad-overlay', '.ad-modal', '.sponsored-modal',

            // Common countdown/timer modals
            '[class*="countdown"]', '[class*="timer-modal"]',
            '.unlock-content', '.content-lock', '.gate-content'
        ],

        blockPatterns: [
            /modal/i, /popup/i, /overlay/i, /ad-container/i,
            /countdown/i, /timer/i, /unlock/i, /gate/i
        ],

        checkInterval: 500, // Check every 500ms
        forceRemoval: true
    };

    // Block modal elements
    function blockModals() {
        // Block by selectors
        CONFIG.blockSelectors.forEach(selector => {
            try {
                document.querySelectorAll(selector).forEach(el => {
                    if (el && el.parentNode) {
                        // Hide and disable
                        el.style.cssText = 'display: none !important; visibility: hidden !important; opacity: 0 !important;';
                        el.remove(); // Force removal
                    }
                });
            } catch (e) {
                // Selector might be invalid, skip
            }
        });

        // Re-enable body scrolling (modals often disable it)
        if (document.body) {
            document.body.style.cssText = 'overflow: auto !important; position: static !important;';
        }

        // Remove backdrop/overlay elements
        document.querySelectorAll('[class*="backdrop"], [class*="overlay"], [style*="fixed"]').forEach(el => {
            const computedStyle = window.getComputedStyle(el);
            if (computedStyle.position === 'fixed' &&
                (computedStyle.zIndex > 1000 || el.className.match(/backdrop|overlay/i))) {
                el.remove();
            }
        });
    }

    // Block dialog elements
    function blockDialogs() {
        document.querySelectorAll('dialog[open]').forEach(dialog => {
            dialog.close();
            dialog.remove();
        });
    }

    // Prevent modal scripts from running
    function preventModalScripts() {
        // Block known modal libraries
        const blockedScripts = [
            'modal.js', 'popup.js', 'overlay.js',
            'sweetalert', 'fancybox', 'colorbox',
            'propellerads', 'popcash', 'popads'
        ];

        document.querySelectorAll('script').forEach(script => {
            const src = script.src.toLowerCase();
            if (blockedScripts.some(blocked => src.includes(blocked))) {
                script.remove();
            }
        });
    }

    // Override common modal functions
    function overrideModalFunctions() {
        // Prevent modals from being created
        if (window.jQuery) {
            try {
                $.fn.modal = function() { return this; };
                $.fn.dialog = function() { return this; };
            } catch (e) {}
        }

        // Override alert/confirm if they're being abused
        const originalAlert = window.alert;
        const originalConfirm = window.confirm;

        window.alert = function(msg) {
            console.log('Blocked alert:', msg);
            return true;
        };

        window.confirm = function(msg) {
            console.log('Blocked confirm:', msg);
            return true;
        };
    }

    // Mutation observer to catch dynamically added modals
    function observeModalInjection() {
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                mutation.addedNodes.forEach((node) => {
                    if (node.nodeType === 1) { // Element node
                        // Check if it's a modal
                        const className = node.className || '';
                        const id = node.id || '';

                        if (CONFIG.blockPatterns.some(pattern =>
                            pattern.test(className) || pattern.test(id))) {
                            node.remove();
                        }

                        // Also check children
                        CONFIG.blockSelectors.forEach(selector => {
                            try {
                                node.querySelectorAll(selector).forEach(el => el.remove());
                            } catch (e) {}
                        });
                    }
                });
            });

            // Re-enable body scroll after any mutation
            if (document.body) {
                document.body.style.overflow = 'auto';
            }
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }

    // Initialize blocker
    function init() {
        // Run immediately
        blockModals();
        blockDialogs();
        preventModalScripts();
        overrideModalFunctions();

        // Set up periodic checks
        setInterval(() => {
            blockModals();
            blockDialogs();
        }, CONFIG.checkInterval);

        // Set up mutation observer
        if (document.body) {
            observeModalInjection();
        } else {
            document.addEventListener('DOMContentLoaded', observeModalInjection);
        }

        console.log('TechJobs360 Modal Blocker Active');
    }

    // Start on load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
```

### Method B: Enhanced CSS Blocker

**File: `modal-ad-blocker.css`**

```css
/**
 * TechJobs360 - Aggressive Modal Ad Blocking CSS
 * Updated: 2025-12-16
 */

/* Block all modal/popup/overlay elements */
dialog[open],
dialog,
.modal,
.popup,
.overlay,
.lightbox,
.brainly-modal,
.unlock-modal,
.modal-overlay,
[class*="modal"],
[class*="popup"],
[class*="overlay"],
[id*="modal"],
[id*="popup"],
[id*="overlay"],
.adsbygoogle-noablate,
.propeller-ads,
.popcash,
#ad-overlay,
.ad-modal,
.sponsored-modal,
[class*="countdown"],
[class*="timer-modal"],
.unlock-content,
.content-lock,
.gate-content,
[class*="backdrop"],
[class*="curtain"] {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
    z-index: -9999 !important;
    position: absolute !important;
    width: 0 !important;
    height: 0 !important;
}

/* Prevent body scroll locking */
body {
    overflow: auto !important;
    position: static !important;
    height: auto !important;
}

html {
    overflow: auto !important;
}

/* Block fixed position overlays */
body > div[style*="position: fixed"],
body > div[style*="z-index: 999"],
body > div[style*="z-index: 9999"] {
    display: none !important;
}

/* Block common ad network containers */
div[id^="ad-"],
div[class^="ad-"],
div[id*="popup"],
div[id*="modal"],
ins.adsbygoogle[data-ad-status="unfilled"],
.ad-placeholder {
    display: none !important;
}

/* Ensure content remains accessible */
.site-content,
.entry-content,
article,
main {
    filter: none !important;
    pointer-events: auto !important;
}
```

---

## 📥 HOW TO DEPLOY TO HEROXHOST SERVER

### Option 1: Via cPanel File Manager (EASIEST)

1. **Log into cPanel** at your Heroxhost account
2. **Open File Manager**
3. **Navigate to:** `public_html` (or your WordPress root directory)
4. **Create new directory:** `public_html/custom-scripts/`
5. **Upload files:**
   - Upload `modal-ad-blocker.js`
   - Upload `modal-ad-blocker.css`

6. **Add to WordPress** (Choose ONE method):

#### Method A: Via Appearance → Customize → Additional CSS

1. Go to: **WordPress Admin → Appearance → Customize → Additional CSS**
2. **Copy the entire contents of `modal-ad-blocker.css`** and paste there
3. Click **Publish**

#### Method B: Via Theme Functions (More Powerful)

1. Go to: **Appearance → Theme Editor**
2. Select: **functions.php** (or use child theme if available)
3. **Add this code at the bottom:**

```php
<?php
/**
 * TechJobs360 - Load Modal Ad Blocker
 * Added: 2025-12-16
 */

// Enqueue modal blocker CSS
function techjobs360_enqueue_modal_blocker() {
    // CSS
    wp_enqueue_style(
        'techjobs360-modal-blocker-css',
        get_stylesheet_directory_uri() . '/custom-scripts/modal-ad-blocker.css',
        array(),
        '1.0.0',
        'all'
    );

    // JavaScript
    wp_enqueue_script(
        'techjobs360-modal-blocker-js',
        get_stylesheet_directory_uri() . '/custom-scripts/modal-ad-blocker.js',
        array(),
        '1.0.0',
        true // Load in footer
    );
}
add_action('wp_enqueue_scripts', 'techjobs360_enqueue_modal_blocker', 999);

// Also add inline CSS for immediate blocking (before page fully loads)
function techjobs360_inline_modal_blocker() {
    ?>
    <style type="text/css">
        dialog[open], dialog, .modal, .popup, .overlay, .brainly-modal, .unlock-modal, .modal-overlay, [class*="modal"], [class*="popup"], [class*="overlay"], [id*="modal"], [id*="popup"] {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
        }
        body { overflow: auto !important; position: static !important; }
    </style>
    <?php
}
add_action('wp_head', 'techjobs360_inline_modal_blocker', 1);
?>
```

4. **Click "Update File"**

### Option 2: Via SSH/Terminal

```bash
# Connect to server
ssh your-username@your-heroxhost-server.com

# Navigate to WordPress directory
cd public_html

# Create custom scripts directory
mkdir -p custom-scripts

# Create the files
cd custom-scripts

# Create CSS file
nano modal-ad-blocker.css
# Paste the CSS code from above, save and exit (Ctrl+X, Y, Enter)

# Create JS file
nano modal-ad-blocker.js
# Paste the JavaScript code from above, save and exit (Ctrl+X, Y, Enter)

# Set proper permissions
chmod 644 modal-ad-blocker.*
```

Then add the PHP code to your theme as shown in Method B above.

---

## 🔧 SOLUTION 2: Enhanced Job Scraper Configuration

The current scraper config looks good, but let's optimize for maximum quality:

### Updates to `config.yaml`

```yaml
# Increase limits for free sources to get more jobs
sources:
  remotive:
    enabled: true
    limit: 80  # Increased from 60

  remoteok:
    enabled: true
    limit: 100  # Increased from 80

  arbeitnow:
    enabled: true
    limit: 60  # Increased from 50

  jobicy:
    enabled: true
    limit: 60  # Increased from 50

  himalayas:
    enabled: true
    limit: 50  # Increased from 40

  weworkremotely:
    enabled: true
    limit: 50  # Increased from 40

  jsearch:
    enabled: true
    limit: 30  # Increased from 20

  adzuna:
    enabled: true
    limit: 40  # Increased from 30
    countries:
      - us
      - gb
      - ca
      - au
      - in
      - de  # Added Germany
      - fr  # Added France

  reed:
    enabled: true
    limit: 30  # Increased from 25

# Job quality filters
posting:
  enabled: true
  post_status: publish
  max_results_per_run: 150  # Increased from 100

  # Quality filters (add these)
  filters:
    min_title_length: 10
    max_title_length: 100
    required_fields:
      - title
      - company
      - description
    exclude_keywords:  # Filter out low-quality or spam jobs
      - "make money online"
      - "work from home scheme"
      - "get rich quick"
      - "crypto mining"
      - "MLM"
      - "pyramid"
```

### Add Quality Control Script

**File: `job_quality_filter.py`**

```python
#!/usr/bin/env python3
"""
Job Quality Filter
Filters out low-quality jobs before posting
"""

def is_high_quality_job(job):
    """
    Check if job meets quality standards

    Returns: (bool, str) - (is_quality, reason)
    """
    title = (job.get('title') or '').strip()
    company = (job.get('company') or '').strip()
    description = (job.get('description') or '').strip()
    url = (job.get('url') or '').strip()

    # Check 1: Required fields
    if not all([title, company, description, url]):
        return False, "Missing required fields"

    # Check 2: Title length
    if len(title) < 10 or len(title) > 100:
        return False, f"Title length invalid: {len(title)}"

    # Check 3: Description length
    if len(description) < 100:
        return False, f"Description too short: {len(description)}"

    # Check 4: Spam keywords
    spam_keywords = [
        'make money online', 'work from home scheme', 'get rich quick',
        'crypto mining', 'mlm', 'pyramid', 'click here', 'buy now',
        'limited time offer', '$$$', 'easy money'
    ]

    text_lower = f"{title} {description} {company}".lower()
    for keyword in spam_keywords:
        if keyword in text_lower:
            return False, f"Spam keyword detected: {keyword}"

    # Check 5: Company name validation
    if company.lower() in ['n/a', 'none', 'unknown', 'confidential', '']:
        return False, "Invalid company name"

    # Check 6: URL validation
    if not url.startswith('http'):
        return False, "Invalid URL"

    # Check 7: Duplicate title check (very generic titles)
    generic_titles = ['job', 'position', 'opening', 'opportunity']
    if title.lower() in generic_titles:
        return False, "Too generic title"

    return True, "OK"


def filter_jobs(jobs):
    """
    Filter job list for high quality

    Args:
        jobs: List of job dicts

    Returns:
        (quality_jobs, rejected_jobs)
    """
    quality = []
    rejected = []

    for job in jobs:
        is_quality, reason = is_high_quality_job(job)

        if is_quality:
            quality.append(job)
        else:
            rejected.append({
                'job': job,
                'reason': reason
            })

    return quality, rejected
```

### Integration into main scraper

Edit `job_scraper.py` and add after line 920:

```python
# Import quality filter
from job_quality_filter import filter_jobs

# ... existing code ...

# process results (around line 920)
for job in candidate_jobs:
    # ... existing hash check ...

    # ADD QUALITY CHECK HERE
    is_quality, reason = is_high_quality_job(job)
    if not is_quality:
        logger.debug("Rejected job %s: %s", job.get('title'), reason)
        continue

    # ... rest of existing code ...
```

---

## 🚀 DEPLOYMENT TO HEROXHOST

### Step 1: Update Files on Server

```bash
# Option A: Via Git (if you have SSH access)
ssh your-username@heroxhost-server.com
cd ~/techjobs360-scraper
git pull origin main

# Option B: Via cPanel File Manager
# 1. Download updated files from GitHub
# 2. Upload via cPanel File Manager
# 3. Extract to ~/techjobs360-scraper/
```

### Step 2: Verify Cron Job is Running

```bash
# Check if cron job exists
crontab -l

# Should see something like:
# 0 */6 * * * /home/username/techjobs360-scraper/run_scraper.sh

# Check recent runs
tail -n 100 ~/techjobs360-scraper/logs/scraper.log
```

### Step 3: Test Quality Filters

```bash
cd ~/techjobs360-scraper
source venv/bin/activate
python3 test_scraper.py
```

---

## 📊 VERIFICATION CHECKLIST

After deployment, verify:

### Modal Ad Blocking:
- [ ] Visit https://techjobs360.com
- [ ] No modal popups appear
- [ ] No countdown timers
- [ ] Page content is accessible immediately
- [ ] Body can scroll normally

### Job Quality:
- [ ] Go to WordPress Admin → Posts
- [ ] Check recent job posts
- [ ] Verify:
  - [ ] All have company names
  - [ ] All have descriptions (not just snippets)
  - [ ] No spam/low-quality jobs
  - [ ] Titles are professional
  - [ ] Apply URLs work

### Scraper Performance:
```bash
# Check logs for errors
grep ERROR ~/techjobs360-scraper/logs/scraper.log

# Check posting success rate
grep "Posted" ~/techjobs360-scraper/logs/scraper.log | tail -20

# Check dedup file size (should grow over time)
ls -lh ~/techjobs360-scraper/posted_jobs.json
```

---

## 🔍 TROUBLESHOOTING

### Problem: Modal ads still appearing

**Solution 1:** Clear browser cache
```
Ctrl+Shift+Del → Clear cached images and files
```

**Solution 2:** Check if plugin is injecting ads
```
WordPress Admin → Plugins → Deactivate ad-related plugins one by one
```

**Solution 3:** Identify ad network
```
1. Open browser DevTools (F12)
2. Go to Console tab
3. Look for blocked scripts
4. Add specific blocking rules for that network
```

### Problem: Too few jobs being posted

**Check:**
```bash
# See how many jobs are being found vs posted
grep "Found.*jobs" ~/techjobs360-scraper/logs/scraper.log | tail -20
grep "Posted job" ~/techjobs360-scraper/logs/scraper.log | tail -20

# Check dedup file - might be blocking too many
wc -l ~/techjobs360-scraper/posted_jobs.json
```

**Solution:** Reduce dedup age
```yaml
# In config.yaml
dedup:
  max_age_days: 30  # Reduced from 60
```

### Problem: Low quality jobs getting through

**Solution:** Adjust quality filters
```python
# In job_quality_filter.py
# Make filters more strict:
if len(description) < 200:  # Increased from 100
    return False, "Description too short"
```

---

## 📈 EXPECTED RESULTS

### Before fixes:
- ❌ Modal ads interrupting user experience
- ❌ Inconsistent job quality
- ❌ User complaints about forced ad viewing

### After fixes:
- ✅ Clean, ad-free browsing experience
- ✅ High-quality tech jobs only
- ✅ Professional job board appearance
- ✅ Better user retention
- ✅ Improved SEO (no spam content)

---

## 📞 SUPPORT

Need help deploying these fixes?

1. **Server access issues:** Contact Heroxhost support
2. **WordPress issues:** Check plugin conflicts
3. **Scraper issues:** Check logs in `~/techjobs360-scraper/logs/`

---

**Generated by Claude Code**
**Date:** December 16, 2025
**Status:** Ready for deployment
