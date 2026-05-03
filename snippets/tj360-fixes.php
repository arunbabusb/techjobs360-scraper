<?php
/**
 * TJ360 Core Fixes - Must Use Plugin
 */

// Dark mode FOUC prevention
add_action('wp_head', function() { ?>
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
<?php }, 1);

// Hamburger first-tap fix
add_action('wp_head', function() { ?>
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
        if(open){ setTimeout(function(){ document.body.classList.remove('hiding-header-menu-sidebar'); }, 300); }
    }
    if(typeof window.toggleAriaClick === 'undefined'){ window.toggleAriaClick = sidebarToggle; }
    document.addEventListener('click', function(e){
        if(window.HFG) return;
        var toggle = e.target.closest('.menu-mobile-toggle');
        if(!toggle) return;
        sidebarToggle();
    }, true);
})();
</script>
<?php }, 2);

// TJ360 CSS — enqueued as external file (fastest, cached by browser)
add_action('wp_enqueue_scripts', function() {
    wp_enqueue_style(
        'tj360-fixes',
        content_url('mu-plugins/tj360-styles.css'),
        [],
        '1.2'
    );
});
