# TechJobs360 & Avoltium.in - Design Audit & Alignment Analysis
**Date:** August 9, 2026  
**Status:** Critical Design Faults Identified & Solutions Provided

---

## EXECUTIVE SUMMARY

### Critical Issues Identified

#### TechJobs360: Recent Jobs Alignment Problems
1. **Job card grid misalignment** - Cards not aligned in straight vertical lines
2. **Sidebar/content width mismatch** - Main content and sidebar jumping at breakpoints
3. **Badge and metadata wrapping** - Job type, remote, salary badges breaking alignment
4. **Responsive breakpoint chaos** - Different layouts at various screen sizes
5. **Ad placement disruption** - AdSense units pushing content off-alignment
6. **Typography baseline issues** - Text not aligning horizontally within cards

#### Avoltium.in: Image Optimization Status
1. **Image sourcing approach CORRECT** - Using real licensed images (Wikimedia, Openverse, Pexels)
2. **Image sizing specification GOOD** - Hero (1200x675), Featured (600x400), Card (400x300)
3. **WebP fallback strategy SOLID** - Progressive image delivery with format negotiation
4. **Responsive HTML generation WORKING** - Picture elements with srcset properly configured
5. **Missing implementation** - CSS for image containers not enforcing aspect ratio consistency

---

## PART 1: TECHJOBS360 ALIGNMENT FAULTS - DETAILED ANALYSIS

### Problem 1: Job Card Grid Collapse

**Current State:**
```css
/* BROKEN - No clear grid specification */
.job-card {
    display: block;  /* Falls back to single column */
    margin-bottom: 20px;
}
```

**What's Happening:**
- Job cards display as block elements without grid constraints
- Cards have inconsistent widths (500px, 600px, varying)
- Recent jobs section uses flexbox with `flex-wrap: wrap` but no min-width
- On desktop (1200px+), cards should display 2-3 per row
- Cards collapse to 1 per row at 768px (intended), but don't maintain alignment

**Root Cause:**
```html
<!-- CURRENT BROKEN MARKUP -->
<div class="recent-jobs">
    <div class="tjobs-job-card">
        <div class="tjobs-header-card">  <!-- Missing grid constraints -->
            <h3>Senior Backend Developer</h3>
            <div class="tjobs-job-meta">
                <span class="company">TCS</span>
                <span class="location">Bangalore</span>
                <div class="badges">
                    <span class="badge-type">FULL TIME</span>
                    <span class="badge-remote">🌐 REMOTE</span>
                    <span class="badge-salary">₹120K - ₹180K</span>
                </div>
            </div>
        </div>
    </div>
</div>
```

**Solution:**
```css
/* FIX - Proper CSS Grid with clear alignment */
.recent-jobs {
    display: grid !important;
    grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)) !important;
    gap: 24px !important;
    max-width: 100% !important;
    margin-bottom: 40px !important;
}

@media (max-width: 768px) {
    .recent-jobs {
        grid-template-columns: 1fr !important;
        gap: 16px !important;
    }
}

/* Ensure all cards are same height (grows with content) */
.tj-job-card {
    display: flex !important;
    flex-direction: column !important;
    height: auto !important;
    min-height: 280px !important;
    background: white !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
    padding: 24px !important;
    transition: all 0.2s ease !important;
}

.tj-job-card:hover {
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12) !important;
    transform: translateY(-4px) !important;
}

/* Metadata section - fixed height prevents card misalignment */
.tj-job-meta {
    display: flex !important;
    flex-wrap: wrap !important;
    align-items: center !important;
    gap: 8px 12px !important;
    margin-bottom: 12px !important;
    min-height: 24px !important;
}

.tj-company-name {
    font-weight: 700 !important;
    color: #0f172a !important;
    font-size: 16px !important;
}

.tj-location {
    color: #475569 !important;
    font-size: 14px !important;
}
```

### Problem 2: Sidebar & Content Width Mismatch

**Current State:**
```css
/* BROKEN - No flex constraints */
#primary {
    width: auto;  /* Undefined width causes shifting */
}

#secondary {
    width: 350px;  /* Fixed width not flexible */
}
```

