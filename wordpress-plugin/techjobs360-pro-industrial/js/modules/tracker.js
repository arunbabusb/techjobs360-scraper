/**
 * Client-Side Saved Jobs & Application Status Tracker
 */
const JobTracker = {
  STORAGE_KEY: 'techjobs360_saved_jobs',

  getSavedJobs() {
    try {
      return JSON.parse(localStorage.getItem(this.STORAGE_KEY)) || [];
    } catch {
      return [];
    }
  },

  isSaved(jobId) {
    const saved = this.getSavedJobs();
    return saved.some(j => j.id === jobId);
  },

  toggleSave(job) {
    let saved = this.getSavedJobs();
    const exists = saved.some(j => j.id === job.id);

    if (exists) {
      saved = saved.filter(j => j.id !== job.id);
      this.showToast(`Removed "${job.company}" from saved jobs`);
    } else {
      saved.unshift({
        ...job,
        savedAt: new Date().toISOString(),
        status: 'Saved' // Saved, Applied, Interviewing, Offered
      });
      this.showToast(`Saved "${job.title}" at ${job.company}`);
    }

    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(saved));
    this.updateCounter();

    // Re-render feed if present
    if (window.SearchFilter) {
      window.SearchFilter.renderFeed();
    }
  },

  updateCounter() {
    const count = this.getSavedJobs().length;
    const badges = document.querySelectorAll('.saved-count-badge');
    badges.forEach(b => {
      b.innerText = count;
    });
  },

  showToast(message) {
    let container = document.querySelector('.tj-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.className = 'tj-toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'tj-toast';
    toast.innerHTML = `<span>✨</span> <div>${message}</div>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(20px)';
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }
};
