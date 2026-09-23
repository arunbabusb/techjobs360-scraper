import os
import sys
import json
import urllib.request
import base64
import time

sys.stdout.reconfigure(encoding='utf-8')

WP_URL      = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = "***REMOVED***"

creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
}

with open("snippet_206_v760.php", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update Title and version comments
code = code.replace("v7.6.0 - Color Grading & Typography Benchmark", "v7.7.0 - Fluid Responsive Desktop & Mobile Typography Engine")
code = code.replace("AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.6.0)", "AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.7.0)")
code = code.replace("3. INDUSTRY-BENCHMARK EDITORIAL HYPERLINKS & CTA ARCHITECTURE (v7.6.0)", "3. INDUSTRY-BENCHMARK EDITORIAL HYPERLINKS & CTA ARCHITECTURE (v7.7.0)")

# 2. Upgrade Muted Text Color Token (#64748b -> #475569 for 7.0:1 WCAG AAA sunlight readability)
code = code.replace(
    "--tj-text-muted: #64748b;      /* Slate 500 for timestamps, labels, meta */",
    "--tj-text-muted: #475569;      /* Slate 600 for timestamps, labels, meta (7.0:1 WCAG AAA Sunlight Contrast) */"
)

# 3. Upgrade Desktop Baseline Typography (Paragraphs, Headings, Lists)
old_baseline = """        /* Paragraphs & Core Body Text: Crisp, High-Contrast */
        .single-post .entry-content,
        .single-post .entry-content p,
        .single-job_listing .entry-content,
        .single-job_listing .entry-content p,
        .entry-content,
        .entry-content p,
        .tj360-job-detail,
        .tj360-job-detail p,
        .tj360-rich-job-container,
        .tj360-rich-job-container p,
        .tj360-pillar-article,
        .tj360-pillar-article p,
        .tj360-job,
        .tj360-job p,
        .tj360-desc-body,
        .tj360-desc-body p,
        .content-conclusion,
        .content-conclusion p {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-size: 16px !important;
            font-weight: 400 !important;
            line-height: 1.8 !important;
            letter-spacing: -0.006em !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        .single-post .entry-content p,
        .single-job_listing .entry-content p,
        .entry-content p {
            margin-bottom: 1.35rem !important;
        }

        
        h1, h2, h3, h4, h5, h6,
        h1.entry-title,
        .entry-content h2,
        .entry-content h3 {
            font-family: var(--tj-font-heading) !important;
        }

        /* H1 Title */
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
        }

        /* H2 Section Headings with Visual Accent Line */
        .single-post .entry-content h2,
        .single-job_listing .entry-content h2,
        .entry-content h2,
        .tj360-job-detail h2,
        .tj360-job h2,
        .tj360-rich-job-container h2,
        .content-conclusion h2 {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-heading) !important;
            font-size: 1.38rem !important;
            font-weight: 800 !important;
            line-height: 1.35 !important;
            letter-spacing: -0.018em !important;
            margin-top: 2.25rem !important;
            margin-bottom: 0.85rem !important;
            padding-bottom: 0.45rem !important;
            border-bottom: 2px solid var(--tj-border) !important;
        }

        /* H3 Sub-headings */
        .single-post .entry-content h3,
        .single-job_listing .entry-content h3,
        .entry-content h3,
        .tj360-job-detail h3,
        .tj360-job h3,
        .tj360-rich-job-container h3 {
            font-family: var(--tj-font-stack) !important;
            color: #1e293b !important;
            font-size: 1.16rem !important;
            font-weight: 750 !important;
            line-height: 1.4 !important;
            letter-spacing: -0.012em !important;
            margin-top: 1.75rem !important;
            margin-bottom: 0.65rem !important;
        }"""

new_baseline = """        /* Paragraphs & Core Body Text: Crisp, High-Contrast Desktop Baseline (17.5px / 1.72 Line-Height) */
        .single-post .entry-content,
        .single-post .entry-content p,
        .single-job_listing .entry-content,
        .single-job_listing .entry-content p,
        .entry-content,
        .entry-content p,
        .tj360-job-detail,
        .tj360-job-detail p,
        .tj360-rich-job-container,
        .tj360-rich-job-container p,
        .tj360-pillar-article,
        .tj360-pillar-article p,
        .tj360-job,
        .tj360-job p,
        .tj360-desc-body,
        .tj360-desc-body p,
        .content-conclusion,
        .content-conclusion p {
            font-family: var(--tj-font-stack) !important;
            color: var(--tj-text-main) !important;
            font-size: 17.5px !important;
            font-weight: 400 !important;
            line-height: 1.72 !important;
            letter-spacing: -0.006em !important;
            -webkit-font-smoothing: antialiased !important;
            -moz-osx-font-smoothing: grayscale !important;
        }

        .single-post .entry-content p,
        .single-job_listing .entry-content p,
        .entry-content p {
            margin-bottom: 1.4rem !important;
        }

        h1, h2, h3, h4, h5, h6,
        h1.entry-title,
        .entry-content h2,
        .entry-content h3 {
            font-family: var(--tj-font-heading) !important;
        }

        /* H1 Title (Desktop Fluid Scale) */
        h1.entry-title,
        .single-post h1.entry-title,
        .single-post .entry-header h1,
        .single-job_listing h1.entry-title,
        .page-title {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: clamp(26px, 3.8vw, 36px) !important;
            font-weight: 800 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.025em !important;
            margin-bottom: 1.25rem !important;
        }

        /* H2 Section Headings (Authoritative 27px Desktop Presence) */
        .single-post .entry-content h2,
        .single-job_listing .entry-content h2,
        .entry-content h2,
        .tj360-job-detail h2,
        .tj360-job h2,
        .tj360-rich-job-container h2,
        .content-conclusion h2 {
            font-family: var(--tj-font-heading) !important;
            color: var(--tj-heading) !important;
            font-size: 1.68rem !important; /* ~27px */
            font-weight: 800 !important;
            line-height: 1.32 !important;
            letter-spacing: -0.018em !important;
            margin-top: 2.35rem !important;
            margin-bottom: 0.95rem !important;
            padding-bottom: 0.5rem !important;
            border-bottom: 2px solid var(--tj-border) !important;
        }

        /* H3 Sub-headings (Clear 20.5px Typographic Step-Down) */
        .single-post .entry-content h3,
        .single-job_listing .entry-content h3,
        .entry-content h3,
        .tj360-job-detail h3,
        .tj360-job h3,
        .tj360-rich-job-container h3 {
            font-family: var(--tj-font-heading) !important;
            color: #1e293b !important;
            font-size: 1.28rem !important; /* ~20.5px */
            font-weight: 750 !important;
            line-height: 1.38 !important;
            letter-spacing: -0.012em !important;
            margin-top: 1.85rem !important;
            margin-bottom: 0.7rem !important;
        }"""

if old_baseline in code:
    code = code.replace(old_baseline, new_baseline)
    print("[OK] Replaced Desktop Baseline Typography.")
else:
    print("[ERROR] Could not find exact old_baseline chunk!")
    sys.exit(1)

# 4. Upgrade List Item Font Size on Desktop (17px / 1.72 line-height)
code = code.replace(
    "font-size: 16px !important;\n            font-weight: 400 !important;\n            font-style: normal !important;\n            line-height: 1.75 !important;",
    "font-size: 17px !important;\n            font-weight: 400 !important;\n            font-style: normal !important;\n            line-height: 1.72 !important;"
)

# 5. Expand and Perfect the Mobile Media Query (@media (max-width: 768px))
old_mobile_mq = """        @media (max-width: 768px) {
            .tj360-sticky-apply-bar {
                display: flex;
                position: fixed;
                bottom: 0;
                left: 0;
                width: 100%;
                background: #ffffff;
                border-top: 1.5px solid #e2e8f0;
                box-shadow: 0 -4px 18px rgba(0,0,0,0.08);
                padding: 12px 16px;
                padding-bottom: max(12px, env(safe-area-inset-bottom));
                align-items: center;
                justify-content: space-between;
                z-index: 99999;
                box-sizing: border-box;
                transform: translateY(110%);
                transition: transform 0.25s ease-in-out;
            }
            .tj360-sticky-apply-bar.is-visible {
                transform: translateY(0);
            }
            .tj360-sticky-info {
                max-width: 62%;
                overflow: hidden;
            }
            .tj360-sticky-title {
                font-size: 13.5px;
                font-weight: 700;
                color: #0f172a;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                line-height: 1.3;
            }
            .tj360-sticky-sub {
                font-size: 11.5px;
                color: #64748b;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .tj360-sticky-btn {
                background: #0f172a !important;
                color: #ffffff !important;
                padding: 10px 20px !important;
                border-radius: 6px !important;
                font-size: 13.5px !important;
                font-weight: 700 !important;
                text-decoration: none !important;
                white-space: nowrap;
            }
        }"""

new_mobile_mq = """        @media (max-width: 768px) {
            /* 1. Mobile Body Copy: Crisp 16px with Tighter 1.62 Line-Height (Zero Double-Spacing Fatigue) */
            .single-post .entry-content,
            .single-post .entry-content p,
            .single-job_listing .entry-content,
            .single-job_listing .entry-content p,
            .entry-content,
            .entry-content p,
            .tj360-job-detail,
            .tj360-job-detail p,
            .tj360-rich-job-container,
            .tj360-rich-job-container p,
            .tj360-pillar-article,
            .tj360-pillar-article p,
            .tj360-job,
            .tj360-job p,
            .tj360-desc-body,
            .tj360-desc-body p,
            .content-conclusion,
            .content-conclusion p {
                font-size: 16px !important;
                line-height: 1.62 !important;
                letter-spacing: -0.004em !important;
                margin-bottom: 1.15rem !important;
            }

            .single-post .entry-content li,
            .single-job_listing .entry-content li,
            .entry-content li,
            .tj360-job-detail li,
            .tj360-desc-body li {
                font-size: 15.5px !important;
                line-height: 1.6 !important;
                margin-bottom: 0.5rem !important;
            }

            /* 2. Mobile Heading Hierarchy (Proportionate Scaling) */
            h1.entry-title,
            .single-post h1.entry-title,
            .single-post .entry-header h1,
            .single-job_listing h1.entry-title,
            .page-title {
                font-size: 25px !important;
                line-height: 1.3 !important;
                margin-top: 10px !important;
                margin-bottom: 1rem !important;
            }

            .single-post .entry-content h2,
            .single-job_listing .entry-content h2,
            .entry-content h2,
            .tj360-job-detail h2,
            .tj360-job h2,
            .tj360-rich-job-container h2,
            .content-conclusion h2 {
                font-size: 21.5px !important;
                line-height: 1.35 !important;
                margin-top: 1.85rem !important;
                margin-bottom: 0.75rem !important;
                padding-bottom: 0.35rem !important;
            }

            .single-post .entry-content h3,
            .single-job_listing .entry-content h3,
            .entry-content h3,
            .tj360-job-detail h3,
            .tj360-job h3,
            .tj360-rich-job-container h3 {
                font-size: 17.5px !important;
                line-height: 1.4 !important;
                margin-top: 1.45rem !important;
                margin-bottom: 0.55rem !important;
            }

            /* 3. Mobile Tables (Salary Breakdowns & Tech Stack Matrices: Compact 13px, No Truncation) */
            .entry-content table,
            .tj360-pillar-article table {
                font-size: 13px !important;
            }
            .entry-content table th,
            .entry-content table td,
            .tj360-pillar-article table th,
            .tj360-pillar-article table td {
                padding: 8px 10px !important;
                line-height: 1.45 !important;
            }

            /* 4. Mobile Meta & Social Share Touch Targets */
            .tj360-human-meta {
                font-size: 12px !important;
                gap: 6px !important;
                padding-bottom: 8px !important;
                margin-bottom: 12px !important;
            }
            .tj360-share-bar {
                gap: 6px !important;
            }
            .tj360-share-bar span {
                font-size: 11.5px !important;
                width: 100% !important;
                margin-bottom: 4px !important;
            }
            .tj-btn-share-wa,
            .tj-btn-share-tg,
            .tj-btn-share-copy {
                padding: 7px 12px !important;
                font-size: 12px !important;
                flex: 1 1 auto !important;
                text-align: center !important;
                min-height: 36px !important;
            }

            /* 5. Mobile Ad Margin Tuning (Compact, Non-Intrusive Spacing) */
            .google-auto-placed,
            ins.adsbygoogle,
            .adsbygoogle,
            .tj360-ad-slot,
            .code-block {
                margin-top: 24px !important;
                margin-bottom: 28px !important;
            }

            /* 6. Mobile Bottom-Docked Sticky Apply Bar */
            .tj360-sticky-apply-bar {
                display: flex;
                position: fixed;
                bottom: 0;
                left: 0;
                width: 100%;
                background: #ffffff;
                border-top: 1.5px solid #e2e8f0;
                box-shadow: 0 -4px 18px rgba(0,0,0,0.08);
                padding: 12px 16px;
                padding-bottom: max(12px, env(safe-area-inset-bottom));
                align-items: center;
                justify-content: space-between;
                z-index: 99999;
                box-sizing: border-box;
                transform: translateY(110%);
                transition: transform 0.25s ease-in-out;
            }
            .tj360-sticky-apply-bar.is-visible {
                transform: translateY(0);
            }
            .tj360-sticky-info {
                max-width: 62%;
                overflow: hidden;
            }
            .tj360-sticky-title {
                font-size: 13.5px;
                font-weight: 700;
                color: #0f172a;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                line-height: 1.3;
            }
            .tj360-sticky-sub {
                font-size: 11.5px;
                color: #475569;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .tj360-sticky-btn {
                background: #0f172a !important;
                color: #ffffff !important;
                padding: 10px 20px !important;
                border-radius: 6px !important;
                font-size: 13.5px !important;
                font-weight: 700 !important;
                text-decoration: none !important;
                white-space: nowrap;
            }
        }"""

if old_mobile_mq in code:
    code = code.replace(old_mobile_mq, new_mobile_mq)
    print("[OK] Replaced and expanded Mobile Media Query.")
else:
    print("[ERROR] Could not find exact old_mobile_mq chunk!")
    sys.exit(1)

# 6. Update PHP strings for metadata & sharing to use #475569 for high outdoor contrast
code = code.replace('color:#64748b;text-decoration:none;font-size:12.5px;', 'color:#475569;text-decoration:none;font-size:12.5px;font-weight:500;')
code = code.replace('color:#64748b;font-weight:600;font-size:12.5px;', 'color:#475569;font-weight:600;font-size:12.5px;')
code = code.replace('color:#64748b;margin-bottom:14px;', 'color:#475569;margin-bottom:14px;')

# Save locally to snippet_206_v770.php
with open("snippet_206_v770.php", "w", encoding="utf-8") as f:
    f.write(code)

print(f"Wrote snippet_206_v770.php, length: {len(code)}")

# Deploy to WordPress via Code Snippets REST API
snippet_name = "TechJobs360 Elite Growth, Monetization & UX Design System (v7.7.0 - Fluid Responsive Desktop & Mobile Typography Engine)"
payload = {
    "name": snippet_name,
    "code": code,
    "active": True
}

req_patch = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps(payload).encode("utf-8"),
    headers=headers,
    method="POST"
)

print("Deploying Snippet 206 v7.7.0 to WordPress...")
try:
    with urllib.request.urlopen(req_patch, timeout=30) as res:
        resp_data = json.loads(res.read().decode("utf-8"))
        print(f"✅ Successfully deployed Snippet 206! ID: {resp_data.get('id')}, Active: {resp_data.get('active')}")
        print(f"Name: {resp_data.get('name')}")
except Exception as e:
    print(f"❌ Error deploying snippet: {e}")
    sys.exit(1)
