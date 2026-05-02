// Snippet #173: Desktop nav click handler
// Handles click-to-open dropdowns on desktop (min-width: 960px)
// Also closes dropdowns when clicking outside the nav

(function(){
    function initDesktopNav() {
        if (window.innerWidth < 960) return;
        var navItems = document.querySelectorAll(
            '#nv-primary-navigation-main .menu-item-has-children > a'
        );
        navItems.forEach(function(link) {
            link.addEventListener('click', function(e) {
                var href = this.getAttribute('href');
                if (href === '#' || href === '' || href === 'javascript:void(0)') {
                    e.preventDefault();
                    var submenu = this.parentElement.querySelector(':scope > .sub-menu');
                    if (!submenu) return;
                    var isOpen = submenu.classList.contains('dropdown-open');
                    document.querySelectorAll('#nv-primary-navigation-main .sub-menu.dropdown-open')
                        .forEach(function(sm) { sm.classList.remove('dropdown-open'); });
                    if (!isOpen) submenu.classList.add('dropdown-open');
                }
            });
        });
        document.addEventListener('click', function(e) {
            if (!e.target.closest('#nv-primary-navigation-main')) {
                document.querySelectorAll('#nv-primary-navigation-main .sub-menu.dropdown-open')
                    .forEach(function(sm) { sm.classList.remove('dropdown-open'); });
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initDesktopNav);
    } else {
        initDesktopNav();
    }

    var resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(initDesktopNav, 200);
    });
})();
