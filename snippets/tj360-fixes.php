<?php
/**
 * TJ360 Core Fixes - Must Use Plugin
 */

// Dark mode FOUC prevention — sets BOTH data-theme (our toggle) and data-neve-theme (Neve Pro)
add_action('wp_head', function() { ?>
<script data-no-optimize="1">
(function(){
    try {
        var saved = localStorage.getItem('tj360-theme');
        var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        if (saved === 'dark' || (!saved && prefersDark)) {
            document.documentElement.setAttribute('data-theme', 'dark');
            document.documentElement.setAttribute('data-neve-theme', 'dark');
        } else {
            document.documentElement.removeAttribute('data-theme');
            document.documentElement.setAttribute('data-neve-theme', 'light');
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
        '1.3'
    );
});

// Exclude neve_custom_layouts from all front-end public queries
// Prevents our fix layouts from appearing in sidebar widgets / recent posts
add_action('init', function() {
    global $wp_post_types;
    if (isset($wp_post_types['neve_custom_layouts'])) {
        $wp_post_types['neve_custom_layouts']->exclude_from_search = true;
        $wp_post_types['neve_custom_layouts']->publicly_queryable   = false;
        $wp_post_types['neve_custom_layouts']->show_in_nav_menus    = false;
    }
}, 99);

// Also exclude from widget Recent Posts queries
add_filter('widget_posts_args', function($args) {
    $args['post_type'] = ['post'];
    return $args;
});

// Exclude neve_custom_layouts from pre_get_posts for sidebar/archive queries
add_action('pre_get_posts', function($query) {
    if (is_admin()) return;
    if ($query->is_main_query()) return;
    $pt = $query->get('post_type');
    if ($pt === 'neve_custom_layouts') {
        $query->set('post__in', [0]);
    }
    if (is_array($pt) && in_array('neve_custom_layouts', $pt)) {
        $query->set('post_type', array_diff($pt, ['neve_custom_layouts']));
    }
});
