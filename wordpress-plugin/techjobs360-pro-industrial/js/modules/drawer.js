/**
 * Slide-Over Job Intel Drawer & Split-Pane Preview
 */
const JobDrawer = {
  overlayEl: null,
  drawerEl: null,
  activeJob: null,

  init() {
    this.overlayEl = document.getElementById('tj-drawer-overlay');
    this.drawerEl = document.getElementById('tj-job-drawer');

    if (this.overlayEl) {
      this.overlayEl.addEventListener('click', () => this.close());
    }

    const closeBtn = document.getElementById('tj-drawer-close-btn');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => this.close());
    }

    // Keyboard ESC to close
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && this.isOpen()) {
        this.close();
      }
    });

    // Tab Navigation within drawer
    const tabBtns = document.querySelectorAll('.tj-tab-btn');
    tabBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        const targetTab = btn.getAttribute('data-tab');
        this.switchTab(targetTab);
      });
    });
  },

  isOpen() {
    return this.drawerEl && this.drawerEl.classList.contains('active');
  },

  open(job) {
    this.activeJob = job;
    this.populate(job);
    this.overlayEl.classList.add('active');
    this.drawerEl.classList.add('active');
    document.body.style.overflow = 'hidden';
  },

  close() {
    if (this.overlayEl) this.overlayEl.classList.remove('active');
    if (this.drawerEl) this.drawerEl.classList.remove('active');
    document.body.style.overflow = '';
  },

  switchTab(tabId) {
    document.querySelectorAll('.tj-tab-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-tab') === tabId);
    });
    document.querySelectorAll('.tj-drawer-tab-content').forEach(panel => {
      panel.classList.toggle('active', panel.id === `tab-${tabId}`);
    });
  },

  populate(job) {
    // Header
    document.getElementById('drawer-company-logo').innerText = job.companyLogo;
    document.getElementById('drawer-company-logo').style.color = job.logoColor || 'var(--brand-primary)';
    document.getElementById('drawer-job-title').innerText = job.title;
    document.getElementById('drawer-company-name').innerText = job.company;
    document.getElementById('drawer-ctc').innerText = job.ctcRange;
    document.getElementById('drawer-location').innerText = job.location;
    document.getElementById('drawer-batch').innerText = job.batch;

    // Direct Apply Link
    const applyBtn = document.getElementById('drawer-apply-btn');
    if (applyBtn) {
      applyBtn.href = job.applyUrl;
      applyBtn.target = "_blank";
    }

    // Save Button
    const saveBtn = document.getElementById('drawer-save-btn');
    if (saveBtn) {
      const isSaved = JobTracker.isSaved(job.id);
      saveBtn.innerHTML = isSaved ? '❤️ Saved' : '🤍 Save Job';
      saveBtn.onclick = () => {
        JobTracker.toggleSave(job);
        saveBtn.innerHTML = JobTracker.isSaved(job.id) ? '❤️ Saved' : '🤍 Save Job';
      };
    }

    // Tab 1: Overview
    document.getElementById('tab-overview-desc').innerText = job.description;
    const skillsWrap = document.getElementById('tab-overview-skills');
    skillsWrap.innerHTML = job.skills.map(s => `<span class="tj-tech-tag">${s}</span>`).join('');

    // Tab 2: Eligibility
    document.getElementById('tab-eligibility-degree').innerText = job.eligibility.degree;
    document.getElementById('tab-eligibility-cgpa').innerText = job.eligibility.cgpa;
    document.getElementById('tab-eligibility-batch').innerText = job.eligibility.batchesAllowed;

    // Tab 3: Compensation
    document.getElementById('tab-ctc-base').innerText = job.basePay;
    document.getElementById('tab-ctc-bonus').innerText = job.joiningBonus;
    document.getElementById('tab-ctc-stocks').innerText = job.stocks;
    document.getElementById('tab-ctc-total').innerText = job.ctcRange;

    // Tab 4: Interview Rounds
    const roundsWrap = document.getElementById('tab-rounds-list');
    roundsWrap.innerHTML = job.interviewRounds.map(r => `
      <div style="margin-bottom: 1.25rem; padding: 1rem; background: var(--bg-surface-subtle); border-radius: var(--radius-md); border: 1px solid var(--border-subtle);">
        <div style="font-weight: 700; color: var(--text-primary); margin-bottom: 0.35rem;">${r.round}</div>
        <div style="font-size: 0.88rem; color: var(--text-secondary); line-height: 1.5;">${r.details}</div>
      </div>
    `).join('');

    // Default to first tab
    this.switchTab('overview');
  }
};