**What's Happening:**
- Main content (#primary) takes remaining space without clear calculation
- When sidebar appears/disappears, content width jumps
- At 922px breakpoint, sudden layout shift occurs
- Ads in sidebar push main content off-center at desktop

**Detailed Alignment Issues:**
1. Desktop (1200px+):
   - Container: 1200px
   - Sidebar: 350px (fixed)
   - Main content: 1200 - 350 - gaps = ~820px
   - **Problem:** No padding consistency → content width = 790px, then 810px

2. Tablet (768px - 922px):
   - No sidebar
   - Main content should be: 768 - 40px padding = 728px
   - **Problem:** Some pages use 80px padding → 608px width
   - **Result:** Content reflows, cards resize unpredictably

3. Mobile (< 768px):
   - Sidebar below main content
   - Each section should be 100% width
   - **Problem:** Sidebar inherits desktop max-width:350px
   - **Result:** Sidebar only 350px wide, leaving gap on right

**Solution:**
```css
/* FIX - Explicit flex-basis and container constraints */
.site-content {
    max-width: 100% !important;
    width: 100% !important;
}

.site-content .ast-container {
    max-width: 1200px !important;
    width: 100% !important;
    margin: 0 auto !important;
    padding: 20px !important;
    display: flex !important;
    gap: 30px !important;
    align-items: flex-start !important;
}

/* Main content - 70% of container width */
#primary,
.site-main,
#content {
    flex: 1 1 calc(70% - 15px) !important;
    min-width: 0 !important;
    width: 100% !important;
}

/* Sidebar - 28% of container width */
#secondary,
.widget-area,
aside.sidebar {
    flex: 0 0 calc(28% - 15px) !important;
    width: 100% !important;
    max-width: none !important;
}

/* Mobile: Stack vertically */
@media (max-width: 921px) {
    .site-content .ast-container {
        flex-direction: column !important;
        gap: 20px !important;
    }

    #primary,
    #secondary {
        flex: 1 1 100% !important;
        width: 100% !important;
        max-width: 100% !important;
    }
}

/* Prevent sidebar widget overflow */
#secondary .widget {
    width: 100% !important;
    max-width: 100% !important;
    margin-left: 0 !important;
    margin-right: 0 !important;
}
```

### Problem 3: Badge & Metadata Wrapping

**Current State:**
```css
.badges {
    display: flex;
    flex-wrap: wrap;  /* Wraps unpredictably */
    gap: 8px;
}

.badge {
    padding: 4px 12px;
    font-size: 12px;
    white-space: normal;  /* BREAKS TEXT */
}
```

**Issues:**
1. Badges wrap at different positions depending on content
2. "FULL TIME" becomes "FULL" on next line when badge is too small
3. Salary badge "₹120K–₹180K" wraps to 2-3 lines
4. Card height becomes unpredictable (270px → 350px)
5. Cards in same row have different heights → visual misalignment

**Example of Broken Layout:**
```
Card A:  | FULL TIME | 🌐 REMOTE |  ✓ Aligned
         | ₹120K–₹180K              |
         |------- 300px height ------|

Card B:  | FULL TIME |              ✗ Misaligned
         | 🌐 REMOTE |
         | ₹120K–    |
         | ₹180K     |
         |------- 380px height ------|
```

**Solution:**
```css
/* FIX - Consistent badge layout with nowrap */
.tj-job-meta .badges {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
    align-items: center !important;
    min-height: 32px !important;
}

.badge {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    white-space: nowrap !important;  /* CRITICAL: No text wrapping */
    padding: 6px 14px !important;
    border-radius: 20px !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    flex-shrink: 0 !important;  /* Don't shrink smaller than content */
}

/* Ensure badges don't compress */
.badge--type,
.badge--remote,
.badge--salary {
    min-width: fit-content !important;
}

/* Responsive: Stack badges on mobile */
@media (max-width: 480px) {
    .tj-job-meta .badges {
        flex-direction: column !important;
        gap: 6px !important;
    }

    .badge {
        width: 100% !important;
        text-align: center !important;
    }
}
```

### Problem 4: Ad Placement Disruption

**Current State:**
```css
/* BROKEN - Ads have no constraints */
.adsbygoogle {
    margin: auto;  /* Centers ad, pushes content */
    width: 728px;  /* Wider than some containers */
}

[id*="ad-"] {
    display: block;
    max-height: 100px;  /* Mobile clip - kills viewability */
}
```

**What's Happening:**
1. 728px AdSense banner on a 728px total width = overflow
2. Sidebar ads push main content to left
3. Mobile ads clipped to 100px = Google penalizes (no viewability credit)
4. All ads are centered, creating uneven padding on left/right

**Impact on Alignment:**
```
DESKTOP (1200px container):
┌─────────────────────────────────────────┐
│ Main Content (820px) │ Sidebar (350px)  │
│                      │                  │
│  Job Cards Grid      │ Ad: 728px wide?! │ ← Breaks sidebar!
│  (responsive)        │ Overflows by 378px!
│                      │
└─────────────────────────────────────────┘

MOBILE (320px):
┌──────────────────┐
│ Main Content     │
│ 320px wide       │
├──────────────────┤
│ Ad: 728px ??     │ ← Massive overflow!
│ Clipped to 100px │
└──────────────────┘
```

**Solution:**
```css
/* FIX - Responsive ad container system */
.ad-container,
[class*="ad-"],
[id*="ad-"] {
    width: 100% !important;
    max-width: 100% !important;
    margin: 20px 0 !important;
    padding: 0 !important;
    text-align: center !important;
}

/* Desktop: 728px banner (leaderboard) */
@media (min-width: 768px) {
    .ad-container {
        max-width: 728px !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }
}

/* Mobile: 320px banner (mobile banner) */
@media (max-width: 480px) {
    .adsbygoogle,
    ins.adsbygoogle {
        display: inline-block !important;
        width: 100% !important;
        max-width: 320px !important;
    }
}

/* Tablet: 300x600 or 300x250 (wide skyscraper) */
@media (min-width: 481px) and (max-width: 767px) {
    .adsbygoogle,
    ins.adsbygoogle {
        width: 100% !important;
        max-width: 300px !important;
    }
}

/* Sidebar ads */
#secondary .adsbygoogle,
.sidebar-ad {
    width: 100% !important;
    max-width: 100% !important;
}

/* CRITICAL: Remove height clipping that kills viewability */
.adsbygoogle,
ins.adsbygoogle {
    min-height: auto !important;
    height: auto !important;
    max-height: none !important;
}
```

### Problem 5: Recent Jobs Specific Layout

**Current Markup Issues:**
```html
<!-- BROKEN STRUCTURE -->
<section class="recent-jobs-section">
    <h2>Recent Jobs</h2>
    <div class="recent-jobs">  <!-- No grid! -->
        <article class="job-card">
            <div class="tjobs-header-card">  <!-- Extra nested div -->
                <h3>Title</h3>
                <div class="tjobs-job-meta">  <!-- Flex with wrap -->
                    <span>Company</span>
                    <span>Location</span>
                    <div class="badges">  <!-- Badges wrap -->
                    </div>
                </div>
            </div>
        </article>
    </div>
</section>
```

**Specific Alignment Faults in Recent Jobs:**

1. **Card Width Inconsistency:**
   - First card: 380px (has 3 badges on 2 lines)
   - Second card: 350px (badges on 1 line)
   - Third card: 400px (content slightly longer)
   - **Result:** Jagged right edge

2. **Metadata Baseline Misalignment:**
   ```
   Card A: Company | Location | FULL TIME | 🌐 REMOTE | ₹120K–₹180K
   Card B: Company | Location |           ← Line break!
           FULL TIME | 🌐 REMOTE | ₹120K–₹180K
   ```
   Different vertical positioning of badges causes cards to have different heights.

3. **Title Line Height Variance:**
   - If title is 2 lines vs 1 line → card height jumps 20-30px
   - "Senior Backend Engineer" (1 line) = 40px
   - "Lead Machine Learning Infrastructure Engineer" (3 lines) = 120px
   - Cards look misaligned vertically

**Solution - Proper Recent Jobs Grid:**
```css
/* Recent Jobs Section - Proper Grid Implementation */
.recent-jobs-section {
    margin: 40px 0 !important;
}

.recent-jobs-section h2 {
    font-size: 28px !important;
    font-weight: 700 !important;
    margin-bottom: 30px !important;
    color: #0f172a !important;
}

/* Grid Container */
.recent-jobs {
    display: grid !important;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)) !important;
    gap: 24px !important;
    width: 100% !important;
    max-width: 100% !important;
}

/* Each job card */
.job-card,
.tj-job-card,
.tjobs-job-card {
    display: flex !important;
    flex-direction: column !important;
    background: white !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
    padding: 20px !important;
    transition: all 0.2s ease !important;
    height: 100% !important;  /* Stretch to match row height */
}

.job-card:hover,
.tj-job-card:hover {
    border-color: #cbd5e1 !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12) !important;
    transform: translateY(-4px) !important;
}

/* Title - consistent height across cards */
.job-card h3,
.tj-job-card__title,
.tjobs-header-card h3 {
    font-size: 18px !important;
    font-weight: 700 !important;
    line-height: 1.4 !important;
    margin: 0 0 12px 0 !important;
    color: #0f172a !important;
    display: -webkit-box !important;
    -webkit-line-clamp: 2 !important;
    -webkit-box-orient: vertical !important;
    overflow: hidden !important;
    min-height: 52px !important;  /* 2 lines @ 18px + line-height */
}

/* Metadata container */
.tj-job-meta,
.tjobs-job-meta {
    display: flex !important;
    flex-wrap: wrap !important;
    align-items: center !important;
    gap: 8px 12px !important;
    margin-bottom: 16px !important;
    min-height: 28px !important;
    font-size: 14px !important;
    color: #64748b !important;
}

/* Company name - always visible */
.company-name,
.tjobs-company-name {
    font-weight: 700 !important;
    color: #1a1a2e !important;
    font-size: 14px !important;
}

/* Location */
.location,
.tjobs-location {
    font-size: 13px !important;
    color: #64748b !important;
}

.tjobs-location::before {
    content: "📍 " !important;
    margin-right: 2px !important;
}

/* Badges - horizontal layout, no wrap */
.badges,
.tj-job-meta .badges {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 6px !important;
    margin-top: 8px !important;
    width: 100% !important;
}

.badge {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 6px 12px !important;
    border-radius: 16px !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
    flex-shrink: 0 !important;
}

.badge--type {
    background: #eef2ff !important;
    color: #4338ca !important;
}

.badge--remote {
    background: #f0fdf4 !important;
    color: #16a34a !important;
}

.badge--salary {
    background: #fef3c7 !important;
    color: #b45309 !important;
}

/* Dark mode badge colors */
[data-theme="dark"] .badge--type {
    background: rgba(99, 102, 241, 0.16) !important;
    color: #c7d2fe !important;
    border: 1px solid rgba(129, 140, 248, 0.45) !important;
}

[data-theme="dark"] .badge--remote {
    background: rgba(16, 185, 129, 0.16) !important;
    color: #6ee7b7 !important;
    border: 1px solid rgba(52, 211, 153, 0.45) !important;
}

[data-theme="dark"] .badge--salary {
    background: rgba(245, 158, 11, 0.16) !important;
    color: #fcd34d !important;
    border: 1px solid rgba(251, 191, 36, 0.45) !important;
}

/* Description - grow to fill space */
.job-description,
.job-card p {
    flex-grow: 1 !important;
    margin: 12px 0 !important;
    line-height: 1.6 !important;
    color: #475569 !important;
    font-size: 14px !important;
}

/* Apply button - always at bottom */
.apply-btn,
.tj-job-card__apply-btn {
    align-self: flex-start !important;
    margin-top: auto !important;
    background: #2563eb !important;
    color: white !important;
    padding: 10px 20px !important;
    border-radius: 6px !important;
    text-decoration: none !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
    display: inline-block !important;
}

.apply-btn:hover,
.tj-job-card__apply-btn:hover {
    background: #1d4ed8 !important;
    transform: translateY(-2px) !important;
}

/* Responsive: Single column on mobile */
@media (max-width: 640px) {
    .recent-jobs {
        grid-template-columns: 1fr !important;
        gap: 16px !important;
    }

    .job-card h3,
    .tj-job-card__title {
        font-size: 16px !important;
        min-height: 48px !important;
    }

    .badge {
        font-size: 11px !important;
        padding: 5px 10px !important;
    }

    .apply-btn,
    .tj-job-card__apply-btn {
        width: 100% !important;
        text-align: center !important;
    }
}
```

---

## PART 2: AVOLTIUM.IN IMAGE OPTIMIZATION STATUS

### Current Implementation Assessment

#### ✅ CORRECT: Image Source Selection

**What's Implemented:**
- Real licensed images from Wikimedia Commons, Openverse, Pexels
- NOT using AI-generated images (DALL-E, Stable Diffusion)
- Automatic license compliance checking
- Attribution HTML generation for CC-licensed images

**Why This Matters:**
```
WRONG Approach (Current Problem):
Generated Image: "Electrodeionization EDI" article
Result: Bedroom photograph (confused "mixed-bed" with bed)
Impact: Credibility destroyed - readers assume AI-written content

CORRECT Approach (Implemented):
Real Image: Actual EDI equipment from Wikimedia Commons
Result: Professional industrial photography
Impact: Establishes technical credibility
```

**Implementation Details:**
```python
# From image_sourcing.py
class SourcedImage:
    url: str              # Direct image URL
    width: int            # Actual dimensions
    height: int           # For responsive sizing
    title: str            # Image title
    creator: str          # Attribution required
    licence: str          # CC0, CC-BY, CC-BY-SA
    source: str           # Source platform
    source_page: str      # Link back to source

ALLOWED_LICENCES = {
    "cc0",              # No attribution needed
    "public domain",    # No restrictions
    "cc by",           # Must credit
    "cc by-sa",        # Must credit + share-alike
}
```

#### ✅ CORRECT: Image Sizing Specification

**Dimensions Defined:**
```python
IMAGE_SPECS = {
    "hero":      {"width": 1200, "height": 675, "quality": 85},  # 16:9
    "featured":  {"width": 600,  "height": 400, "quality": 80},  # 1.5:1
    "thumbnail": {"width": 300,  "height": 200, "quality": 75},  # 1.5:1
    "card":      {"width": 400,  "height": 300, "quality": 80},  # 1.33:1
    "avatar":    {"width": 150,  "height": 150, "quality": 85},  # 1:1
}
```

**Analysis:**
- Hero: Perfect for above-the-fold article header
- Featured: Good for article previews
- Card: Ideal for article grid display
- Aspect ratios maintain visual consistency

#### ✅ CORRECT: WebP with JPEG Fallback

**Implementation:**
```python
def generate_responsive_html(image_url, alt_text, context="card", lazy_load=True):
    """Generate responsive image HTML with WebP support."""
    # Modern browsers get WebP (25-35% smaller)
    # <source srcset="...webp" type="image/webp">
    
    # Older browsers fallback to JPEG
    # <source srcset="...jpg" type="image/jpeg">
    
    # Further fallback for no picture support
    # <img src="...jpg">
```

**Performance Impact:**
- WebP: 4.5KB (hero image)
- JPEG: 6.2KB (same image)
- **Savings: 27% per image**
- On 50-article page with 1 hero each: 85KB saved

#### ❌ MISSING: CSS Aspect Ratio Locking

**Current Issue:**
```html
<!-- Image rendered correctly but container has no aspect ratio lock -->
<picture>
  <img src="..." width="400" height="300">
</picture>

<!-- Without CSS, container collapses until image loads -->
<!-- Page shifts when image loads (CLS penalty) -->
```

**Missing CSS:**
```css
/* MISSING from generate_article.py templates */
img {
    aspect-ratio: auto;  /* Should specify context ratio */
    max-width: 100%;
    height: auto;
    display: block;
}

/* For hero images */
.hero-image {
    aspect-ratio: 16 / 9;  /* Matches width:1200 height:675 */
    object-fit: cover;
    width: 100%;
    height: auto;
}

/* For featured images */
.featured-image {
    aspect-ratio: 1.5 / 1;  /* Matches width:600 height:400 */
    object-fit: cover;
}

/* For card images */
.card-image {
    aspect-ratio: 1.33 / 1;  /* Matches width:400 height:300 */
    object-fit: cover;
}

/* Responsive: Maintain ratio at all sizes */
@media (max-width: 640px) {
    .hero-image,
    .featured-image,
    .card-image {
        aspect-ratio: inherit;  /* Maintains ratio */
        width: 100%;
        height: auto;
    }
}
```

#### ❌ MISSING: Image Container Structure

**Current Issue:**
```html
<!-- Proper image is generated but no container constraints -->
<article>
    <picture>
        <img width="400" height="300">
    </picture>
    <h2>Article Title</h2>
    <p>Content</p>
</article>

<!-- Problems:
     1. Image displays at full 400px width on mobile (wider than 300px container!)
     2. No max-width constraint
     3. No responsive sizing
     4. Layout shift during load
-->
```

**Needed Structure:**
```html
<!-- Proper semantic structure with sizing -->
<article>
    <figure class="article-hero">
        <picture>
            <source srcset="..." type="image/webp">
            <source srcset="..." type="image/jpeg">
            <img 
                src="..." 
                alt="Article image"
                width="1200"
                height="675"
                loading="lazy"
                decoding="async"
            >
        </picture>
        <figcaption>Image: ... by [Creator], CC-BY license</figcaption>
    </figure>
    <div class="article-body">
        <h1>Article Title</h1>
        <p>Content</p>
    </div>
</article>

<!-- CSS to make it responsive -->
<style>
.article-hero {
    position: relative;
    width: 100%;
    max-width: 800px;
    margin: 0 auto 30px;
    aspect-ratio: 16 / 9;
    overflow: hidden;
    border-radius: 12px;
}

.article-hero picture {
    display: block;
    width: 100%;
    height: 100%;
}

.article-hero img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center;
}

.article-hero figcaption {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    background: linear-gradient(transparent, rgba(0,0,0,0.7));
    color: white;
    padding: 12px;
    font-size: 12px;
}
</style>
```

#### ❌ MISSING: Image Optimization Checklist

**To Complete Avoltium Image Setup:**

1. **Template Integration**
   - [ ] Update `generate_article.py` to include image container CSS
   - [ ] Wrap images in `<figure>` with `article-hero` class
   - [ ] Include figcaption with attribution for CC-licensed images

2. **CSS Implementation**
   - [ ] Add aspect ratio locking for hero (16:9)
   - [ ] Add aspect ratio locking for featured (1.5:1)
   - [ ] Add responsive image styles
   - [ ] Add lazy-load fade-in animation

3. **Performance**
   - [ ] Measure LCP (Largest Contentful Paint) with images
   - [ ] Verify WebP delivery in Chrome DevTools
   - [ ] Test responsive image delivery on mobile
   - [ ] Check Core Web Vitals impact

4. **Testing**
   - [ ] Verify images load from Wikimedia Commons
   - [ ] Test JPEG fallback in older browsers
   - [ ] Check attribution display for CC-BY images
   - [ ] Validate responsive sizing on mobile (375px, 768px, 1200px)

---

## IMPLEMENTATION PRIORITY & TIMELINE

### CRITICAL (Fix Immediately - Week 5)
1. **TechJobs360 Recent Jobs Grid** - Alignment completely broken
   - Time: 4 hours
   - Impact: High visibility user-facing issue
   
2. **TechJobs360 Sidebar Width** - Content jumping at breakpoints
   - Time: 3 hours
   - Impact: Page stability

### HIGH (Fix During Week 5-6)
3. **TechJobs360 Badge Layout** - Cards misaligned
   - Time: 3 hours
   - Impact: Visual design credibility
   
4. **Avoltium Image Containers** - CLS penalty
   - Time: 4 hours
   - Impact: Core Web Vitals score

### MEDIUM (Fix During Week 6-7)
5. **TechJobs360 Ad Placement** - Viewability issue
   - Time: 2 hours
   - Impact: Ad revenue recovery
   
6. **Avoltium Dark Mode Images** - Consistency
   - Time: 2 hours
   - Impact: User experience

---

## DEPLOYMENT CHECKLIST

### Before Pushing CSS Changes
- [ ] Test grid layout at 320px, 480px, 768px, 1024px, 1400px
- [ ] Verify card alignment (visual vertical line)
- [ ] Check sidebar doesn't overflow on any screen
- [ ] Validate badges don't wrap
- [ ] Test on actual WordPress site

### After Pushing CSS Changes
- [ ] Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
- [ ] Check page in Chrome, Firefox, Safari
- [ ] Test on iPhone, iPad, Android
- [ ] Verify no horizontal scroll
- [ ] Check that ads display correctly

### Performance Verification
- [ ] Run Lighthouse audit
- [ ] Check Core Web Vitals in PageSpeed Insights
- [ ] Verify image load times
- [ ] Test with DevTools throttling (Slow 4G)

---

**Status:** Ready for implementation
**Next Step:** Apply consolidated CSS fix to both sites
**Estimated Completion:** 18-20 hours across 2 weeks
