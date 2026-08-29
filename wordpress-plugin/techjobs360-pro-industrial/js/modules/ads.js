/**
 * TechJobs360 — AdSense initialisation and empty-slot suppression.
 *
 * Ad containers (.tj-ad-wrap / .tj-ad-card) are hidden by default in CSS and only
 * revealed once a unit reports data-ad-status="filled".
 *
 * Why not just hide on data-ad-status="unfilled": when a slot id is wrong or missing,
 * AdSense never processes the <ins> at all, so that attribute is never set — which is
 * how an empty labelled box ("SPONSORED CAREER PARTNER" above blank grey) ended up
 * sitting on the page permanently. Waiting for a positive "filled" signal instead
 * means a slot that cannot fill simply leaves no trace.
 *
 * Loaded on both the portal (SPA, re-renders its feed) and individual job pages
 * (static markup), so it must be safe to call repeatedly and safe to call with no
 * AdSense script present at all.
 */
window.tjInitAds = function (root) {
  root = root || document;

  var units = root.querySelectorAll('ins.adsbygoogle:not([data-adsbygoogle-status])');
  if (window.adsbygoogle && window.adsbygoogle.push) {
    units.forEach(function () {
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) {}
    });
  }

  var attempts = 0;
  (function reveal() {
    attempts++;
    root.querySelectorAll('ins.adsbygoogle[data-ad-status="filled"]').forEach(function (ins) {
      var box = ins.closest('.tj-ad-wrap, .tj-ad-card');
      if (box) box.classList.add('tj-ad-ready');
    });
    // Fills can lag the initial push; check for roughly 10s, then stop.
    if (attempts < 20) setTimeout(reveal, 500);
  })();
};

// Initialise whatever is already in the page (PHP-rendered slots on the portal
// template and on individual job pages). JS-rendered feeds call tjInitAds themselves
// after each re-render.
document.addEventListener('DOMContentLoaded', function () {
  window.tjInitAds(document);
});
