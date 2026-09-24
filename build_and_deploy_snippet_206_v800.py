import re
import requests
import json

# 1. Read existing snippet 206 v790
with open('snippet_206_v790_universal.php', 'r', encoding='utf-8') as f:
    code = f.read()

# 2. Update docblock version and name
code = code.replace(
    '* Version: 7.5.0',
    '* Version: 8.0.0 - Standardized Ad Layout & Universal Grid Immunity'
)
code = code.replace(
    'Plugin Name: TechJobs360 Elite Growth, Monetization & UX Design System',
    'Plugin Name: TechJobs360 Elite Growth, Monetization & UX Design System (v8.0.0)'
)

# 3. Add Universal Ad Immunity CSS rules right after CALCULATOR IMMUNITY
calc_immunity_target = """        /* CALCULATOR IMMUNITY: Never allow Auto Ads to disrupt interactive calculator controls */
        .tj360-calculator-root .tj360-calc-grid > .google-auto-placed,
        .tj360-calculator-root .tj360-calc-card .google-auto-placed,
        .tj360-calculator-root .tj360-col-grid .google-auto-placed,
        .tj360-calculator-root .tj360-payslip-grid .google-auto-placed,
        .tj360-calculator-root .tj360-tabs-box .google-auto-placed,
        .tj360-calculator-root #old-regime-inputs .google-auto-placed,
        .tj360-calculator-root .tj360-calc-hero .google-auto-placed {
            display: none !important;
        }"""

ad_immunity_css = """        /* CALCULATOR IMMUNITY: Never allow Auto Ads to disrupt interactive calculator controls */
        .tj360-calculator-root .tj360-calc-grid > .google-auto-placed,
        .tj360-calculator-root .tj360-calc-card .google-auto-placed,
        .tj360-calculator-root .tj360-col-grid .google-auto-placed,
        .tj360-calculator-root .tj360-payslip-grid .google-auto-placed,
        .tj360-calculator-root .tj360-tabs-box .google-auto-placed,
        .tj360-calculator-root #old-regime-inputs .google-auto-placed,
        .tj360-calculator-root .tj360-calc-hero .google-auto-placed {
            display: none !important;
        }

        /* ============================================================
           UNIVERSAL METADATA GRID, TABLE & UI AD IMMUNITY SHIELD (v8.0.0)
           ============================================================ */
        /* 1. Strict suppression of any Auto Ads inside Job Specification grids, tables, and UI cards */
        .tj-facts .google-auto-placed,
        .tj-fact .google-auto-placed,
        dl.tj-facts > .google-auto-placed,
        .tj360-spec-card .google-auto-placed,
        .tj360-spec-grid .google-auto-placed,
        .job-overview .google-auto-placed,
        .job_listing-overview .google-auto-placed,
        .single_job_listing .overview .google-auto-placed,
        .company_header .google-auto-placed,
        .tj-source .google-auto-placed,
        .tj-apply .google-auto-placed,
        .tj360-cta-btn .google-auto-placed,
        .single-job_listing .application_button .google-auto-placed,
        .tj360-salary-teaser .google-auto-placed,
        .tj360-share-bar .google-auto-placed,
        .tj360-alert-card .google-auto-placed,
        .tj360-similar-roles .google-auto-placed,
        .site-header .google-auto-placed,
        #masthead .google-auto-placed,
        .header-main .google-auto-placed,
        .header-t .google-auto-placed,
        .breadcrumb-wrap .google-auto-placed,
        .entry-header .google-auto-placed,
        .page-header .google-auto-placed,
        table .google-auto-placed,
        .google-auto-placed:empty {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
            max-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            position: absolute !important;
            pointer-events: none !important;
        }

        /* 2. STRICT GRID INTEGRITY: Only .tj-fact items are permitted within dl.tj-facts */
        dl.tj-facts > :not(.tj-fact) {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
            width: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }

        /* 3. Site Header & Navigation Z-Index Security (Immunity against Top Overlap) */
        #masthead,
        .site-header,
        .header-main,
        .header-t {
            position: relative !important;
            z-index: 999999 !important;
        }"""

assert calc_immunity_target in code, "Could not find calc_immunity_target in snippet 206"
code = code.replace(calc_immunity_target, ad_immunity_css)

# 4. Standardize .tj360-ad-slot styling
old_ad_slot_css = """        /* Curated Internal Ad Slot Card */
        .tj360-ad-slot {
            background: #f8fafc !important;
            border: 1px dashed #cbd5e1 !important;
            border-radius: 12px !important;
            padding: 18px 16px 14px !important;
            box-sizing: border-box !important;
        }

        .tj360-ad-label {
            display: block !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.08em !important;
            text-transform: uppercase !important;
            color: #94a3b8 !important;
            margin-bottom: 12px !important;
            line-height: 1 !important;
            text-align: center !important;
        }"""

