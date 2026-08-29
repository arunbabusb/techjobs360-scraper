/**
 * TechJobs360 - Main App Orchestrator & Mobile Sheet Handler (Enhanced Mobile UX)
 */

// AdSense identifiers. The plugin overwrites this via wp_add_inline_script with the
// real values from WP options (tjads_pub_id / tjads_slot_*), so changing a slot in
// WordPress updates every ad slot the app renders — no need to edit this file.
// These defaults only apply if that injection is missing.
window.TJ_ADS = window.TJ_ADS || {
  client: 'ca-pub-8459363476525914',
  displaySlot: '9876543210',
  articleSlot: '5555555555',
  feedSlot: '1234567890'
};

// Map of MNC drive id -> real published page URL, injected by the plugin when a drive
// has been published as a WordPress post. Empty until those posts exist.
window.TJ_DRIVE_URLS = window.TJ_DRIVE_URLS || {};

document.addEventListener('DOMContentLoaded', () => {
  // Ensure Light Mode is permanently active
  document.documentElement.setAttribute('data-theme', 'light');

  // Initialize Core Engines
  JobDrawer.init();
  JobTracker.updateCounter();
  SearchFilter.init();

  // Navigation View Switching
  const views = {
    jobs: document.getElementById('view-jobs-feed'),
    mnc: document.getElementById('view-mnc-hub'),
    calculator: document.getElementById('view-salary-calc'),
    resume: document.getElementById('view-resume-builder'),
    saved: document.getElementById('view-saved-jobs')
  };

  const switchView = (targetView) => {
    // Auto-close mobile filter sheet if open
    closeMobileFilter();

    // Update active nav buttons across header and mobile bottom bar
    document.querySelectorAll('[data-view-target]').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-view-target') === targetView);
    });

    // Hide all view sections
    Object.values(views).forEach(v => {
      if (v) v.style.display = 'none';
    });

    // Show target view
    if (views[targetView]) {
      views[targetView].style.display = 'block';
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    // Lazy render specific modules
    if (targetView === 'calculator') {
      SalaryCalculator.renderUI('salary-calc-container');
    } else if (targetView === 'resume') {
      ResumeBuilder.renderUI('resume-builder-container');
    } else if (targetView === 'mnc') {
      renderMncDrivesHub();
    } else if (targetView === 'saved') {
      renderSavedJobsTracker();
    }
  };

  // Bind click & touch listeners to all nav items
  document.querySelectorAll('[data-view-target]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const target = btn.getAttribute('data-view-target');
      if (target) switchView(target);
    });
  });

  // Deep-link support (e.g. /#mnc, /#calculator) so a link from a job page's nav
  // lands on the right tab instead of always opening the default Jobs view.
  const initialHash = window.location.hash.replace('#', '');
  if (initialHash && views[initialHash]) {
    switchView(initialHash);
  }

  // Mobile Filter Bottom Sheet Controls
  const mobileFilterBtn = document.getElementById('mobile-filter-trigger');
  const sidebar = document.getElementById('tj-filter-sidebar');
  const filterBackdrop = document.getElementById('tj-filter-backdrop');
  const mobileCloseBtn = document.getElementById('mobile-filter-close-btn');
  const mobileApplyBtn = document.getElementById('mobile-filter-apply-btn');

  function openMobileFilter() {
    if (sidebar) sidebar.classList.add('mobile-open');
    if (filterBackdrop) filterBackdrop.classList.add('active');
    document.body.style.overflow = 'hidden';
  }

  function closeMobileFilter() {
    if (sidebar) sidebar.classList.remove('mobile-open');
    if (filterBackdrop) filterBackdrop.classList.remove('active');
    document.body.style.overflow = '';
  }

  if (mobileFilterBtn) {
    mobileFilterBtn.addEventListener('click', openMobileFilter);
  }

  if (filterBackdrop) {
    filterBackdrop.addEventListener('click', closeMobileFilter);
  }

  if (mobileCloseBtn) {
    mobileCloseBtn.addEventListener('click', closeMobileFilter);
  }

  if (mobileApplyBtn) {
    mobileApplyBtn.addEventListener('click', () => {
      closeMobileFilter();
      // Smooth scroll down to the filtered results
      const feed = document.getElementById('tj-jobs-feed');
      if (feed) {
        feed.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  }

  // Adapt an MNC drive record into the job-shaped object JobDrawer.populate() expects,
  // so a drive card can open the same slide-over detail view as a regular job card.
  function driveToJobObject(drive) {
    return {
      id: drive.id,
      title: `${drive.company} — ${drive.badge}`,
      company: drive.company,
      companyLogo: drive.company.charAt(0),
      logoColor: 'var(--brand-primary)',
      ctcRange: drive.cadres.map(c => c.ctc).join(' • '),
      location: 'India (Multiple Locations)',
      batch: drive.badge,
      applyUrl: drive.directLink,
      description: `${drive.status}. Hiring cadres: ${drive.cadres.map(c => `${c.name} (${c.role}) — ${c.ctc}`).join('; ')}.`,
      skills: [],
      eligibility: {
        degree: drive.eligibility,
        cgpa: '',
        batchesAllowed: ''
      },
      interviewRounds: drive.testPattern.map(p => ({
        round: `${p.section} (${p.duration})`,
        details: p.topics
      }))
    };
  }
  window.driveToJobObject = driveToJobObject;

  // Render MNC Drives View
  function renderMncDrivesHub() {
    const container = document.getElementById('mnc-hub-container');
    if (!container) return;

    container.innerHTML = `
      <div style="margin-bottom: 1.5rem; text-align: center;">
        <h2 style="font-size: 1.75rem; margin-bottom: 0.4rem;">🏢 2026 Batch MNC Off-Campus Master Hub</h2>
        <p style="font-size: 0.92rem;">Comprehensive syllabi, package breakdowns, and official direct application portals for major IT & Product MNCs.</p>
      </div>

      <!-- Leaderboard ad above the drive grid -->
      <div class="tj-ad-wrap" style="margin-bottom: 1.5rem; padding: 0.75rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-md); text-align: center;">
        <div style="font-size: 0.7rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; margin-bottom: 0.35rem;">Sponsored</div>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="${TJ_ADS.client}"
             data-ad-slot="${TJ_ADS.displaySlot}"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
      </div>

      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.25rem;">
        ${MNC_DRIVES_DATABASE.map((drive, index) => `
          <div class="tj-job-card" data-drive-id="${drive.id}" role="button" tabindex="0" aria-label="View details for ${drive.company} ${drive.badge}">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem;">
              <div>
                <h3 style="font-size: 1.2rem; margin-bottom: 0.2rem;">${drive.company}</h3>
                <span class="tj-pill tj-pill-drive">${drive.badge}</span>
              </div>
              <span class="tj-pill tj-pill-ctc">${drive.status}</span>
            </div>

            <div style="margin-bottom: 0.85rem;">
              <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.35rem;">Hiring Cadres & Packages:</div>
              ${drive.cadres.map(c => `
                <div style="display: flex; justify-content: space-between; font-size: 0.85rem; padding: 0.2rem 0; border-bottom: 1px dashed var(--border-subtle);">
                  <span style="font-weight: 600;">${c.name}</span>
                  <span style="font-family: var(--font-mono); color: var(--brand-primary); font-weight: 700;">${c.ctc}</span>
                </div>
              `).join('')}
            </div>

            <div style="margin-bottom: 0.85rem;">
              <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.35rem;">Test Format & Syllabus:</div>
              ${drive.testPattern.map(p => `
                <div style="font-size: 0.82rem; color: var(--text-secondary); margin-bottom: 0.25rem; line-height: 1.4;">
                  <strong>${p.section} (${p.duration}):</strong> ${p.topics}
                </div>
              `).join('')}
            </div>

            <div style="font-size: 0.82rem; color: var(--text-muted); margin-bottom: 1rem;">
              <strong>Eligibility:</strong> ${drive.eligibility}
            </div>

            <a href="${drive.directLink}" target="_blank" onclick="event.stopPropagation()" class="tj-card-apply-btn" style="display: block; text-align: center; text-decoration: none;">
              Open Official Registration Portal ↗
            </a>
          </div>
          ${(index + 1) % 2 === 0 && (index + 1) !== MNC_DRIVES_DATABASE.length ? `
          <div class="tj-ad-wrap" style="padding: 1rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-lg); text-align: center;">
            <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem;">Sponsored Career Partner</div>
            <ins class="adsbygoogle"
                 style="display:block"
                 data-ad-format="fluid"
                 data-ad-layout-key="-fb+5w+4e-db+86"
                 data-ad-client="${TJ_ADS.client}"
                 data-ad-slot="${TJ_ADS.feedSlot}"></ins>
          </div>
          ` : ''}
        `).join('')}
      </div>

      <!-- Closing ad below the drive grid -->
      <div class="tj-ad-wrap" style="margin-top: 1.5rem; padding: 0.75rem; background: #F8FAFC; border: 1px dashed var(--border-strong); border-radius: var(--radius-md); text-align: center;">
        <div style="font-size: 0.7rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; margin-bottom: 0.35rem;">Sponsored</div>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="${TJ_ADS.client}"
             data-ad-slot="${TJ_ADS.articleSlot}"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
      </div>
    `;

    if (window.adsbygoogle && window.adsbygoogle.push) {
      try {
        container.querySelectorAll('.adsbygoogle:not([data-adsbygoogle-status])').forEach(() => {
          (adsbygoogle = window.adsbygoogle || []).push({});
        });
      } catch (e) {}
    }

    // Prefer a real published drive page (its own indexable URL, full write-up and
    // apply button) when one exists; fall back to the detail drawer otherwise.
    const openDriveCard = (card) => {
      const driveId = card.getAttribute('data-drive-id');
      const realUrl = window.TJ_DRIVE_URLS && window.TJ_DRIVE_URLS[driveId];
      if (realUrl) {
        window.location.assign(realUrl);
        return;
      }
      const drive = MNC_DRIVES_DATABASE.find(d => d.id === driveId);
      if (drive && window.JobDrawer) JobDrawer.open(driveToJobObject(drive));
    };
    container.querySelectorAll('[data-drive-id]').forEach(card => {
      card.addEventListener('click', () => openDriveCard(card));
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openDriveCard(card);
        }
      });
    });
  }

  // Render Saved Jobs & Pipeline Tracker
  function renderSavedJobsTracker() {
    const container = document.getElementById('saved-jobs-container');
    if (!container) return;

    const saved = JobTracker.getSavedJobs();
    if (saved.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 3rem 1.25rem; background: var(--bg-surface); border: 1px dashed var(--border-strong); border-radius: var(--radius-lg);">
          <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📌</div>
          <h3 style="margin-bottom: 0.4rem;">No Saved Jobs Yet</h3>
          <p style="margin-bottom: 1.25rem; font-size: 0.9rem;">Click the heart icon on any job card to bookmark it and track your application progress.</p>
          <button class="tj-search-btn" data-view-target="jobs" onclick="document.querySelector('[data-view-target=jobs]').click()">Explore Tech Jobs</button>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div style="margin-bottom: 1.5rem;">
        <h2 style="font-size: 1.6rem; margin-bottom: 0.35rem;">🎯 Your Saved Jobs & Pipeline</h2>
        <p style="font-size: 0.9rem;">Track your saved opportunities and application statuses.</p>
      </div>

      <div class="tj-jobs-list">
        ${saved.map(job => `
          <div class="tj-job-card">
            <div class="tj-card-top">
              <div class="tj-company-info">
                <div class="tj-company-logo" style="color: ${job.logoColor || 'var(--brand-primary)'};">${job.companyLogo}</div>
                <div>
                  <h3 class="tj-job-title">${job.title}</h3>
                  <div class="tj-company-name">${job.company}</div>
                </div>
              </div>
              <button class="tj-bookmark-btn bookmarked" onclick="JobTracker.toggleSave(TECH_JOBS_DATABASE.find(j => j.id === '${job.id}')); renderSavedJobsTracker();">❤️</button>
            </div>

            <div class="tj-meta-pills">
              <span class="tj-pill tj-pill-ctc">💰 ${job.ctcRange}</span>
              <span class="tj-pill tj-pill-loc">📍 ${job.location}</span>
              <span class="tj-pill tj-pill-batch">🎓 ${job.batch}</span>
            </div>

            <div class="tj-card-bottom">
              <span style="font-weight: 700; color: var(--brand-primary); font-size: 0.85rem;">Status: Saved</span>
              <div style="display: flex; gap: 0.5rem; width: 100%;">
                <button class="tj-nav-btn" style="flex: 1; justify-content: center; background: var(--bg-surface-subtle); border: 1px solid var(--border-subtle);" onclick="JobDrawer.open(TECH_JOBS_DATABASE.find(j => j.id === '${job.id}'))">Details</button>
                <a href="${job.applyUrl}" target="_blank" class="tj-card-apply-btn" style="flex: 1; text-align: center; text-decoration: none;">Apply ↗</a>
              </div>
            </div>
          </div>
        `).join('')}
      </div>
    `;
  }
});
