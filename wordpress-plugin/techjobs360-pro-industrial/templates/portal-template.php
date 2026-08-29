<?php
/**
 * TechJobs360 Portal Template with AdSense
 */
?>
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
  <title><?php echo esc_html(wp_get_document_title()); ?></title>

  <?php
  $tj_meta_desc = 'Discover verified tech jobs, 2026 MNC off-campus drives, an in-hand salary & tax calculator, and a free ATS resume builder — 100% free for candidates, direct official application links only.';
  $tj_canonical = tj_pro_is_portal() && (is_front_page() || is_home()) ? home_url('/') : get_permalink();
  $tj_site_name = get_bloginfo('name');
  if (!tj_pro_seo_plugin_active()) :
  ?>
  <meta name="description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <link rel="canonical" href="<?php echo esc_url($tj_canonical); ?>">

  <!-- Open Graph -->
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="<?php echo esc_attr($tj_site_name); ?>">
  <meta property="og:title" content="<?php echo esc_attr(wp_get_document_title()); ?>">
  <meta property="og:description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <meta property="og:url" content="<?php echo esc_url($tj_canonical); ?>">

  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="<?php echo esc_attr(wp_get_document_title()); ?>">
  <meta name="twitter:description" content="<?php echo esc_attr($tj_meta_desc); ?>">
  <?php endif; ?>

  <!-- Google AdSense -->
  <?php 
  $ad_client = get_option('tjads_pub_id', 'ca-pub-8459363476525914');
  if ($ad_client) : ?>
    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=<?php echo esc_attr($ad_client); ?>" crossorigin="anonymous"></script>
  <?php endif; ?>

  <?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>

  <!-- Top Sticky Navigation Header -->
  <header class="tj-header" role="banner">
    <div class="tj-container">
      <div class="tj-header-inner">
        <!-- Brand Logo -->
        <a href="<?php echo home_url('/'); ?>" class="tj-logo-group" data-view-target="jobs" aria-label="TechJobs360 Home">
          <div class="tj-logo-icon" aria-hidden="true">360</div>
          <div class="tj-logo-text">TechJobs<span>360</span></div>
        </a>

        <!-- Desktop Navigation Links -->
        <nav role="navigation" aria-label="Primary Navigation">
          <ul class="tj-nav-links">
            <li><button class="tj-nav-btn active" data-view-target="jobs">💼 Verified Jobs</button></li>
            <li><button class="tj-nav-btn" data-view-target="mnc">🏢 2026 MNC Drives</button></li>
            <li><button class="tj-nav-btn" data-view-target="calculator">💰 Salary & Tax Calc</button></li>
            <li><button class="tj-nav-btn" data-view-target="resume">📄 ATS Resume Builder</button></li>
          </ul>
        </nav>

        <!-- Header Actions -->
        <div class="tj-header-actions">
          <button class="saved-pill-btn" data-view-target="saved" title="View Saved Jobs" aria-label="Saved Jobs">
            <span>❤️</span>
            <span class="saved-count-badge">0</span>
          </button>
        </div>
      </div>
    </div>
  </header>

  <!-- =========================================================================
       VIEW 1: TECH JOBS FEED (Default)
       ========================================================================= -->
  <main id="view-jobs-feed" role="main">
    <!-- Hero Section -->
    <section class="tj-hero" aria-labelledby="main-heading">
      <div class="tj-container">
        <div class="tj-hero-badge">
          <span class="pulse-dot"></span>
          <span>FY 2026–27 Verified Tech Hiring Active</span>
        </div>
        <h1 id="main-heading" class="tj-hero-title">Discover High-Impact <span>Tech Careers & MNC Drives</span></h1>
        <p class="tj-hero-sub">Direct official gateways for Software Engineering, Cloud & AI opportunities across Tier-1 MNCs, High-Growth Startups & Remote Global Tech.</p>

        <!-- Omni Search Box -->
        <div class="tj-search-wrapper">
          <div class="tj-search-box" role="search">
            <span class="tj-search-icon" aria-hidden="true">🔍</span>
            <input type="text" id="tj-global-search" class="tj-search-input" placeholder="Search role, company, skill (e.g. Google, SDE, React)..." aria-label="Search tech jobs" />
            <div class="tj-search-shortcut" aria-hidden="true">
              <span>⌘</span><span>K</span>
            </div>
            <button class="tj-search-btn" aria-label="Submit Search">Search</button>
          </div>
        </div>

        <!-- Horizontal Swipeable Quick Filter Tags -->
        <div class="tj-quick-tags" aria-label="Quick Category Filters">
          <button class="tj-tag-pill" data-filter="batch" data-value="2026">🎓 2026 Batch Drives</button>
          <button class="tj-tag-pill" data-filter="batch" data-value="2025">🚀 2025 Batch</button>
          <button class="tj-tag-pill" data-filter="mnc" data-value="true">🏢 Top MNCs (Google/AWS/TCS)</button>
          <button class="tj-tag-pill" data-filter="workMode" data-value="remote">🌍 Remote / Global</button>
          <button class="tj-tag-pill" data-filter="roleCategory" data-value="genai">🤖 AI & LLMs</button>
        </div>

        <!-- Live Statistics Strip -->
        <div class="tj-stats-strip">
          <div class="tj-stat-item">
            <div class="tj-stat-val">2,450+</div>
            <div class="tj-stat-lbl">Verified Tech Jobs</div>
          </div>
          <div class="tj-stat-item">
            <div class="tj-stat-val">48+</div>
            <div class="tj-stat-lbl">Active 2026 Drives</div>
          </div>
          <div class="tj-stat-item">
            <div class="tj-stat-val">₹18.4L</div>
            <div class="tj-stat-lbl">Average CTC</div>
          </div>
          <div class="tj-stat-item">
            <div class="tj-stat-val">100% Free</div>
            <div class="tj-stat-lbl">Official Gateways</div>
          </div>
        </div>
        <p class="tj-stats-note" style="font-size: 0.72rem; color: var(--text-muted); margin-top: 0.6rem; text-align: center;">Figures are indicative platform highlights, not live counts.</p>
      </div>
    </section>

    <!-- Main Content & Filters Grid -->
    <div class="tj-container">
      <div class="tj-main-grid">
        
        <!-- Mobile Filter Sheet Backdrop -->
        <div class="tj-drawer-overlay" id="tj-filter-backdrop"></div>

        <!-- Sidebar Filter Pane / Mobile Bottom Sheet -->
        <aside class="tj-filter-sidebar" id="tj-filter-sidebar" aria-label="Filter Job Listings">
          <div class="tj-filter-header">
            <div class="tj-filter-title"><span>⚡</span> Filter Jobs</div>
            <div style="display: flex; gap: 0.75rem; align-items: center;">
              <button class="tj-reset-btn" id="filter-reset-btn">Clear All</button>
              <button class="tj-drawer-close" id="mobile-filter-close-btn" style="width: 30px; height: 30px; font-size: 0.9rem;" aria-label="Close filters">✕</button>
            </div>
          </div>

          <!-- Role Categories -->
          <div class="tj-filter-group">
            <label class="tj-filter-label">Domain / Role</label>
            <div class="tj-checkbox-list">
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-role" value="software-engineering" />
                  <span>Software Engineering</span>
                </span>
                <span class="tj-count-badge">840</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-role" value="cloud-devops" />
                  <span>Cloud & DevOps</span>
                </span>
                <span class="tj-count-badge">310</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-role" value="genai" />
                  <span>GenAI & LLMs</span>
                </span>
                <span class="tj-count-badge">195</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-role" value="backend-development" />
                  <span>Backend Development</span>
                </span>
                <span class="tj-count-badge">420</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-role" value="data-engineering" />
                  <span>Data Engineering</span>
                </span>
                <span class="tj-count-badge">260</span>
              </label>
            </div>
          </div>

          <!-- Batch Year -->
          <div class="tj-filter-group">
            <label class="tj-filter-label">Graduating Batch</label>
            <div class="tj-checkbox-list">
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-batch" value="2026" />
                  <span>2026 Batch (Freshers)</span>
                </span>
                <span class="tj-count-badge">620</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-batch" value="2025" />
                  <span>2025 Batch</span>
                </span>
                <span class="tj-count-badge">890</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-batch" value="2024" />
                  <span>2024 Batch</span>
                </span>
                <span class="tj-count-badge">540</span>
              </label>
              <label class="tj-checkbox-item">
                <span class="tj-check-label">
                  <input type="checkbox" name="filter-batch" value="Experienced" />
                  <span>Experienced (1-5+ Yrs)</span>
                </span>
                <span class="tj-count-badge">400</span>
              </label>
            </div>
          </div>

          <!-- CTC Range Slider -->
          <div class="tj-filter-group">
            <label class="tj-filter-label">Minimum Package (CTC)</label>
            <div class="tj-slider-wrap">
              <div class="tj-slider-val">
                <span>Minimum</span>
                <span id="slider-ctc-val">₹3 LPA+</span>
              </div>
              <input type="range" id="ctc-range-slider" class="tj-range-slider" min="3" max="50" step="1" value="3" aria-label="Filter by minimum CTC package" />
            </div>
          </div>

          <!-- Google AdSense Sidebar Display Unit -->
          <div class="tj-ad-wrap" style="margin-top: 1.5rem; padding: 0.75rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-md); text-align: center;">
            <div style="font-size: 0.7rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; margin-bottom: 0.35rem;">Sponsored</div>
            <!-- Google AdSense 300x250 Responsive Slot -->
            <ins class="adsbygoogle"
                 style="display:block"
                 data-ad-client="<?php echo esc_attr(get_option('tjads_pub_id', 'ca-pub-8459363476525914')); ?>"
                 data-ad-slot="<?php echo esc_attr(get_option('tjads_slot_display', '9876543210')); ?>"
                 data-ad-format="auto"
                 data-full-width-responsive="true"></ins>
          </div>

          <!-- Mobile Apply Button -->
          <button id="mobile-filter-apply-btn" class="tj-search-btn" style="width: 100%; margin-top: 1rem; padding: 0.75rem;">Apply Filters</button>
        </aside>

        <!-- Job Feed Area -->
        <section aria-labelledby="feed-count-display">
          <!-- Mobile Filter Bar Button -->
          <div class="tj-mobile-filter-bar" style="display: none;">
            <button class="tj-mobile-filter-btn" id="mobile-filter-trigger">
              <span>⚡</span>
              <span>Filter & Sort Jobs</span>
            </button>
          </div>

          <div class="tj-feed-header">
            <div class="tj-feed-count" id="feed-count-display">Showing <span>6</span> Verified Opportunities</div>
            <select class="tj-sort-select" id="feed-sort-select" aria-label="Sort jobs">
              <option value="newest">Latest Openings</option>
              <option value="ctc-high">Highest CTC First</option>
            </select>
          </div>

          <!-- Feed Container with In-Feed AdSense -->
          <div class="tj-jobs-list" id="tj-jobs-feed">
            <!-- Dynamically populated by search-filter.js -->
          </div>

          <!-- SEO & FAQ Section -->
          <article style="margin-top: 3rem; padding: 1.5rem; background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm);">
            <h2 style="font-size: 1.35rem; margin-bottom: 1rem;">Frequently Asked Questions (Tech Careers & 2026 Batch)</h2>
            
            <div style="display: flex; flex-direction: column; gap: 1rem;">
              <details style="padding: 0.85rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);" open>
                <summary style="font-weight: 700; cursor: pointer; color: var(--text-primary); font-size: 0.95rem;">When are TCS NQT 2026 registrations starting?</summary>
                <p style="margin-top: 0.4rem; font-size: 0.88rem; line-height: 1.5;">TCS National Qualifier Test (NQT) for the 2026 batch is actively ongoing. Candidates can qualify for Ninja (₹3.36 LPA), Digital (₹7.0 LPA), and Prime (₹11.5 LPA) through the cognitive foundation and advanced coding sections.</p>
              </details>

              <details style="padding: 0.85rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
                <summary style="font-weight: 700; cursor: pointer; color: var(--text-primary); font-size: 0.95rem;">How does FY 2026–27 New Tax Regime affect in-hand salary?</summary>
                <p style="margin-top: 0.4rem; font-size: 0.88rem; line-height: 1.5;">Under Section 115BAC, salaried tech professionals receive a flat ₹75,000 Standard Deduction. Combined with the Section 87A rebate, annual taxable earnings up to ₹7,00,000 are 100% tax-free.</p>
              </details>
            </div>
          </article>
        </section>
      </div>
    </div>
  </main>

  <!-- =========================================================================
       VIEW 2: MNC OFF-CAMPUS 2026 HUB
       ========================================================================= -->
  <section id="view-mnc-hub" style="display: none; padding: 2rem 0;">
    <div class="tj-container" id="mnc-hub-container"></div>
  </section>

  <!-- =========================================================================
       VIEW 3: FY 2026-27 SALARY CALCULATOR
       ========================================================================= -->
  <section id="view-salary-calc" style="display: none; padding: 2rem 0;">
    <div class="tj-container" id="salary-calc-container"></div>
  </section>

  <!-- =========================================================================
       VIEW 4: ATS RESUME BUILDER
       ========================================================================= -->
  <section id="view-resume-builder" style="display: none; padding: 2rem 0;">
    <div class="tj-container" id="resume-builder-container"></div>
  </section>

  <!-- =========================================================================
       VIEW 5: SAVED JOBS APPLICATION TRACKER
       ========================================================================= -->
  <section id="view-saved-jobs" style="display: none; padding: 2rem 0;">
    <div class="tj-container" id="saved-jobs-container"></div>
  </section>

  <!-- =========================================================================
       SLIDE-OVER JOB INTEL DRAWER
       ========================================================================= -->
  <div class="tj-drawer-overlay" id="tj-drawer-overlay"></div>
  <aside class="tj-drawer" id="tj-job-drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-job-title">
    <div class="tj-drawer-header">
      <div style="display: flex; gap: 0.75rem; align-items: center;">
        <div class="tj-company-logo" id="drawer-company-logo">G</div>
        <div>
          <h3 id="drawer-job-title" style="font-size: 1.15rem;">Software Engineer</h3>
          <div style="font-size: 0.85rem; color: var(--text-secondary);" id="drawer-company-name">Google India</div>
        </div>
      </div>
      <button class="tj-drawer-close" id="tj-drawer-close-btn" aria-label="Close details">✕</button>
    </div>

    <!-- Quick Meta Info -->
    <div style="padding: 0.75rem 1rem; background: var(--bg-surface-subtle); display: flex; gap: 0.5rem; flex-wrap: wrap; border-bottom: 1px solid var(--border-subtle);">
      <span class="tj-pill tj-pill-ctc" id="drawer-ctc">₹24L – ₹36L PA</span>
      <span class="tj-pill tj-pill-loc" id="drawer-location">Bengaluru</span>
      <span class="tj-pill tj-pill-batch" id="drawer-batch">2026 Batch</span>
    </div>

    <!-- Tabs Navigation -->
    <nav class="tj-drawer-nav" role="tablist">
      <button class="tj-tab-btn active" data-tab="overview" role="tab">Overview & Scope</button>
      <button class="tj-tab-btn" data-tab="eligibility" role="tab">Eligibility</button>
      <button class="tj-tab-btn" data-tab="compensation" role="tab">Compensation Split</button>
      <button class="tj-tab-btn" data-tab="rounds" role="tab">Interview Pattern</button>
    </nav>

    <!-- Drawer Content Body -->
    <div class="tj-drawer-body">
      <!-- Tab 1: Overview -->
      <div class="tj-drawer-tab-content active" id="tab-overview" role="tabpanel">
        <h4 style="margin-bottom: 0.5rem;">Role Summary</h4>
        <p id="tab-overview-desc" style="line-height: 1.6; margin-bottom: 1.25rem; font-size: 0.92rem;"></p>
        
        <h4 style="margin-bottom: 0.5rem;">Core Tech Stack & Skills</h4>
        <div class="tj-tech-stack" id="tab-overview-skills"></div>
      </div>

      <!-- Tab 2: Eligibility -->
      <div class="tj-drawer-tab-content" id="tab-eligibility" role="tabpanel">
        <h4 style="margin-bottom: 0.75rem;">Candidate Requirements</h4>
        <div style="display: flex; flex-direction: column; gap: 0.75rem;">
          <div style="padding: 0.85rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
            <div style="font-weight: 700; color: var(--text-primary); margin-bottom: 0.2rem; font-size: 0.88rem;">Eligible Degrees & Branches</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary);" id="tab-eligibility-degree"></div>
          </div>
          <div style="padding: 0.85rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
            <div style="font-weight: 700; color: var(--text-primary); margin-bottom: 0.2rem; font-size: 0.88rem;">Minimum CGPA / Percentage</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary);" id="tab-eligibility-cgpa"></div>
          </div>
          <div style="padding: 0.85rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
            <div style="font-weight: 700; color: var(--text-primary); margin-bottom: 0.2rem; font-size: 0.88rem;">Graduation Batches</div>
            <div style="font-size: 0.85rem; color: var(--text-secondary);" id="tab-eligibility-batch"></div>
          </div>
        </div>
      </div>

      <!-- Tab 3: Compensation Split -->
      <div class="tj-drawer-tab-content" id="tab-compensation" role="tabpanel">
        <h4 style="margin-bottom: 0.75rem;">Package Component Breakdown</h4>
        <table class="tj-breakdown-table" style="background: var(--bg-surface-subtle); padding: 0.75rem; border-radius: var(--radius-md);">
          <tbody>
            <tr>
              <td>Fixed Base Salary</td>
              <td id="tab-ctc-base"></td>
            </tr>
            <tr>
              <td>Joining / Relocation Bonus</td>
              <td id="tab-ctc-bonus"></td>
            </tr>
            <tr>
              <td>Stock Units (RSUs / ESOPs)</td>
              <td id="tab-ctc-stocks"></td>
            </tr>
            <tr style="font-weight: 800; color: var(--brand-primary);">
              <td>Total First Year CTC</td>
              <td id="tab-ctc-total"></td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Tab 4: Interview Rounds -->
      <div class="tj-drawer-tab-content" id="tab-rounds" role="tabpanel">
        <h4 style="margin-bottom: 0.75rem;">Hiring Stages & Test Pattern</h4>
        <div id="tab-rounds-list"></div>
      </div>

      <!-- AdSense Inside Drawer -->
      <div class="tj-ad-wrap" style="margin-top: 1.5rem; padding: 0.75rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-md); text-align: center;">
        <div style="font-size: 0.7rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; margin-bottom: 0.35rem;">Sponsored Ad</div>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="<?php echo esc_attr(get_option('tjads_pub_id', 'ca-pub-8459363476525914')); ?>"
             data-ad-slot="<?php echo esc_attr(get_option('tjads_slot_article', '5555555555')); ?>"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
      </div>
    </div>

    <!-- Drawer Sticky Footer -->
    <div class="tj-drawer-footer">
      <button class="tj-nav-btn" id="drawer-save-btn" style="background: var(--bg-surface-subtle); border: 1px solid var(--border-subtle);">🤍 Save</button>
      <a href="#" id="drawer-apply-btn" class="tj-apply-official-btn">Apply on Official Portal ↗</a>
    </div>
  </aside>

  <!-- Footer -->
  <footer style="margin-top: 3rem; background: var(--bg-surface); border-top: 1px solid var(--border-subtle); padding: 2.5rem 0 2rem 0;" role="contentinfo">
    <div class="tj-container">
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; margin-bottom: 2rem;">
        <div>
          <div class="tj-logo-group" style="margin-bottom: 0.5rem;">
            <div class="tj-logo-icon">360</div>
            <div class="tj-logo-text">TechJobs<span>360</span></div>
          </div>
          <p style="font-size: 0.85rem; color: var(--text-secondary); line-height: 1.5;">Direct verified tech hiring drives, statutory tax breakdowns, and ATS CV optimization.</p>
        </div>

        <div>
          <h4 style="font-size: 0.95rem; margin-bottom: 0.5rem;">MNC Hiring Tracks</h4>
          <ul style="list-style: none; display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.85rem;">
            <li><a href="#" data-view-target="mnc">TCS NQT 2026 Registration</a></li>
            <li><a href="#" data-view-target="mnc">Google India L3 / L4 Drives</a></li>
            <li><a href="#" data-view-target="mnc">Amazon AWS Cloud Support</a></li>
            <li><a href="#" data-view-target="mnc">Infosys DSE & Specialist</a></li>
          </ul>
        </div>

        <div>
          <h4 style="font-size: 0.95rem; margin-bottom: 0.5rem;">Career Tools</h4>
          <ul style="list-style: none; display: flex; flex-direction: column; gap: 0.35rem; font-size: 0.85rem;">
            <li><a href="#" data-view-target="calculator">In-Hand Salary Calculator</a></li>
            <li><a href="#" data-view-target="resume">Single-Column ATS Resume Builder</a></li>
          </ul>
        </div>

        <div>
          <h4 style="font-size: 0.95rem; margin-bottom: 0.5rem;">E-E-A-T Guarantee</h4>
          <p style="font-size: 0.8rem; color: var(--text-muted); line-height: 1.4; margin-bottom: 0.35rem;"><strong>Zero-Fee Guarantee:</strong> We never charge candidates.</p>
          <p style="font-size: 0.8rem; color: var(--text-muted); line-height: 1.4;"><strong>Fact-Checked:</strong> Direct corporate portal links only.</p>
        </div>
      </div>

      <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; padding-top: 1.25rem; border-top: 1px solid var(--border-subtle); font-size: 0.8rem; color: var(--text-muted);">
        <div>© 2026 TechJobs360.com</div>
        <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
          <a href="<?php echo esc_url(tj_pro_page_url('editorial-policy')); ?>">Editorial Policy</a>
          <a href="<?php echo esc_url(tj_pro_page_url('privacy-policy')); ?>">Privacy Policy</a>
          <a href="<?php echo esc_url(tj_pro_page_url('terms-of-service')); ?>">Terms of Service</a>
          <a href="<?php echo esc_url(home_url('/sitemap.xml')); ?>">XML Sitemap</a>
        </div>
      </div>
    </div>
  </footer>

  <!-- Mobile Bottom Sticky Navigation Bar -->
  <nav class="tj-bottom-nav" aria-label="Mobile Bottom Navigation">
    <button class="tj-bottom-nav-item active" data-view-target="jobs">
      <span class="icon">💼</span>
      <span>Jobs</span>
    </button>
    <button class="tj-bottom-nav-item" data-view-target="mnc">
      <span class="icon">🏢</span>
      <span>MNC</span>
    </button>
    <button class="tj-bottom-nav-item" data-view-target="calculator">
      <span class="icon">💰</span>
      <span>Salary</span>
    </button>
    <button class="tj-bottom-nav-item" data-view-target="resume">
      <span class="icon">📄</span>
      <span>Resume</span>
    </button>
    <button class="tj-bottom-nav-item" data-view-target="saved">
      <span class="icon">❤️</span>
      <span>Saved</span>
    </button>
  </nav>

  <?php wp_footer(); ?>
</body>
</html>