new_ad_slot_css = """        /* Standardized High-CTR Ad Slot Card (Industry Benchmark) */
        .tj360-ad-slot {
            background: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px !important;
            padding: 16px 14px 12px !important;
            box-sizing: border-box !important;
            max-width: 760px !important;
            width: 100% !important;
            margin: 28px auto !important;
            box-shadow: 0 2px 8px rgba(0,0,0,0.02) !important;
            text-align: center !important;
            clear: both !important;
        }

        .tj360-ad-slot-leaderboard {
            margin-top: 18px !important;
            margin-bottom: 28px !important;
        }

        .tj360-ad-slot-incontent {
            margin-top: 32px !important;
            margin-bottom: 32px !important;
        }

        .tj360-ad-slot-footer {
            margin-top: 32px !important;
            margin-bottom: 24px !important;
        }

        .tj360-ad-label {
            display: block !important;
            font-family: var(--tj-font-stack) !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.1em !important;
            text-transform: uppercase !important;
            color: #94a3b8 !important;
            margin-bottom: 10px !important;
            line-height: 1 !important;
            text-align: center !important;
        }"""

assert old_ad_slot_css in code, "Could not find old_ad_slot_css in snippet 206"
code = code.replace(old_ad_slot_css, new_ad_slot_css)

# 5. Fix Google Auto Ads stripping and inject exclusion tags
old_unblock_block = """    // 2. UNBLOCK GOOGLE ADSENSE AUTO ADS: Remove sweeping google-anno-skip
    $content = str_replace(
        ['class="tj360-rich-job-container google-anno-skip"', 'class="tj360-pillar-article google-anno-skip"', 'class="tj360-job google-anno-skip"', 'data-google-anno-skip="true"'],
        ['class="tj360-rich-job-container"', 'class="tj360-pillar-article"', 'class="tj360-job"', ''],
        $content
    );"""

new_exclusion_block = """    // 2. UNIVERSAL GOOGLE AUTO ADS EXCLUSION TAGGING: Protect all structured metadata, cards and tables
    // Protect Job Specification grids and individual cells from automated ad intrusion
    $content = str_replace(
        ['<dl class="tj-facts"', '<dl class=\\'tj-facts\\''],
        '<dl class="tj-facts google-anno-skip" data-google-anno-skip="true"',
        $content
    );
    $content = str_replace(
        ['<div class="tj-fact"', '<div class=\\'tj-fact\\''],
        '<div class="tj-fact google-anno-skip" data-google-anno-skip="true"',
        $content
    );
    $content = str_replace(
        ['<div class="tj360-spec-card"', '<div class=\\'tj360-spec-card\\''],
        '<div class="tj360-spec-card google-anno-skip" data-google-anno-skip="true"',
        $content
    );
    $content = str_replace(
        ['<div class="tj360-spec-grid"', '<div class=\\'tj360-spec-grid\\''],
        '<div class="tj360-spec-grid google-anno-skip" data-google-anno-skip="true"',
        $content
    );
    $content = str_replace(
        ['<div class="tj-source"', '<div class=\\'tj-source\\''],
        '<div class="tj-source google-anno-skip" data-google-anno-skip="true"',
        $content
    );
    $content = str_replace(
        ['<div class="tj-apply"', '<div class=\\'tj-apply\\''],
        '<div class="tj-apply google-anno-skip" data-google-anno-skip="true"',
        $content
    );"""

assert old_unblock_block in code, "Could not find old_unblock_block in snippet 206"
code = code.replace(old_unblock_block, new_exclusion_block)

# 6. Add google-anno-skip to injected elements
code = code.replace(
    '<div class="tj360-human-meta"',
    '<div class="tj360-human-meta google-anno-skip" data-google-anno-skip="true"'
)
code = code.replace(
    '<div class="tj360-share-bar"',
    '<div class="tj360-share-bar google-anno-skip" data-google-anno-skip="true"'
)
code = code.replace(
    '<div class="tj360-salary-teaser"',
    '<div class="tj360-salary-teaser google-anno-skip" data-google-anno-skip="true"'
)
code = code.replace(
    '<div class="tj360-alert-card"',
    '<div class="tj360-alert-card google-anno-skip" data-google-anno-skip="true"'
)
code = code.replace(
    '<div class="tj360-sticky-apply-bar"',
    '<div class="tj360-sticky-apply-bar google-anno-skip" data-google-anno-skip="true"'
)
code = code.replace(
    '<div class="tj360-similar-roles"',
    '<div class="tj360-similar-roles google-anno-skip" data-google-anno-skip="true"'
)

