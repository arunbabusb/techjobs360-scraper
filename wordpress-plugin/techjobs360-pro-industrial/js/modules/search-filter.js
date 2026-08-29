/**
 * Real-Time Multi-Faceted Job Search & Filtering Engine with In-Feed AdSense Integration
 */
const SearchFilter = {
  currentFilters: {
    query: '',
    roleCategory: [],
    batch: [],
    workMode: [],
    minCtc: 3,
    onlyMnc: false,
    sortBy: 'newest'
  },

  feedEl: null,

  /* Escape a value for safe interpolation into HTML text/attribute context. */
  esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  },

  /* Allow only a hex code, a CSS var(), or a plain color keyword; else fall back. */
  safeColor(c) {
    if (typeof c === 'string' && /^(#[0-9a-fA-F]{3,8}|var\(--[a-zA-Z0-9-]+\)|[a-zA-Z]+)$/.test(c.trim())) {
      return c.trim();
    }
    return 'var(--brand-primary)';
  },

  findJob(id) {
    return TECH_JOBS_DATABASE.find(j => String(j.id) === String(id));
  },

  openJob(id) {
    const job = this.findJob(id);
    if (!job) return;
    // Real job posts have their own indexable page — open it directly.
    // Static/demo jobs (no url) fall back to the slide-over preview drawer.
    if (job.url) {
      window.location.assign(job.url);
      return;
    }
    if (window.JobDrawer) JobDrawer.open(job);
  },

  saveJob(id) {
    const job = this.findJob(id);
    if (job && window.JobTracker) {
      JobTracker.toggleSave(job);
      this.renderFeed();
    }
  },

  handleFeedClick(e) {
    const actionEl = e.target.closest('[data-action]');
    if (actionEl && this.feedEl.contains(actionEl)) {
      e.stopPropagation();
      const id = actionEl.getAttribute('data-job-id');
      if (actionEl.getAttribute('data-action') === 'save') {
        this.saveJob(id);
      } else {
        this.openJob(id);
      }
      return;
    }
    const card = e.target.closest('.tj-job-card');
    if (card && this.feedEl.contains(card)) {
      this.openJob(card.getAttribute('data-job-id'));
    }
  },

  handleFeedKey(e) {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    // Only act when focus is on the card shell itself; inner buttons handle their own keys.
    if (e.target.classList && e.target.classList.contains('tj-job-card')) {
      e.preventDefault();
      this.openJob(e.target.getAttribute('data-job-id'));
    }
  },

  init() {
    window.SearchFilter = this;

    // Search input
    const searchInput = document.getElementById('tj-global-search');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => {
        this.currentFilters.query = e.target.value.trim().toLowerCase();
        this.renderFeed();
      });
    }

    // Keyboard Shortcut (Cmd+K / Ctrl+K)
    document.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        searchInput?.focus();
      }
    });

    // Quick tag pills in hero
    document.querySelectorAll('.tj-quick-tags .tj-tag-pill').forEach(pill => {
      pill.addEventListener('click', () => {
        const filterType = pill.getAttribute('data-filter');
        const filterVal = pill.getAttribute('data-value');

        if (filterType === 'batch') {
          this.toggleArrayFilter('batch', filterVal);
        } else if (filterType === 'roleCategory') {
          this.toggleArrayFilter('roleCategory', filterVal);
        } else if (filterType === 'workMode') {
          this.toggleArrayFilter('workMode', filterVal);
        } else if (filterType === 'mnc') {
          this.currentFilters.onlyMnc = !this.currentFilters.onlyMnc;
          pill.classList.toggle('active', this.currentFilters.onlyMnc);
        }
        this.renderFeed();
      });
    });

    // CTC Range Slider
    const slider = document.getElementById('ctc-range-slider');
    const sliderValDisplay = document.getElementById('slider-ctc-val');
    if (slider) {
      slider.addEventListener('input', (e) => {
        this.currentFilters.minCtc = parseFloat(e.target.value);
        if (sliderValDisplay) {
          sliderValDisplay.innerText = `₹${this.currentFilters.minCtc} LPA+`;
        }
        this.renderFeed();
      });
    }

    // Role Checkboxes
    document.querySelectorAll('input[name="filter-role"]').forEach(cb => {
      cb.addEventListener('change', () => {
        this.currentFilters.roleCategory = Array.from(document.querySelectorAll('input[name="filter-role"]:checked')).map(el => el.value);
        this.renderFeed();
      });
    });

    // Batch Checkboxes
    document.querySelectorAll('input[name="filter-batch"]').forEach(cb => {
      cb.addEventListener('change', () => {
        this.currentFilters.batch = Array.from(document.querySelectorAll('input[name="filter-batch"]:checked')).map(el => el.value);
        this.renderFeed();
      });
    });

    // Work Mode Checkboxes
    document.querySelectorAll('input[name="filter-mode"]').forEach(cb => {
      cb.addEventListener('change', () => {
        this.currentFilters.workMode = Array.from(document.querySelectorAll('input[name="filter-mode"]:checked')).map(el => el.value);
        this.renderFeed();
      });
    });

    // Sort Dropdown
    const sortSelect = document.getElementById('feed-sort-select');
    if (sortSelect) {
      sortSelect.addEventListener('change', (e) => {
        this.currentFilters.sortBy = e.target.value;
        this.renderFeed();
      });
    }

    // Reset Filters
    const resetBtn = document.getElementById('filter-reset-btn');
    if (resetBtn) {
      resetBtn.addEventListener('click', () => this.resetFilters());
    }

    // Delegated, keyboard-accessible card interactions (bound once; survives re-render)
    this.feedEl = document.getElementById('tj-jobs-feed');
    if (this.feedEl) {
      this.feedEl.addEventListener('click', (e) => this.handleFeedClick(e));
      this.feedEl.addEventListener('keydown', (e) => this.handleFeedKey(e));
    }

    this.renderFeed();
  },

  toggleArrayFilter(key, val) {
    const idx = this.currentFilters[key].indexOf(val);
    if (idx > -1) {
      this.currentFilters[key].splice(idx, 1);
    } else {
      this.currentFilters[key].push(val);
    }
  },

  resetFilters() {
    this.currentFilters = {
      query: '',
      roleCategory: [],
      batch: [],
      workMode: [],
      minCtc: 3,
      onlyMnc: false,
      sortBy: 'newest'
    };

    const searchIn = document.getElementById('tj-global-search');
    if (searchIn) searchIn.value = '';

    const slider = document.getElementById('ctc-range-slider');
    if (slider) slider.value = 3;
    const sliderVal = document.getElementById('slider-ctc-val');
    if (sliderVal) sliderVal.innerText = '₹3 LPA+';

    document.querySelectorAll('.tj-filter-sidebar input[type="checkbox"]').forEach(cb => cb.checked = false);
    document.querySelectorAll('.tj-quick-tags .tj-tag-pill').forEach(p => p.classList.remove('active'));

    this.renderFeed();
  },

  getFilteredJobs() {
    return TECH_JOBS_DATABASE.filter(job => {
      // Query search
      if (this.currentFilters.query) {
        const q = this.currentFilters.query;
        const matchTitle = job.title.toLowerCase().includes(q);
        const matchCompany = job.company.toLowerCase().includes(q);
        const matchSkills = job.skills.some(s => s.toLowerCase().includes(q));
        const matchLoc = job.location.toLowerCase().includes(q);
        if (!matchTitle && !matchCompany && !matchSkills && !matchLoc) {
          return false;
        }
      }

      // Role Category
      if (this.currentFilters.roleCategory.length > 0) {
        if (!this.currentFilters.roleCategory.includes(job.roleCategory)) {
          return false;
        }
      }

      // Batch Year
      if (this.currentFilters.batch.length > 0) {
        const matchesBatch = this.currentFilters.batch.some(b => job.batchYears.includes(b));
        if (!matchesBatch) return false;
      }

      // Work Mode
      if (this.currentFilters.workMode.length > 0) {
        const matchesMode = this.currentFilters.workMode.some(m => job.workMode.toLowerCase().includes(m.toLowerCase()));
        if (!matchesMode) return false;
      }

      // CTC Slider
      if (job.ctcMax < this.currentFilters.minCtc) {
        return false;
      }

      // MNC Only
      if (this.currentFilters.onlyMnc && !job.isMncDrive) {
        return false;
      }

      return true;
    }).sort((a, b) => {
      if (this.currentFilters.sortBy === 'ctc-high') {
        return b.ctcMax - a.ctcMax;
      }
      return 0; // Default order
    });
  },

  renderFeed() {
    const listContainer = this.feedEl || document.getElementById('tj-jobs-feed');
    const countDisplay = document.getElementById('feed-count-display');
    if (!listContainer) return;

    const filtered = this.getFilteredJobs();

    if (countDisplay) {
      countDisplay.innerHTML = `Showing <span>${filtered.length}</span> Verified Opportunities`;
    }

    if (filtered.length === 0) {
      listContainer.innerHTML = `
        <div style="text-align: center; padding: 4rem 1.5rem; background: var(--bg-surface); border: 1px dashed var(--border-strong); border-radius: var(--radius-lg);">
          <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🔍</div>
          <h3 style="margin-bottom: 0.5rem;">No Matching Tech Openings Found</h3>
          <p style="margin-bottom: 1.5rem;">Try adjusting your CTC range, batch filters, or search terms.</p>
          <button class="tj-search-btn" onclick="SearchFilter.resetFilters()">Reset All Filters</button>
        </div>
      `;
      return;
    }

    let html = '';
    filtered.forEach((job, index) => {
      const isSaved = JobTracker.isSaved(job.id);
      const skills = Array.isArray(job.skills) ? job.skills : [];
      const jobId = this.esc(job.id);

      html += `
        <div class="tj-job-card ${job.featured ? 'featured' : ''}" data-job-id="${jobId}" role="button" tabindex="0" aria-label="View details for ${this.esc(job.title)} at ${this.esc(job.company)}">
          <div class="tj-card-top">
            <div class="tj-company-info">
              <div class="tj-company-logo" style="color: ${this.safeColor(job.logoColor)};">
                ${this.esc(job.companyLogo)}
              </div>
              <div class="tj-job-title-group">
                <h3 class="tj-job-title">${this.esc(job.title)}</h3>
                <div class="tj-company-name">
                  <span>${this.esc(job.company)}</span>
                  ${job.verified ? '<span class="verified-icon" title="Direct Verified MNC / Startup Opening">✓</span>' : ''}
                </div>
              </div>
            </div>

            <div class="tj-card-actions">
              <button type="button" class="tj-bookmark-btn ${isSaved ? 'bookmarked' : ''}" data-action="save" data-job-id="${jobId}" title="${isSaved ? 'Saved' : 'Save Job'}" aria-label="${isSaved ? 'Remove from saved jobs' : 'Save job'}">
                ${isSaved ? '❤️' : '🤍'}
              </button>
            </div>
          </div>

          <div class="tj-meta-pills">
            <span class="tj-pill tj-pill-ctc">💰 ${this.esc(job.ctcRange)}</span>
            <span class="tj-pill tj-pill-batch">🎓 ${this.esc(job.batch)}</span>
            <span class="tj-pill tj-pill-loc">📍 ${this.esc(job.location)} (${this.esc(job.workMode)})</span>
            ${job.isMncDrive ? `<span class="tj-pill tj-pill-drive">⚡ ${this.esc(job.driveName)}</span>` : ''}
          </div>

          <div class="tj-tech-stack">
            ${skills.slice(0, 5).map(s => `<span class="tj-tech-tag">${this.esc(s)}</span>`).join('')}
            ${skills.length > 5 ? `<span class="tj-tech-tag">+${skills.length - 5} more</span>` : ''}
          </div>

          <div class="tj-card-bottom">
            <span>⏰ Posted ${this.esc(job.postedDate)} • Direct Official Gateway</span>
            <button type="button" class="tj-card-apply-btn" data-action="open" data-job-id="${jobId}">View &amp; Apply →</button>
          </div>
        </div>
      `;

      // High-Converting In-Feed Google AdSense Slot (Every 3rd job card)
      if ((index + 1) % 3 === 0 && (index + 1) !== filtered.length) {
        html += `
          <div class="tj-ad-card" style="background: #FFFFFF; border: 1px dashed var(--border-strong); border-radius: var(--radius-lg); padding: 1rem; text-align: center; margin: 0.5rem 0;">
            <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem;">Sponsored Career Partner</div>
            <div class="tj-adsense-slot" style="min-height: 90px; display: flex; align-items: center; justify-content: center; background: #F8FAFC; border-radius: var(--radius-sm);">
              <!-- Google AdSense In-Feed Responsive Unit -->
              <ins class="adsbygoogle"
                   style="display:block"
                   data-ad-format="fluid"
                   data-ad-layout-key="-fb+5w+4e-db+86"
                   data-ad-client="ca-pub-8459363476525914"
                   data-ad-slot="1234567890"></ins>
            </div>
          </div>
        `;
      }
    });

    listContainer.innerHTML = html;

    // Push AdSense units and reveal only those that actually fill (see tjInitAds).
    try {
      if (typeof window.tjInitAds === 'function') {
        window.tjInitAds(listContainer);
      } else if (window.adsbygoogle && window.adsbygoogle.push) {
        document.querySelectorAll('.adsbygoogle:not([data-adsbygoogle-status])').forEach(() => {
          (adsbygoogle = window.adsbygoogle || []).push({});
        });
      }
    } catch (e) {}
  }
};
