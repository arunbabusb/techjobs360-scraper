# SEO & Revenue Optimization for techjobs360-scraper

## Overview

This guide covers SEO optimization and revenue generation for the job listing portal.

### Current Setup

- **Primary:** Job listings aggregated from multiple sources
- **Status:** All listings noindexed (preserve domain authority)
- **AdSense:** Auto Ads on `/jobs/` hub and category pages

### Revenue Strategy

#### 1. AdSense (Current)
- **Placement:** `/jobs/`, category pages, job search results
- **RPM:** $1-3 (job listing content)
- **Monthly Estimate:** 100K sessions × $0.50 = $50/month

#### 2. Sponsored Job Listings (High Priority)

**Model:** Charge recruiters for featured listings
- **Price:** $50-200 per featured slot per month
- **Placement:** Top of `/jobs/` page and category pages
- **Target:** 5-10 featured listings/month = $250-2000/month

**Implementation:**
```
1. Create WordPress custom post type "Featured_Listing"
2. Add recruitment agency contact form
3. Store featured listings in featured_jobs table
4. Display via shortcode on /jobs/ page
```

**Contact Process:**
```
Subject: Feature Your Job Listing on TechJobs360 (5K Monthly Views)
Body: 
"We have 100,000+ monthly visits from tech professionals. 
Feature your job listing on our homepage for $100/month.
Top 3 placements get guaranteed 3-month commitments."
```

#### 3. Recruitment Referrals (Medium Priority)

**Model:** Affiliate/referral fees for job placements
- **Commission:** $20-50 per hire (typical: 20 hires/month)
- **Revenue:** $400-1000/month

**Implementing:**
```
1. Set up affiliate tracking URLs (UTM parameters)
2. Track job view → application → hire conversions
3. Manual commission tracking via spreadsheet/simple CRM
4. Contact recruiters monthly for hire confirmations
```

#### 4. Resume Database Access (Future)

**Model:** Sell access to candidate profiles
- **Revenue:** $500-2000/month (requires candidate registration)

---

## SEO Optimization

### Current Issues (Fixed by techjobs360-seo-enhancer.php)

- ✓ Listings noindexed (preserve authority)
- ✓ Rank Math integration
- ✓ Schema markup for JobPosting
- ✓ 410 Gone for deleted jobs

### Improvements

#### 1. Blog Content (New)

**Strategy:** Add weekly "Tech Job Market" blog posts
- **Frequency:** Weekly (Monday 9 AM)
- **Topic:** Job market trends, salary data, hiring insights
- **Length:** 1500-2000 words
- **Internal Links:** Link to relevant job categories
- **Image:** Job market chart/infographic

**Example Topics:**
- "Top 5 In-Demand Tech Skills (Q3 2026)"
- "Tech Salary Trends: Data Engineers vs. Backend"
- "Remote vs. Office: Which Pays More?"
- "Bengaluru Tech Jobs: Market Analysis"

#### 2. Meta Tags

**For `/jobs/` hub:**
```
Title: "Browse 20,000+ Tech Jobs — Software, Data, AI, DevOps, Remote"
Meta: "Search 20,000+ live tech jobs updated daily..."
Schema: CollectionPage + JobPosting array
```

**For category pages:**
```
/jobs/category/data-science/
Title: "Top Data Science Jobs in India (500+ Openings)"
Meta: "Find latest data scientist positions..."
```

#### 3. Internal Linking

**Link targets:**
- Category pages to each other
- Blog posts to job categories
- Job listings to related categories (via sidebar/related)

**Example:**
In blog post: "Top Data Science skills" → links to `/jobs/category/data-science/`

---

## Implementation Checklist

### Week 1: Setup
- [ ] Review `enhanced_content_pipeline.py` for blog generation
- [ ] Review `seo_care_suite.py` for SEO audits
- [ ] Set up OmniRoute credentials (if using AI for blog)

### Week 2: Revenue Setup
- [ ] Create WordPress page for "Sponsor a Job Listing"
- [ ] Draft outreach email template for recruiters
- [ ] Create featured listings tracking spreadsheet

### Week 3: SEO Improvements
- [ ] Run `seo_care_suite.py --site techjobs360 --export audit.json`
- [ ] Fix critical issues (meta tags, schema)
- [ ] Set up category page templates with proper meta

### Week 4: Content
- [ ] Write first 2-3 blog posts (tech job market trends)
- [ ] Publish weekly (set schedule)
- [ ] Monitor traffic & rank progress

---

## Monitoring Metrics

### Traffic & Engagement
- Unique visitors to `/jobs/` (target: 10K+/month)
- Job views per listing (target: 20+)
- Conversion rate to external job site (track with UTM)

### Revenue
- Featured listing inquiries/month
- Actual sponsored listings placed
- Referral commissions (hires closed)
- AdSense RPM & impressions

### SEO
- Keyword rankings (target 50+ keywords in top 20)
- Organic traffic to blog
- Internal link click-through rates

---

## Tools

**SEO Audit:**
```bash
python seo_care_suite.py --site techjobs360 --export report.json
```

**Blog Generation (if using AI):**
```bash
python enhanced_content_pipeline.py --site techjobs360 --type blog \
  --topic "Top Tech Jobs Q3 2026" --draft
```

**Revenue Tracking:**
Keep spreadsheet with:
- Date | Recruiter | Job Title | Featured Cost | Placement Fee | Notes
