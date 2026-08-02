/**
 * TechJobs360 - Modal / Popunder Blocker (AdSense-SAFE, low-overhead)
 * Updated: 2026-06-24
 *
 * WHY THIS WAS REWRITTEN
 * ----------------------
 * The previous version was hostile to legitimate ads and heavy on the CPU:
 *   1. It removed any element whose class/id merely CONTAINED "modal", "popup"
 *      or "overlay", plus any fixed-position high-z-index <div>. Google AdSense
 *      ANCHOR and VIGNETTE ads render exactly that way, so real ads (and theme
 *      UI like the mobile menu) were deleted from the page.
 *   2. It ran querySelectorAll over ~30 broad selectors + DOM removal every
 *      500ms FOREVER, plus a subtree+attributes MutationObserver. That constant
 *      background work eats the CPU budget on weaker phones, which makes Chrome's
 *      "This ad used too many resources for your device, so Chrome removed it"
 *      intervention far MORE likely to fire — the opposite of what we want.
 *
 * This version:
 *   - NEVER touches Google ad nodes (isAdSafe guard).
 *   - Only blocks NAMED abusive popunder networks + clearly-named content gates.
 *   - Runs a few bounded passes + a debounced, childList-only MutationObserver
 *     (no forever-interval, no attribute churn) — minimal CPU.
 *
 * USAGE: enqueue on your WordPress site (functions.php / mu-plugin), replacing
 * any previous modal-ad-blocker.js. Pair with the matching modal-ad-blocker.css.
 */

