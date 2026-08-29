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
    const listContainer = document.getElementById('tj-jobs-feed');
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
      
      html += `
        <div class="tj-job-card ${job.featured ? 'featured' : ''}" onclick="JobDrawer.open(TECH_JOBS_DATABASE.find(j => j.id === '${job.id}'))">
          <div class="tj-card-top">
            <div class="tj-company-info">
              <div class="tj-company-logo" style="color: ${job.logoColor || 'var(--brand-primary)'};">
                ${job.companyLogo}
              </div>
              <div class="tj-job-title-group">
                <h3 class="tj-job-title">${job.title}</h3>
                <div class="tj-company-name">
                  <span>${job.company}</span>
                  ${job.verified ? '<span class="verified-icon" title="Direct Verified MNC / Startup Opening">✓</span>' : ''}
                </div>
              </div>
            </div>

            <div class="tj-card-actions" onclick="event.stopPropagation()">
              <button class="tj-bookmark-btn ${isSaved ? 'bookmarked' : ''}" title="${isSaved ? 'Saved' : 'Save Job'}" onclick="JobTracker.toggleSave(TECH_JOBS_DATABASE.find(j => j.id === '${job.id}'))">
                ${isSaved ? '❤️' : '🤍'}
              </button>
            </div>
          </div>

          <div class="tj-meta-pills">
            <span class="tj-pill tj-pill-ctc">💰 ${job.ctcRange}</span>
            <span class="tj-pill tj-pill-batch">🎓 ${job.batch}</span>
            <span class="tj-pill tj-pill-loc">📍 ${job.location} (${job.workMode})</span>
            ${job.isMncDrive ? `<span class="tj-pill tj-pill-drive">⚡ ${job.driveName}</span>` : ''}
          </div>

          <div class="tj-tech-stack">
            ${job.skills.slice(0, 5).map(s => `<span class="tj-tech-tag">${s}</span>`).join('')}
            ${job.skills.length > 5 ? `<span class="tj-tech-tag">+${job.skills.length - 5} more</span>` : ''}
          </div>

          <div class="tj-card-bottom" onclick="event.stopPropagation()">
            <span>⏰ Posted ${job.postedDate} • Direct Official Gateway</span>
            <button class="tj-card-apply-btn" onclick="JobDrawer.open(TECH_JOBS_DATABASE.find(j => j.id === '${job.id}'))">View & Apply →</button>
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

    // Push AdSense ads if adsbygoogle script is loaded
    try {
      if (window.adsbygoogle && window.adsbygoogle.push) {
        document.querySelectorAll('.adsbygoogle:not([data-adsbygoogle-status])').forEach(() => {
          (adsbygoogle = window.adsbygoogle || []).push({});
        });
      }
    } catch (e) {}
  }
};
