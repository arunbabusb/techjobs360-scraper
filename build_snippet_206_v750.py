import re

with open('snippet_206_live.php', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update Version in docblock
code = re.sub(
    r'\* Version: 7\.4\.0[^\n]*',
    '* Version: 7.5.0 - Absolute AdSense Clearance, Iframe Isolation & Title Position Engine',
    code
)

# 2. Update H1 Title & Page Header CSS
old_h1_block = """        /* H1 Title */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .page-title {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.025em !important;
            margin-bottom: 1.25rem !important;
        }"""

new_h1_block = """        /* ============================================================
           TITLE & HEADER POSITION REFINEMENT ENGINE (IMMUNE TO AD OVERLAPS)
           ============================================================ */
        /* Category Archive / Taxonomy Page Header Container */
        .site-content > header.page-header,
        header.page-header {
            clear: both !important;
            display: block !important;
            margin-top: 38px !important;
            margin-bottom: 28px !important;
            padding-top: 14px !important;
            padding-bottom: 8px !important;
            position: relative !important;
            z-index: 10 !important;
            text-align: center !important;
        }

        /* Category Archive Title */
        .page-title,
        .site-content header.page-header .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(26px, 4vw, 36px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 18px !important;
            margin-bottom: 16px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* Single Post / Single Job Listing Entry Header */
        header.entry-header,
        .single .site-main article header.entry-header,
        .single-post header.entry-header,
        .single-job_listing header.entry-header {
            clear: both !important;
            display: block !important;
            margin-top: 30px !important;
            margin-bottom: 24px !important;
            position: relative !important;
            z-index: 10 !important;
        }

        /* H1 Title on Single Posts & Pages */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .single-job_listing h1.entry-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(24px, 3.5vw, 34px) !important;
            font-weight: 800 !important;
            line-height: 1.3 !important;
            letter-spacing: -0.025em !important;
            clear: both !important;
            display: block !important;
            margin-top: 14px !important;
            margin-bottom: 1.25rem !important;
            position: relative !important;
            z-index: 10 !important;
        }"""

if old_h1_block in code:
    code = code.replace(old_h1_block, new_h1_block)
    print("Replaced H1 and Page Header CSS successfully!")
else:
    print("Warning: old_h1_block not found exactly!")

# 3. Update Ad Overlap Shield CSS
old_ad_block = """        /* AdSense Auto-Ad Overlap Protection Shield */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        div[id^="aswift_"],
        iframe[id^="aswift_"] {
            clear: both !important;
            margin: 24px auto !important;
            position: relative !important;
            z-index: 5 !important;
            max-width: 100% !important;
        }"""

new_ad_block = """        /* ============================================================
           AD PLACEMENT REFINEMENT & OVERLAP IMMUNITY ENGINE
           ============================================================ */
        /* Outer Ad Containers: Safe Margins, Stacking & Absolute Clearance */
        .google-auto-placed,
        .adsbygoogle,
        .tj360-ad-slot,
        .code-block {
            clear: both !important;
            display: block !important;
            margin-top: 36px !important;
            margin-bottom: 42px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            position: relative !important;
            z-index: 2 !important;
            width: 100% !important;
            max-width: 100% !important;
            overflow: visible !important;
            text-align: center !important;
        }

        /* Specific Ad Slot In-Content Styling */
        ins.adsbygoogle {
            display: block !important;
            margin: 0 auto !important;
            clear: both !important;
            max-width: 100% !important;
        }

        /* CRITICAL RESET: Neutralize inner Google iframe shift.
           NEVER apply margins or relative positioning to Google's internal iframes/hosts! */
        ins.adsbygoogle div[id^="aswift_"],
        ins.adsbygoogle iframe[id^="aswift_"],
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
            vertical-align: bottom !important;
        }

        /* Dedicated Curated Ad Slot Card */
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
        }

        /* Ensure Site Content & Acc-Content Boundaries Maintain Proper Flow */
        #acc-content,
        .site-content,
        #primary,
        .content-area {
            position: relative !important;
            clear: both !important;
        }"""

if old_ad_block in code:
    code = code.replace(old_ad_block, new_ad_block)
    print("Replaced Ad Overlap Shield CSS successfully!")
else:
    print("Warning: old_ad_block not found exactly!")

with open('snippet_206_v750.php', 'w', encoding='utf-8') as f:
    f.write(code)
print("Saved snippet_206_v750.php, length:", len(code))