(function () {
    'use strict';

    var CONFIG = {
        debug: false,

        // SPECIFIC abusive popunder/popup networks + named content gates ONLY.
        // No broad [class*="modal"]/[class*="popup"]/[class*="overlay"] — those
        // match legitimate UI and AdSense containers.
        blockSelectors: [
            // Hostile ad networks (popunders / redirects)
            '.propeller-ads', '.popcash', '.popads', '.adsterra', '.popunder',
            '.popup-ad', '.ad-popup', '.sponsored-modal', '#ad-overlay',
            '[class*="propeller"]', '[class*="popcash"]', '[class*="adsterra"]',
            '[class*="popunder"]', '[id*="propeller"]', '[id*="popcash"]',
            '[id*="popunder"]',
            // Content gates / paywalls / fake "unlock"
            '.unlock-modal', '.unlock-content', '.content-lock', '.gate-content',
            '.content-gate', '.paywall', '.timer-overlay',
            '[class*="content-lock"]', '[class*="content-gate"]', '[class*="paywall"]',
            // Newsletter / subscription popups (named)
            '.newsletter-popup', '.email-popup', '.subscribe-modal',
            '.subscribe-popup', '.subscription-modal'
        ],

        // Google ad nodes that must NEVER be hidden or removed.
        adSafeSelector: [
            'ins.adsbygoogle', '.adsbygoogle',
            'iframe[id^="aswift_"]', 'iframe[name^="aswift_"]',
            'iframe[name^="google_ads"]',
            '[data-google-query-id]', '[data-ad-client]', '[data-ad-slot]',
            '[data-ad-status]', '[aria-label="Advertisement"]',
            '#google_vignette', '.google-auto-placed', '.grippy-host'
        ].join(','),

        // Hostile script srcs to strip (NOT googlesyndication / AdSense).
        blockedScriptSrc: [
            'propellerads', 'propeller-ads', 'popcash', 'popads', 'popunder',
            'adsterra', 'onclickads', 'clickadu', 'hilltopads'
        ]
    };

    function log() {
        if (CONFIG.debug) {
            try { console.log.apply(console, ['[ModalBlocker]'].concat([].slice.call(arguments))); } catch (e) {}
        }
    }

    // True when the element IS a Google ad, sits INSIDE one, or CONTAINS one.
    // Such elements are left completely untouched.
    function isAdSafe(el) {
        if (!el || el.nodeType !== 1) return false;
        try {
            if (el.matches && el.matches(CONFIG.adSafeSelector)) return true;
            if (el.closest && el.closest(CONFIG.adSafeSelector)) return true;
            if (el.querySelector && el.querySelector(CONFIG.adSafeSelector)) return true;
        } catch (e) {}
        return false;
    }

    function removeHostile(el) {
        if (!el || el.nodeType !== 1 || isAdSafe(el)) return false;
        try {
            el.remove();
            log('removed', el.className || el.id || el.tagName);
            return true;
        } catch (e) {
            return false;
        }
    }

    // One sweep over the known-hostile selectors.
    function sweep(root) {
        var scope = root && root.querySelectorAll ? root : document;
        var removed = 0;
        for (var i = 0; i < CONFIG.blockSelectors.length; i++) {
            var sel = CONFIG.blockSelectors[i];
            try {
                var nodes = scope.querySelectorAll(sel);
                for (var j = 0; j < nodes.length; j++) {
                    if (removeHostile(nodes[j])) removed++;
                }
            } catch (e) { /* invalid selector — skip */ }
        }
        // Re-enable scrolling a popup may have locked.
        if (removed > 0) unlockScroll();
        return removed;
    }

    function unlockScroll() {
        try {
            if (document.body) {
                document.body.style.overflow = 'auto';
                document.body.classList.remove('modal-open', 'no-scroll', 'overflow-hidden', 'popup-open');
            }
            if (document.documentElement) {
                document.documentElement.style.overflow = 'auto';
                document.documentElement.classList.remove('modal-open', 'no-scroll', 'overflow-hidden');
            }
        } catch (e) {}
    }

    // Strip only genuinely hostile popunder scripts (never AdSense / analytics).
    function stripHostileScripts() {
        var scripts = document.getElementsByTagName('script');
        for (var i = scripts.length - 1; i >= 0; i--) {
            var src = (scripts[i].src || '').toLowerCase();
            if (!src) continue;
            for (var k = 0; k < CONFIG.blockedScriptSrc.length; k++) {
                if (src.indexOf(CONFIG.blockedScriptSrc[k]) !== -1) {
                    try { scripts[i].remove(); log('removed script', src); } catch (e) {}
                    break;
                }
            }
        }
    }

    // Block popunder-style window.open without breaking AdSense ad clicks.
    //
    // The old version blocked ANY window.open() with a features string. That
    // catches AdSense anchor/vignette ads too: Google's auto-ad script runs in
    // the top-level page context and calls window.open(url, '_blank',
    // 'noopener,noreferrer') on ad click — a non-empty features string — so
    // every ad click was silently dropped.
    //
    // Real popunders are identified by:
    //   1. Off-screen coordinates in features (left=-9999, top=9999, etc.)
    //   2. Tiny window dimensions (width=1, height=1)
    //   3. URL pointing to a known hostile ad network
    //
    // Pure security strings ('noopener', 'noreferrer', 'noopener,noreferrer')
    // carry no position/dimension info and must be allowed — they are used by
    // AdSense and legitimate links alike.
    function guardWindowOpen() {
        var nativeOpen = window.open;
        var OFFSCREEN_RE = /\b(left|top|screenX|screenY)\s*=\s*-?\d{4,}/i;
        var TINY_DIM_RE  = /\b(width|height)\s*=\s*[0-9]\b/i;
        var SAFE_FEATS_RE = /^(noopener|noreferrer|noopener,noreferrer|noreferrer,noopener)$/;

        window.open = function (url, target, features) {
            // No features string → not a popup/popunder, always allow.
            if (!features) return nativeOpen.apply(this, arguments);

            // Pure security-attribute strings carry no position/size info.
            // AdSense and legitimate target="_blank" rel="noopener" links use these.
            var clean = features.replace(/\s/g, '').toLowerCase();
            if (SAFE_FEATS_RE.test(clean)) return nativeOpen.apply(this, arguments);

            // Classic popunder: off-screen or sub-pixel window dimensions.
            if (OFFSCREEN_RE.test(features) || TINY_DIM_RE.test(features)) {
                log('blocked off-screen popup', url);
                return null;
            }

            // Known hostile ad-network domains.
            var urlLower = (url || '').toLowerCase();
            for (var i = 0; i < CONFIG.blockedScriptSrc.length; i++) {
                if (urlLower.indexOf(CONFIG.blockedScriptSrc[i]) !== -1) {
                    log('blocked hostile-domain popup', url);
                    return null;
                }
            }

            // Any remaining window.open with a non-trivial features string is
            // suspicious but not definitively hostile (some CMS share-dialogs use
            // width/height). Allow it rather than risk silencing a legit click.
            return nativeOpen.apply(this, arguments);
        };
    }

    // Some hostile ads spam alert()/confirm() to trap the user.
    function guardDialogs() {
        var MAX = 3, alerts = 0, confirms = 0;
        var nativeAlert = window.alert, nativeConfirm = window.confirm;
        window.alert = function (m) { if (++alerts > MAX) { log('blocked alert'); return; } return nativeAlert.apply(this, arguments); };
        window.confirm = function (m) { if (++confirms > MAX) { log('blocked confirm'); return true; } return nativeConfirm.apply(this, arguments); };
    }

    // Debounced, childList-only observer — reacts to injected popups without the
    // old forever-interval / attribute-subtree CPU drain.
    function observe() {
        if (!window.MutationObserver || !document.body) return;
        var pending = false;
        var observer = new MutationObserver(function (mutations) {
            if (pending) return;
            // Only schedule a sweep if a NON-ad element was actually added.
            for (var i = 0; i < mutations.length; i++) {
                var added = mutations[i].addedNodes;
                for (var j = 0; j < added.length; j++) {
                    var n = added[j];
                    if (n.nodeType === 1 && !isAdSafe(n)) {
                        pending = true;
                        (window.requestAnimationFrame || window.setTimeout)(function () {
                            pending = false;
                            sweep(document);
                        }, 200);
                        return;
                    }
                }
            }
        });
        observer.observe(document.body, { childList: true, subtree: true });
        log('observer active (childList only)');
    }

    function init() {
        sweep(document);
        stripHostileScripts();
        guardWindowOpen();
        guardDialogs();
        observe();
        // A few bounded follow-up passes catch late-injected popups, then stop.
        // (No forever setInterval — keeps the CPU budget free for ads/content.)
        setTimeout(function () { sweep(document); }, 1500);
        setTimeout(function () { sweep(document); }, 4000);
        log('init complete');
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
