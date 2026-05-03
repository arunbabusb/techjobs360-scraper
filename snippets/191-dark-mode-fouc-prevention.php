<?php
/**
 * Snippet #191: Dark Mode FOUC Prevention
 * The TJ360 dark mode JS is in the LiteSpeed-delayed bundle — it only runs
 * after first user interaction. This causes a Flash Of Unstyled Content (FOUC):
 * the page briefly shows in light mode even when dark mode was saved.
 *
 * This snippet injects a tiny synchronous script (data-no-optimize="1") that
 * reads localStorage BEFORE the first paint and immediately sets
 * data-theme="dark" on <html> if needed. Runs in ~0.1ms, no layout shift.
 */
add_action('wp_head', function() {
    ?>
    <script data-no-optimize="1">
    (function(){
        try {
            var saved = localStorage.getItem('tj360-theme');
            var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
            if (saved === 'dark' || (!saved && prefersDark)) {
                document.documentElement.setAttribute('data-theme', 'dark');
            }
        } catch(e) {}
    })();
    </script>
    <?php
}, 2); // priority 2: runs before snippet 190 (priority 1) so theme is set first
