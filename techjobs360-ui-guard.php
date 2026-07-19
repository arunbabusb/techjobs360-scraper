<?php
/**
 * Plugin Name: TechJobs360 UI Guard
 * Description: Keeps AdSense "Ad Intents" auto-formats out of functional UI (hero, stats, company box, breadcrumbs, counters) via Google's documented google-anno-skip opt-out; hides auto-injected "Discover more" blocks that land ABOVE the page's h1; fixes the "› ›" double breadcrumb separator; noindexes the saved-jobs / job-alerts utility pages; supplies meta descriptions for About/Contact; adds the missing footer nav (About · Contact · Privacy).
 * Version: 1.0.2
 * Author: TechJobs360
 *
 * Context (2026-07-18 live audit): AdSense Ad Intents was injecting link
 * chips INSIDE the company-name box on job pages ("TECEZE[Job Listings]"),
 * inside the hero subtitle and the "26,708+ Active jobs" stats line, and
 * placing a "Discover more" list unit above the hero — on mobile it filled
 * the entire first viewport with unrelated topics ("Civil Engineering",
 * "Labor & Employment Law"). google-anno-skip is Google's own per-section
 * exclusion mechanism (https://support.google.com/adsense/answer/13829157),
 * so this reduces the format's coverage rather than hiding served ads.
 */

if (!defined('ABSPATH')) { exit; }

/* ── 1+2. Ad-intents section guard + top-of-page unit removal + breadcrumb fix (JS) ── */
add_action('wp_footer', function () {
    ?>
<script id="tj360-ui-guard">
(function () {
  /* Sections where ad-intent links/chips must never be injected. Google's
     script honours the google-anno-skip class on the containing element. */
  var SKIP = ['.tjobs-header-card', '.tjobs-company-name', '.tjobs-badges',
    '.tjobs-skills', '.rank-math-breadcrumb', '[class*="breadcrumb"]',
    '[class*="hero"]', '[class*="banner"]', '[class*="stats"]',
    '[class*="results-count"]', '[class*="jobs-found"]', '[class*="count"]',
    '.job_listing-meta', 'nav', 'header', 'h1'];
  function addSkip() {
    try {
      document.querySelectorAll(SKIP.join(',')).forEach(function (el) {
        el.classList.add('google-anno-skip');
      });
    } catch (e) {}
  }

  /* Auto-placed "Discover more" (ad intents / related search) units that land
     BEFORE the page h1 push the actual content below the fold on mobile.
     Hide any pre-h1 sibling that is (or wraps) such a unit. */
  function isIntentUnit(el) {
    /* STRICT match on ad-intents / related-search units only ("Discover
       more" lists, served from syndicatedsearch.goog or marked with
       Google's own google-anno-* classes). v1.0.0 also matched elements
       merely CONTAINING a [class*="google-anno"] descendant with empty
       innerText — but our own google-anno-skip marker contains that
       substring, and hidden-by-default UI (the mobile menu drawer, sticky
       header clones) reports empty innerText, so the guard was hiding the
       site's own navigation. Never match the skip marker, and never match
       on empty text. */
    if (!el || el.nodeType !== 1) return false;
    if (/(^|\s)(google-anno(?!-skip)|google-aiuf|goog-rtopics)/.test(el.className || '')) return true;
    /* Live DOM (2026-07-19): the auto-placed "Discover more" list renders as
       div.google-auto-placed > ins.adsbygoogle > ... > div.google-aiuf with
       div.goog-rtopics inside — native DOM, no iframe. Match those markers
       (plus syndicatedsearch iframes) but ALWAYS require the literal
       "Discover more" heading, so nothing else can ever qualify. */
    if (el.querySelector && el.querySelector(
        'iframe[src*="syndicatedsearch"], .google-aiuf, .goog-rtopics, [class*="google-anno"]:not(.google-anno-skip)')) {
      return /^Discover more/i.test((el.innerText || '').trim());
    }
    return false;
  }
  function hideTopUnits() {
    var h1 = document.querySelector('h1');
    if (!h1) return;
    /* Walk up from the h1; at each level, check the siblings that precede it. */
    var node = h1;
    for (var depth = 0; depth < 6 && node && node.parentElement; depth++) {
      var sib = node.previousElementSibling;
      while (sib) {
        if (isIntentUnit(sib)) { sib.style.setProperty('display', 'none', 'important'); }
        sib = sib.previousElementSibling;
      }
      node = node.parentElement;
    }
  }

  /* "Home › DevOps & SRE › › Title" — collapse doubled breadcrumb separators
     left behind by an empty crumb. */
  function fixBreadcrumbs() {
    document.querySelectorAll('.rank-math-breadcrumb, [class*="breadcrumb"]').forEach(function (bc) {
      var w = document.createTreeWalker(bc, NodeFilter.SHOW_TEXT), n, prevSep = false;
      var nodes = [];
      while ((n = w.nextNode())) nodes.push(n);
      nodes.forEach(function (tn) {
        var txt = tn.nodeValue;
        if (!txt) return;
        if (/^\s*[››>»\/]\s*$/.test(txt)) {
          if (prevSep) { tn.nodeValue = ''; } else { prevSep = true; }
        } else if (txt.trim() !== '') {
          prevSep = false;
        }
        /* also collapse doubled separators inside one text node */
        if (/[››>»]\s*[››>»]/.test(tn.nodeValue)) {
          tn.nodeValue = tn.nodeValue.replace(/([››>»])(\s*[››>»])+/g, '$1');
        }
      });
    });
  }

  function run() { addSkip(); hideTopUnits(); fixBreadcrumbs(); }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else { run(); }
  /* Ad scripts inject late (and after the first user interaction under
     LiteSpeed delayed-JS), so sweep again for a short while. */
  var sweeps = 0, iv = setInterval(function () {
    run();
    if (++sweeps >= 8) clearInterval(iv);
  }, 2000);
})();
</script>
    <?php
}, 99);

