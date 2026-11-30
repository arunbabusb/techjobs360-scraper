# TechJobs360 — Architecture Standards & Lessons Learned

> **Document Version:** 2.0 (Autonomous Production Standard)  
> **Target Domain:** [https://www.techjobs360.com](https://www.techjobs360.com)  
> **Core Objective:** Deliver an automated, high-contrast, responsive, high-traffic, SEO-rich tech job & career platform with zero visual contrast bugs, zero thin content, and maximum organic discovery.

---

## 1. Executive Summary of Key Architectural Lessons

| Category | Past Friction Point | Autonomous Solution Deployed |
| :--- | :--- | :--- |
| **Color Contrast & Theme** | Dark container cards on dark backgrounds caused black text to become unreadable. | Enforce **100% Crisp High-Contrast Light Theme**: `#ffffff` container cards, `#0f172a` deep-navy headings, `#334155` body text, and `2px solid #e2e8f0` borders. |
| **Screen-Independent Layout** | Single job posts collapsed into a narrow 300px column on wide desktop monitors due to empty theme sidebars. | Enforced **Fluid Responsive Canvas (`max-width: 1160px`)** across Desktop, Tablet, and Mobile with sidebar suppression on single posts. |
| **Category Pill Aesthetics** | WordPress outputted raw floating commas (`, `) between category links, causing awkward multi-line broken tags. | Active **Filter Interception (`the_category`, `the_category_list`)** to strip all raw commas and render clean Flexbox badge rows capped at 3 primary tags per card. |
| **Company Logos & Avatars** | External CDN hotlinks failed (Wikimedia CORS blocking), leaving broken `<img>` icons on cards. | **Dynamic Initial Letter Avatar Fallback System** + client-side `onerror` auto-switch ensuring 100% uptime with zero broken icons. |
| **AdSense "Ad Intents" Intrusion** | Google AdSense injected random link chips and "Discover more" accordions into title headers and job summaries. | Sitewide isolation using `class="google-anno-skip" data-google-anno-skip="true"` on all cards, headers, calculators, and CV builders. |
| **Content Quality & SEO** | 100-word thin posts resulted in weak organic rankings. | **Automated 1,200+ Word Structured Rich Post Engine** with Job Specifications Grid, Detailed Tech Stack, Exam Patterns, Interview Syllabus, and FAQ Schema. |

---

## 2. Autonomous Content Generation & Formatting Standards

Every post generated or scraped by `techjobs360_pipeline.py` MUST adhere to the following schema:

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ 🚀 Get Instant Verified Tech Hiring Alerts! (Telegram Community Banner)                     │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 📌 Job Opening Specifications Grid                                                          │
│  • 🏢 Company: [MNC Name]            • 📍 Location: [City / Remote]                         │
│  • 💰 CTC Package: [Salary Band]     • 🎓 Eligibility: [2024 / 2025 / 2026 Batch]          │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 1. Detailed Job Description & Responsibilities (Core Architecture & Frameworks)            │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 2. Key Skills & Engineering Competencies (DSA, Cloud AWS/GCP, Microservices, CI/CD)         │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 3. Selection Process & Interview Stages (OA Coding Round, System Design, HR Discussion)     │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 📄 Optimize Your Resume & Salary for this Role (Cross-Links to ATS CV Builder & Calc)       │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ 👉 Apply on Official Company Career Portal (High-Converting 100% Free CTA Button)           │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Core Career Tools Architecture

1. **In-Hand Salary Calculator ([`/in-hand-salary-calculator/`](https://www.techjobs360.com/in-hand-salary-calculator/))**:
   - Large luxury inputs (`14px 16px`), 52px dropdown height, and real-time FY 2026–27 New vs Old tax comparisons.
2. **Tech Salary & CTC Hike Calculator ([`/tech-salary-calculator/`](https://www.techjobs360.com/tech-salary-calculator/))**:
   - Monthly in-pocket increment calculations and developer percentile comparisons.
3. **ATS CV & Resume Builder ([`/cv-builder/`](https://www.techjobs360.com/cv-builder/))**:
   - Single-column ATS 98/100 recruiter-approved format with live A4 preview and 1-click PDF download.

---

## 4. Autonomous Pipeline Automation Rules

1. **Multi-Taxonomy Mapping**:
   - Every job must be mapped to at least 1 Role category (`software-engineering`, `cloud-devops`, etc.) and 1 Location / Batch category (`bangalore-tech-jobs`, `remote-tech-jobs`, `off-campus-drives-2026`).
2. **Instant Search Engine Indexing**:
   - Ping **IndexNow API** immediately upon publishing any post or page update.
3. **Social broadcast**:
   - Posts to the Telegram channel and other networks are sent by the FS Poster plugin on the site (no bot token in this repo).
