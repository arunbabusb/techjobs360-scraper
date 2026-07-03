/* TechJobs360 Job Board Pro — front-end behaviours.
   No frameworks, no build step. Everything is progressive enhancement:
   with JS off the site still works (cards link, forms submit).
   State (theme, saved jobs, recently viewed) lives in localStorage. */
(function () {
	'use strict';

	var store = {
		get: function (key, fallback) {
			try {
				var raw = localStorage.getItem(key);
				return raw ? JSON.parse(raw) : fallback;
			} catch (e) {
				return fallback;
			}
		},
		set: function (key, value) {
			try {
				localStorage.setItem(key, JSON.stringify(value));
			} catch (e) { /* private mode */ }
		}
	};

	/* ── Dark mode ─────────────────────────────────────────── */
	var THEME_KEY = 'tj360-theme';

	function applyTheme(theme) {
		document.documentElement.setAttribute('data-tj-theme', theme);
	}

	function initTheme() {
		var saved = store.get(THEME_KEY, null);
		if (!saved) {
			saved = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
		}
		applyTheme(saved);
	}
	initTheme();

	document.addEventListener('click', function (e) {
		var toggle = e.target.closest('[data-tj-dark-toggle]');
		if (!toggle) return;
		var next = document.documentElement.getAttribute('data-tj-theme') === 'dark' ? 'light' : 'dark';
		applyTheme(next);
		store.set(THEME_KEY, next);
	});

	/* ── Saved jobs (bookmarks) ────────────────────────────── */
	var SAVED_KEY = 'tj360-saved';

	function savedJobs() {
		return store.get(SAVED_KEY, []);
	}

	function isSaved(id) {
		return savedJobs().some(function (j) { return j.id === id; });
	}

	function paintSaveButtons(scope) {
		(scope || document).querySelectorAll('[data-tj-save]').forEach(function (btn) {
			var on = isSaved(parseInt(btn.getAttribute('data-tj-save'), 10));
			btn.classList.toggle('is-saved', on);
			btn.setAttribute('aria-pressed', on ? 'true' : 'false');
		});
	}

	document.addEventListener('click', function (e) {
		var btn = e.target.closest('[data-tj-save]');
		if (!btn) return;
		e.preventDefault();
		var id = parseInt(btn.getAttribute('data-tj-save'), 10);
		var jobs = savedJobs();
		if (isSaved(id)) {
			jobs = jobs.filter(function (j) { return j.id !== id; });
		} else {
			jobs.unshift({
				id: id,
				title: btn.getAttribute('data-title') || '',
				url: btn.getAttribute('data-url') || '',
				company: btn.getAttribute('data-company') || '',
				at: Date.now()
			});
			jobs = jobs.slice(0, 100);
		}
		store.set(SAVED_KEY, jobs);
		paintSaveButtons();
		renderSavedPage();
	});

	function miniCard(job, removable) {
		var el = document.createElement('div');
		el.className = 'tj360-mini-card';
		var link = document.createElement('a');
		link.href = job.url;
		link.textContent = job.title;
		var small = document.createElement('small');
		small.textContent = job.company || '';
		link.appendChild(small);
		el.appendChild(link);
		if (removable) {
			var rm = document.createElement('button');
			rm.type = 'button';
			rm.setAttribute('aria-label', 'Remove');
			rm.textContent = '×';
			rm.addEventListener('click', function () {
				store.set(SAVED_KEY, savedJobs().filter(function (j) { return j.id !== job.id; }));
				paintSaveButtons();
				renderSavedPage();
			});
			el.appendChild(rm);
		}
		return el;
	}

	function renderSavedPage() {
		var page = document.querySelector('[data-tj-saved-page]');
		if (!page) return;
		var jobs = savedJobs();
		var empty = page.querySelector('.tj360-saved-empty');
		page.querySelectorAll('.tj360-mini-card').forEach(function (n) { n.remove(); });
		if (empty) empty.hidden = jobs.length > 0;
		jobs.forEach(function (job) {
			page.appendChild(miniCard(job, true));
		});
	}

	/* ── Recently viewed ───────────────────────────────────── */
	var RECENT_KEY = 'tj360-recent';

	function trackView() {
		var payload = document.getElementById('tj360-view-payload');
		if (!payload) return;
		try {
			var job = JSON.parse(payload.textContent);
			var recent = store.get(RECENT_KEY, []).filter(function (j) { return j.id !== job.id; });
			recent.unshift(job);
			store.set(RECENT_KEY, recent.slice(0, 8));
		} catch (e) { /* noop */ }
	}

	function renderRecent() {
		var box = document.querySelector('[data-tj-recent]');
		if (!box) return;
		var recent = store.get(RECENT_KEY, []);
		if (!recent.length) return;
		var list = box.querySelector('.tj360-recent__list');
		recent.forEach(function (job) {
			list.appendChild(miniCard(job, false));
		});
		box.hidden = false;
	}

	/* ── Copy link ─────────────────────────────────────────── */
	document.addEventListener('click', function (e) {
		var btn = e.target.closest('[data-tj-copy]');
		if (!btn) return;
		var url = btn.getAttribute('data-tj-copy');
		var done = function () {
			var old = btn.textContent;
			btn.textContent = '✓ Copied';
			setTimeout(function () { btn.textContent = old; }, 1600);
		};
		if (navigator.share && window.matchMedia('(max-width: 768px)').matches) {
			navigator.share({ url: url }).catch(function () { /* dismissed */ });
			return;
		}
		if (navigator.clipboard) {
			navigator.clipboard.writeText(url).then(done);
		}
	});

	/* ── Boot ──────────────────────────────────────────────── */
	function boot() {
		trackView();
		paintSaveButtons();
		renderSavedPage();
		renderRecent();
	}
	if (document.readyState === 'loading') {
		document.addEventListener('DOMContentLoaded', boot);
	} else {
		boot();
	}
})();