/* CSS belt-and-braces: if Google's script races the skip-class sweep and has
   already injected intent links into a guarded section, hide them. Hiding
   ad-intents links (an opt-out-able overlay format) is the same outcome as
   google-anno-skip, not ad hiding. */
add_action('wp_head', function () {
    ?>
<style id="tj360-ui-guard-css">
/* :not(.google-anno-skip) is REQUIRED on every selector: our own opt-out
   marker class contains the "google-anno" substring, so without it these
   rules hide the very elements the guard marks — v1.0.0 did exactly that
   and blanked the site's nav, mobile menu drawer, hero h1 and stats. */
.tjobs-header-card [class*="google-anno"]:not(.google-anno-skip),
.tjobs-company-name [class*="google-anno"]:not(.google-anno-skip),
.tjobs-badges [class*="google-anno"]:not(.google-anno-skip),
[class*="hero"] [class*="google-anno"]:not(.google-anno-skip),
[class*="stats"] [class*="google-anno"]:not(.google-anno-skip),
[class*="breadcrumb"] [class*="google-anno"]:not(.google-anno-skip),
[class*="results-count"] [class*="google-anno"]:not(.google-anno-skip),
[class*="jobs-found"] [class*="google-anno"]:not(.google-anno-skip),
h1 [class*="google-anno"]:not(.google-anno-skip),
h2 [class*="google-anno"]:not(.google-anno-skip),
nav [class*="google-anno"]:not(.google-anno-skip) {
  display: none !important;
}
.rank-math-breadcrumb .separator + .separator { display: none; }
/* Footer nav strip (markup added in wp_footer below) */
.tj360-footer-links { text-align:center; padding:14px 10px; background:inherit;
  font-size:14px; }
.tj360-footer-links a { margin:0 12px; text-decoration:none; }
</style>
    <?php
});

/* ── 3. Utility pages: noindex (they're per-visitor localStorage views) ── */
add_filter('wp_robots', function ($robots) {
    if (function_exists('is_page') && is_page(array('saved-jobs', 'job-alerts'))) {
        $robots['noindex'] = true;
        $robots['follow']  = true;
        unset($robots['index']);
    }
    return $robots;
}, 20);

/* ── 4. Meta descriptions for pages Rank Math has none for ── */
add_filter('rank_math/frontend/description', function ($description) {
    if (!empty($description) || !function_exists('is_page')) {
        return $description;
    }
    $map = array(
        'about'      => 'What TechJobs360 is: a tech job aggregator listing 25,000+ live software, data, AI, DevOps and cloud roles from public job APIs, updated four times a day.',
        'contact'    => 'How to reach the TechJobs360 team about listings, removals, partnerships or feedback.',
        'saved-jobs' => 'Your saved jobs on TechJobs360 — stored privately in your browser.',
        'job-alerts' => 'Set up job alerts on TechJobs360 and get matching tech roles as they arrive.',
    );
    foreach ($map as $slug => $desc) {
        if (is_page($slug)) {
            return $desc;
        }
    }
    return $description;
});

/* ── 5. Footer nav: the theme footer only prints the copyright line, so the
       required trust pages (About / Contact / Privacy) were unreachable. ── */
add_action('wp_footer', function () {
    $links = array(
        '/jobs/'           => 'Browse Jobs',
        '/about/'          => 'About',
        '/contact/'        => 'Contact',
        '/privacy-policy/' => 'Privacy Policy',
    );
    echo '<div class="tj360-footer-links">';
    foreach ($links as $path => $label) {
        echo '<a href="' . esc_url(home_url($path)) . '">' . esc_html($label) . '</a>';
    }
    echo '</div>';
}, 5);

/* One-shot LiteSpeed purge so the v1.0.1 guard fix reaches cached pages now
   (the v1.0.0 bug hid the nav/mobile-menu/hero on every cached page).
   Versioned flag — bump it whenever a guard change must go out instantly. */
add_action('init', function () {
    if (get_option('tj360_ui_guard_purged_v102')) {
        return;
    }
    update_option('tj360_ui_guard_purged_v102', 1, false);
    do_action('litespeed_purge_all');
});
