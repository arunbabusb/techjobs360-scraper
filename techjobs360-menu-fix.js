/**
 * TechJobs360 — Menu & Navigation Fix
 *
 * Fixes:
 *  1. Mobile hamburger menu (open/close slide panel)
 *  2. Dropdown sub-menus on touch/click (not hover-only)
 *  3. Close mobile menu on outside click / Escape key
 *  4. Fix broken "Internships" menu link → correct category
 *  5. Keyboard navigation for dropdowns (accessibility)
 *
 * Deploy: WordPress Admin → Appearance → Theme File Editor → functions.php
 * Add:  wp_enqueue_script('tj-menu-fix', get_template_directory_uri() . '/js/techjobs360-menu-fix.js', [], '1.0', true);
 * OR:   Use a plugin like "Insert Headers and Footers" and paste the <script> tag.
 */

(function () {
  'use strict';

  /* ─────────────────────────────────────────────────────────────────────────
     1. WAIT FOR DOM
  ───────────────────────────────────────────────────────────────────────── */
  document.addEventListener('DOMContentLoaded', init);

  function init() {
    fixBrokenLinks();
    buildMobileMenu();
    fixDropdownsForTouch();
    trapFocusInMobileMenu();
  }

  /* ─────────────────────────────────────────────────────────────────────────
     2. FIX BROKEN LINKS
     "Internships" was pointing to cybersecurity category — fix it.
  ───────────────────────────────────────────────────────────────────────── */
  function fixBrokenLinks() {
    // PHP (tj_fix_internship_menu_link) already corrects this server-side.
    // This JS runs only as a fallback for static-cached pages where PHP output
    // may have been frozen before the fix was deployed.
    var needsFix = document.querySelector('a[href*="job_listing_category=cybersecurity"]');
    var alreadyFixed = document.querySelector('a[data-tj-fixed="internship-category"]');
    if (!needsFix || alreadyFixed) return; // server-side fix already applied

    var links = document.querySelectorAll('a[href*="job_listing_category=cybersecurity"]');
    links.forEach(function (link) {
      var text = (link.textContent || '').trim().toLowerCase();
      if (text === 'internships') {
        link.href = link.href.replace(
          'job_listing_category=cybersecurity',
          'job_listing_category=internships'
        );
        link.setAttribute('data-tj-fixed', 'internship-category');
      }
    });
  }

  /* ─────────────────────────────────────────────────────────────────────────
     3. MOBILE MENU — build slide-in panel from existing nav
  ───────────────────────────────────────────────────────────────────────── */
  function buildMobileMenu() {
    // Only build mobile drawer at viewports where CSS styles it (max-width: 768px).
    // Above that breakpoint the cloned nav has no styles and would render unstyled.
    // Use matchMedia + listener so it activates on resize/rotation too.
    var mq = window.matchMedia('(max-width: 768px)');
    if (!mq.matches) {
      mq.addEventListener
        ? mq.addEventListener('change', function onChange(e) {
            if (e.matches) {
              mq.removeEventListener('change', onChange);
              buildMobileMenu();
            }
          })
        : mq.addListener(function onChange(e) {
            if (e.matches) buildMobileMenu();
          });
      return;
    }

    // Don't rebuild if already constructed
    if (document.getElementById('tj-mobile-nav')) return;

    var header = document.querySelector('.site-header, .main-header-bar, header.site-header');
    if (!header) return;

    // Find the existing primary nav to clone
    var sourceNav = document.querySelector(
      '.main-navigation, nav#site-navigation, .ast-builder-menu-1, .primary-menu'
    );

    // ── Create backdrop ──
    var backdrop = document.createElement('div');
    backdrop.id = 'tj-mobile-backdrop';
    document.body.appendChild(backdrop);

    // ── Create slide panel ──
    var panel = document.createElement('nav');
    panel.id = 'tj-mobile-nav';
    panel.setAttribute('aria-label', 'Mobile Navigation');
    panel.setAttribute('role', 'navigation');

    // Close button
    var closeBtn = document.createElement('button');
    closeBtn.id = 'tj-mobile-close';
    closeBtn.setAttribute('aria-label', 'Close navigation menu');
    closeBtn.innerHTML = '&#x2715;'; // ✕
    panel.appendChild(closeBtn);

    // Clone nav content
    if (sourceNav) {
      var cloned = sourceNav.cloneNode(true);
      cloned.removeAttribute('id');
      cloned.style.cssText = '';
      // Add sub-menu toggles inside mobile panel
      addSubMenuToggles(cloned);
      panel.appendChild(cloned);
    } else {
      // Fallback: build from anchor tags in header
      var ul = buildFallbackMenu();
      panel.appendChild(ul);
    }

    document.body.appendChild(panel);

    // ── Hamburger trigger ──
    // Use one shared selector for both discovery AND wiring (avoids aria-only controls being inert)
    var triggerSelector =
      '.menu-toggle, .ast-mobile-menu-buttons button, button.menu-toggle, ' +
      '[aria-label*="Menu"], [aria-label*="menu"], #tj-mobile-menu-trigger';

    var trigger = document.querySelector(triggerSelector);

    if (!trigger) {
      // Create fallback button — no inline display:none so CSS media query controls visibility
      trigger = document.createElement('button');
      trigger.id = 'tj-mobile-menu-trigger';
      trigger.className = 'menu-toggle'; // CSS already shows .menu-toggle on mobile
      trigger.setAttribute('aria-label', 'Open navigation menu');
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-controls', 'tj-mobile-nav');
      trigger.innerHTML = '<span>&#9776;</span>'; // ☰
      var headerInner = header.querySelector('.ast-main-header-wrap, .main-header-bar-wrap, .site-branding') || header;
      headerInner.appendChild(trigger);
    }

    // ── Event listeners ──
    function openMenu() {
      panel.classList.add('open');
      backdrop.classList.add('open');
      document.body.style.overflow = 'hidden';
      if (trigger) trigger.setAttribute('aria-expanded', 'true');
      var firstLink = panel.querySelector('a');
      if (firstLink) setTimeout(function () { firstLink.focus(); }, 50);
    }

    function closeMenu() {
      panel.classList.remove('open');
      backdrop.classList.remove('open');
      document.body.style.overflow = '';
      if (trigger) trigger.setAttribute('aria-expanded', 'false');
      if (trigger) trigger.focus();
    }

    // Wire ALL matching triggers with the same selector used for discovery
    document.querySelectorAll(triggerSelector).forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        if (panel.classList.contains('open')) {
          closeMenu();
        } else {
          openMenu();
        }
      });
    });

    closeBtn.addEventListener('click', closeMenu);
    backdrop.addEventListener('click', closeMenu);

    // Escape key closes menu
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && panel.classList.contains('open')) {
        closeMenu();
      }
    });

    // Clean up ALL open state on navigation (bfcache restore safety)
    window.addEventListener('pagehide', function () {
      panel.classList.remove('open');
      backdrop.classList.remove('open');
      document.body.style.overflow = '';
      if (trigger) trigger.setAttribute('aria-expanded', 'false');
    });
  }

  /* Add ▾ toggles for sub-menus in mobile panel */
  function addSubMenuToggles(nav) {
    var parents = nav.querySelectorAll('.menu-item-has-children, li:has(> ul)');
    parents.forEach(function (li) {
      var link = li.querySelector('a');
      var sub = li.querySelector('ul, .sub-menu');
      if (!link || !sub) return;

      sub.style.display = 'none';

      var toggle = document.createElement('button');
      toggle.className = 'tj-sub-toggle';
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'Expand submenu');
      toggle.innerHTML = '&#9662;'; // ▾

      link.parentNode.insertBefore(toggle, link.nextSibling);

      toggle.addEventListener('click', function (e) {
        e.stopPropagation();
        var isOpen = li.classList.contains('dropdown-open');
        if (isOpen) {
          li.classList.remove('dropdown-open');
          sub.style.display = 'none';
          toggle.setAttribute('aria-expanded', 'false');
        } else {
          li.classList.add('dropdown-open');
          sub.style.display = 'block';
          toggle.setAttribute('aria-expanded', 'true');
        }
      });
    });
  }

  /* Fallback minimal menu if nav element not found */
  function buildFallbackMenu() {
    var ul = document.createElement('ul');
    var links = [
      { label: 'Home', href: '/' },
      { label: 'Browse Jobs', href: '/jobs/' },
      { label: 'Post a Job', href: '/post-a-job/' },
    ];
    links.forEach(function (item) {
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.href = item.href;
      a.textContent = item.label;
      li.appendChild(a);
      ul.appendChild(li);
    });
    return ul;
  }

  /* ─────────────────────────────────────────────────────────────────────────
     4. DESKTOP DROPDOWNS — add click/touch support on top of CSS hover
     Needed for tablets and touch laptops where hover doesn't fire properly
  ───────────────────────────────────────────────────────────────────────── */
  function fixDropdownsForTouch() {
    var parents = document.querySelectorAll(
      '.main-navigation .menu-item-has-children, ul.main-header-menu .menu-item-has-children, .primary-menu .menu-item-has-children'
    );

    parents.forEach(function (li) {
      var link = li.querySelector(':scope > a');
      if (!link) return;

      link.addEventListener('click', function (e) {
        var href = link.getAttribute('href') || '';
        var isPlaceholder = href === '' || href === '#' || href.indexOf('javascript:') === 0;
        var isTouch = window.matchMedia('(hover: none)').matches;
        var isOpen = li.classList.contains('dropdown-open');

        // Placeholder links: always toggle dropdown (no real URL to follow)
        // Real-URL links on touch: first tap reveals dropdown, second tap follows link
        if (isPlaceholder || (isTouch && !isOpen)) {
          e.preventDefault();
          parents.forEach(function (other) {
            other.classList.remove('dropdown-open');
          });
          if (!isOpen) {
            li.classList.add('dropdown-open');
          }
        }
      });
    });

    // Close desktop dropdown when clicking outside
    document.addEventListener('click', function (e) {
      if (!e.target.closest('.menu-item-has-children')) {
        parents.forEach(function (li) {
          li.classList.remove('dropdown-open');
        });
      }
    });

    // Keyboard: open dropdown on Enter/Space, close on Escape
    parents.forEach(function (li) {
      var link = li.querySelector(':scope > a');
      if (!link) return;

      link.addEventListener('keydown', function (e) {
        var isPlaceholder = (
          link.getAttribute('href') === '#' ||
          link.getAttribute('href') === '' ||
          (link.getAttribute('href') || '').indexOf('javascript:') === 0 ||
          link.getAttribute('role') === 'button'
        );
        // Space always toggles dropdown; Enter only toggles for placeholder links
        if (e.key === ' ' || e.key === 'Spacebar' || (e.key === 'Enter' && isPlaceholder)) {
          var sub = li.querySelector('.sub-menu, ul');
          if (sub) {
            e.preventDefault();
            var isOpen = li.classList.contains('dropdown-open');
            li.classList.toggle('dropdown-open', !isOpen);
          }
        }
        if (e.key === 'Escape') {
          li.classList.remove('dropdown-open');
          link.focus();
        }
      });
    });
  }

  /* ─────────────────────────────────────────────────────────────────────────
     5. FOCUS TRAP inside mobile menu (accessibility — WCAG 2.1)
  ───────────────────────────────────────────────────────────────────────── */
  function trapFocusInMobileMenu() {
    var panel = document.getElementById('tj-mobile-nav');
    if (!panel) return;

    panel.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var focusable = panel.querySelectorAll(
        'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
      );
      if (!focusable.length) return;

      var first = focusable[0];
      var last = focusable[focusable.length - 1];

      if (e.shiftKey) {
        if (document.activeElement === first) {
          e.preventDefault();
          last.focus();
        }
      } else {
        if (document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });
  }

})();