# 7. Update Ad Slots with semantic slot classes
code = code.replace(
    '$ad_top = \'<div class="tj360-ad-slot">',
    '$ad_top = \'<div class="tj360-ad-slot tj360-ad-slot-leaderboard">'
)
code = code.replace(
    '$ad_mid = \'<div class="tj360-ad-slot" style="margin:26px auto;">',
    '$ad_mid = \'<div class="tj360-ad-slot tj360-ad-slot-incontent">'
)
code = code.replace(
    '$ad_bottom = \'<div class="tj360-ad-slot">',
    '$ad_bottom = \'<div class="tj360-ad-slot tj360-ad-slot-footer">'
)

# 8. Add MutationObserver Real-Time DOM Sentinel into the script block
old_script = """        // 2. Candidate Job Alert AJAX Handler"""

sentinel_script = """        // 2. Candidate Job Alert AJAX Handler"""
new_sentinel = """        // 2. UNIVERSAL AD IMMUNITY SENTINEL: Real-time purge of any Auto Ads in metadata tables or cards
        function tj360_purge_illegal_ads() {
            var badSelectors = [
                'dl.tj-facts .google-auto-placed',
                'dl.tj-facts > :not(.tj-fact)',
                '.tj-fact .google-auto-placed',
                '.tj360-spec-card .google-auto-placed',
                '.tj360-spec-grid .google-auto-placed',
                '.job-overview .google-auto-placed',
                '.job_listing-overview .google-auto-placed',
                '.single_job_listing .overview .google-auto-placed',
                '.tj360-salary-teaser .google-auto-placed',
                '.tj360-share-bar .google-auto-placed',
                '.tj360-alert-card .google-auto-placed',
                '.tj-apply .google-auto-placed',
                '#masthead .google-auto-placed',
                '.site-header .google-auto-placed',
                '.header-main .google-auto-placed',
                '.breadcrumb-wrap .google-auto-placed',
                '.entry-header .google-auto-placed'
            ];
            for (var i = 0; i < badSelectors.length; i++) {
                var els = document.querySelectorAll(badSelectors[i]);
                for (var j = 0; j < els.length; j++) {
                    var el = els[j];
                    if (el && el.parentNode) {
                        el.style.display = 'none';
                        el.parentNode.removeChild(el);
                    }
                }
            }
        }
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', tj360_purge_illegal_ads);
        } else {
            tj360_purge_illegal_ads();
        }
        if (window.MutationObserver) {
            var obs = new MutationObserver(function() {
                tj360_purge_illegal_ads();
            });
            obs.observe(document.body || document.documentElement, { childList: true, subtree: true });
        }

        // 3. Candidate Job Alert AJAX Handler"""

assert old_script in code, "Could not find old_script in snippet 206"
code = code.replace(old_script, new_sentinel)

# Save file
with open('snippet_206_v800_standard_ads.php', 'w', encoding='utf-8') as f:
    f.write(code)

print("Saved snippet_206_v800_standard_ads.php successfully. Length:", len(code))

# Deploy to WordPress via REST API
env = {}
with open('.env') as f:
    for line in f:
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip().strip('"\'')

wp_url = env.get('TECHJOBS_WP_URL', env.get('WP_URL'))
wp_user = env.get('TECHJOBS_WP_USERNAME', env.get('WP_USERNAME'))
wp_pass = env.get('TECHJOBS_WP_APP_PASSWORD', env.get('WP_APP_PASSWORD'))

auth = (wp_user, wp_pass)
payload = {
    'name': 'TechJobs360 Elite Growth, Monetization & UX Design System (v8.0.0 - Standardized Ad Layout & Universal Grid Immunity)',
    'code': code,
    'scope': 'global',
    'active': True
}

r = requests.post(f'{wp_url}/wp-json/code-snippets/v1/snippets/206', auth=auth, json=payload)
print('Snippet 206 deploy status:', r.status_code)
if r.status_code == 200:
    res = r.json()
    print(f"Deployed ID: {res.get('id')}, Name: {res.get('name')}, Active: {res.get('active')}")
else:
    print('Deploy error:', r.text[:300])

# Trigger LiteSpeed Cache purge
print("Purging LiteSpeed cache...")
try:
    purge_headers = {
        'User-Agent': 'Mozilla/5.0',
        'X-LiteSpeed-Purge': '*'
    }
    pr = requests.get(f'{wp_url}/', headers=purge_headers, auth=auth, timeout=10)
    print("LiteSpeed purge status:", pr.status_code)
except Exception as e:
    print("Purge warning:", e)
