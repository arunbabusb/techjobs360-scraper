/**
 * TechJobs360 - Aggressive Modal Ad Blocker
 * Blocks all modal ads, popups, and overlays
 * Updated: 2025-12-16
 *
 * USAGE: Upload to your WordPress site and enqueue in functions.php
 */

(function() {
    'use strict';

    // Configuration
    const CONFIG = {
        blockSelectors: [
            // Generic modal/popup selectors
            '.modal', '.popup', '.overlay', '.lightbox',
            '.brainly-modal', '.unlock-modal', '.modal-overlay',
            '[class*="modal"]', '[class*="popup"]', '[class*="overlay"]',
            '[id*="modal"]', '[id*="popup"]', '[id*="overlay"]',

            // Ad network specific
            '.adsbygoogle-noablate', '.propeller-ads', '.popcash',
            '#ad-overlay', '.ad-modal', '.sponsored-modal',
            '.ad-popup', '.popup-ad', '[class*="ad-popup"]',

            // Common countdown/timer modals
            '[class*="countdown"]', '[class*="timer-modal"]',
            '.unlock-content', '.content-lock', '.gate-content',
            '[class*="content-gate"]', '[class*="paywall"]',

            // Backdrop/overlay elements
            '[class*="backdrop"]', '[class*="curtain"]',
            '.modal-backdrop', '.overlay-backdrop',

            // Newsletter/subscription popups
            '.newsletter-popup', '.email-popup', '.subscribe-modal',
            '[class*="newsletter-modal"]', '[class*="subscribe-popup"]'
        ],

        blockPatterns: [
            /modal/i, /popup/i, /overlay/i, /ad-container/i,
            /countdown/i, /timer/i, /unlock/i, /gate/i,
            /backdrop/i, /curtain/i, /paywall/i
        ],

        checkInterval: 500, // Check every 500ms
        forceRemoval: true,
        debug: false // Set to true for console logging
    };

    // Logging function
    function log(...args) {
        if (CONFIG.debug) {
            console.log('[Modal Blocker]', ...args);
        }
    }

    // Block modal elements
    function blockModals() {
        let blockedCount = 0;

        // Block by selectors
        CONFIG.blockSelectors.forEach(selector => {
            try {
                document.querySelectorAll(selector).forEach(el => {
                    if (el && el.parentNode) {
                        // Hide and disable
                        el.style.cssText = 'display: none !important; visibility: hidden !important; opacity: 0 !important; pointer-events: none !important;';

                        // Force removal if enabled
                        if (CONFIG.forceRemoval) {
                            el.remove();
                            blockedCount++;
                        }
                    }
                });
            } catch (e) {
                // Selector might be invalid, skip
                log('Invalid selector:', selector, e);
            }
        });

        // Re-enable body scrolling (modals often disable it)
        if (document.body) {
            document.body.style.cssText = 'overflow: auto !important; position: static !important;';
            document.body.classList.remove('modal-open', 'no-scroll', 'overflow-hidden');
        }

        // Remove html overflow locks
        if (document.documentElement) {
            document.documentElement.style.cssText = 'overflow: auto !important;';
        }

        // Remove backdrop/overlay elements with high z-index
        document.querySelectorAll('[style*="fixed"]').forEach(el => {
            try {
                const computedStyle = window.getComputedStyle(el);
                const zIndex = parseInt(computedStyle.zIndex);
                const position = computedStyle.position;

                // If it's fixed position with high z-index and covers the screen
                if (position === 'fixed' && (zIndex > 1000 || isNaN(zIndex))) {
                    const width = el.offsetWidth;
                    const height = el.offsetHeight;

                    // If it's screen-sized (likely an overlay)
                    if (width >= window.innerWidth * 0.8 && height >= window.innerHeight * 0.8) {
                        // Check if it's not legitimate content
                        const className = el.className || '';
                        const id = el.id || '';

                        if (CONFIG.blockPatterns.some(pattern =>
                            pattern.test(className) || pattern.test(id))) {
                            el.remove();
                            blockedCount++;
                            log('Blocked fixed overlay:', el);
                        }
                    }
                }
            } catch (e) {
                log('Error checking fixed element:', e);
            }
        });

        if (blockedCount > 0) {
            log(`Blocked ${blockedCount} modal elements`);
        }
    }

    // Block dialog elements
    function blockDialogs() {
        document.querySelectorAll('dialog[open]').forEach(dialog => {
            dialog.close();
            dialog.remove();
            log('Blocked dialog:', dialog);
        });
    }

    // Prevent modal scripts from running
    function preventModalScripts() {
        // Block known modal libraries
        const blockedScripts = [
            'modal.js', 'popup.js', 'overlay.js',
            'sweetalert', 'fancybox', 'colorbox',
            'propellerads', 'popcash', 'popads',
            'adsterra', 'popunder', 'interstitial'
        ];

        document.querySelectorAll('script').forEach(script => {
            const src = (script.src || '').toLowerCase();
            const content = (script.textContent || '').toLowerCase();

            // Check src
            if (blockedScripts.some(blocked => src.includes(blocked))) {
                script.remove();
                log('Blocked script by src:', script.src);
            }

            // Check inline content for ad network calls
            if (content.includes('propellerads') ||
                content.includes('popcash') ||
                content.includes('popads') ||
                content.includes('adsterra')) {
                script.remove();
                log('Blocked ad network script');
            }
        });
    }

    // Override common modal functions
    function overrideModalFunctions() {
        // Prevent jQuery modals from being created
        if (window.jQuery) {
            try {
                const $ = window.jQuery;
                $.fn.modal = function() {
                    log('Blocked jQuery modal()');
                    return this;
                };
                $.fn.dialog = function() {
                    log('Blocked jQuery dialog()');
                    return this;
                };
                $.fn.popup = function() {
                    log('Blocked jQuery popup()');
                    return this;
                };
            } catch (e) {
                log('Error overriding jQuery:', e);
            }
        }

        // Block window.open for popups (but allow same-origin)
        const originalWindowOpen = window.open;
        window.open = function(url, target, features) {
            // Allow opening in new tabs/windows without features (normal links)
            if (!features) {
                return originalWindowOpen.apply(this, arguments);
            }

            // Block popup-style windows
            log('Blocked window.open popup:', url);
            return null;
        };

        // Prevent alert/confirm abuse (some ads use these)
        let alertCount = 0;
        let confirmCount = 0;
        const MAX_ALERTS = 3;

        const originalAlert = window.alert;
        const originalConfirm = window.confirm;

        window.alert = function(msg) {
            alertCount++;
            if (alertCount > MAX_ALERTS) {
                log('Blocked excessive alert:', msg);
                return;
            }
            return originalAlert.apply(this, arguments);
        };

        window.confirm = function(msg) {
            confirmCount++;
            if (confirmCount > MAX_ALERTS) {
                log('Blocked excessive confirm:', msg);
                return true;
            }
            return originalConfirm.apply(this, arguments);
        };
    }

    // Mutation observer to catch dynamically added modals
    function observeModalInjection() {
        const observer = new MutationObserver((mutations) => {
            let shouldBlock = false;

            mutations.forEach((mutation) => {
                mutation.addedNodes.forEach((node) => {
                    if (node.nodeType === 1) { // Element node
                        // Check if it's a modal
                        const className = node.className || '';
                        const id = node.id || '';
                        const tagName = node.tagName || '';

                        // Check against patterns
                        if (CONFIG.blockPatterns.some(pattern =>
                            pattern.test(className) || pattern.test(id))) {
                            node.remove();
                            shouldBlock = true;
                            log('Removed dynamically added modal:', node);
                        }

                        // Check if it's a dialog
                        if (tagName.toLowerCase() === 'dialog') {
                            node.remove();
                            shouldBlock = true;
                            log('Removed dynamically added dialog:', node);
                        }

                        // Also check children
                        CONFIG.blockSelectors.forEach(selector => {
                            try {
                                node.querySelectorAll(selector).forEach(el => {
                                    el.remove();
                                    shouldBlock = true;
                                });
                            } catch (e) {
                                // Invalid selector
                            }
                        });
                    }
                });
            });

            // Re-enable body scroll if modals were blocked
            if (shouldBlock && document.body) {
                document.body.style.overflow = 'auto';
                document.body.classList.remove('modal-open', 'no-scroll', 'overflow-hidden');
            }
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ['class', 'style']
        });

        log('Mutation observer active');
    }

    // Block before unload popups (exit-intent popups)
    function blockExitIntent() {
        window.addEventListener('beforeunload', function(e) {
            // Don't prevent unload, just don't show custom message
            delete e['returnValue'];
        });
    }

    // Prevent history manipulation (some ads use this)
    function preventHistoryManipulation() {
        const originalPushState = history.pushState;
        const originalReplaceState = history.replaceState;

        history.pushState = function(state, title, url) {
            // Allow same-origin only
            if (url && !url.startsWith(window.location.origin)) {
                log('Blocked cross-origin pushState:', url);
                return;
            }
            return originalPushState.apply(this, arguments);
        };

        history.replaceState = function(state, title, url) {
            // Allow same-origin only
            if (url && !url.startsWith(window.location.origin)) {
                log('Blocked cross-origin replaceState:', url);
                return;
            }
            return originalReplaceState.apply(this, arguments);
        };
    }

    // Initialize blocker
    function init() {
        log('Initializing modal blocker...');

        // Run immediately
        blockModals();
        blockDialogs();
        preventModalScripts();
        overrideModalFunctions();
        blockExitIntent();
        preventHistoryManipulation();

        // Set up periodic checks
        setInterval(() => {
            blockModals();
            blockDialogs();
        }, CONFIG.checkInterval);

        // Set up mutation observer
        if (document.body) {
            observeModalInjection();
        } else {
            document.addEventListener('DOMContentLoaded', observeModalInjection);
        }

        log('Modal blocker active');
    }

    // Start on various load events to catch everything
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // Also run on window load for late-loading modals
    window.addEventListener('load', () => {
        setTimeout(init, 100);
        setTimeout(() => blockModals(), 1000);
        setTimeout(() => blockModals(), 3000);
    });

    // Run on page show (back/forward cache)
    window.addEventListener('pageshow', init);

    log('TechJobs360 Modal Blocker Loaded');

})();
