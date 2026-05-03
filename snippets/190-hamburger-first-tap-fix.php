<?php
/**
 * Snippet #190: Hamburger First-Tap Fix
 * Neve's HFG sidebar handler is in the LiteSpeed-delayed combined JS bundle.
 * On the very first tap, window.HFG doesn't exist yet, so clicking the hamburger
 * does nothing. This snippet outputs a tiny inline <script> (not delayed) that:
 *   1. Defines a toggleAriaClick stub used by the hamburger's onclick handler
 *   2. Attaches a .menu-mobile-toggle click handler that opens/closes the sidebar
 *      by toggling body.is-menu-sidebar + aria-expanded before HFG loads
 * Once window.HFG initialises, it takes over and the stub steps aside.
 */
add_action('wp_head', function() {
    ?>
    <script data-no-optimize="1">
    (function(){
        function sidebarToggle(){
            var open = document.body.classList.contains('is-menu-sidebar');
            document.querySelectorAll('button.navbar-toggle').forEach(function(el){
                if(!el.classList.contains('caret-wrap')){
                    el.setAttribute('aria-expanded', open ? 'false' : 'true');
                }
            });
            document.querySelectorAll('.menu-mobile-toggle').forEach(function(el){
                el.classList.toggle('is-active', !open);
            });
            document.body.classList.toggle('is-menu-sidebar', !open);
            document.body.classList.toggle('hiding-header-menu-sidebar', open);
            if(open){
                setTimeout(function(){
                    document.body.classList.remove('hiding-header-menu-sidebar');
                }, 300);
            }
        }
        if(typeof window.toggleAriaClick === 'undefined'){
            window.toggleAriaClick = sidebarToggle;
        }
        document.addEventListener('click', function(e){
            if(window.HFG) return;
            var toggle = e.target.closest('.menu-mobile-toggle');
            if(!toggle) return;
            sidebarToggle();
        }, true);
    })();
    </script>
    <?php
}, 1);
