/**
 * TJ360 - mobile speed (site_ops.py speed-fixes). Added 21 Nov 2026.
 *
 * PageSpeed on 21 Nov 2026 (mobile): homepage 47 (LCP 16.8 s), job page 45
 * (LCP 18.8 s). Three causes this snippet removes, without touching the theme
 * or the design:
 *
 * 1. Font Awesome. Every page loads the whole Font Awesome 6 JavaScript kit
 *    (all.min.js: 507 KB download, 1.48 MB of script) on every page. The
 *    site shows two icons from it: the small down-arrow on menu items that
 *    have a sub-menu, and the map pin on homepage job cards. The kit is no
 *    longer printed; the same two icons are drawn with CSS below (Font Awesome
 *    Free icon outlines, CC BY 4.0, fontawesome.com).
 *
 * 2. Homepage banner. The banner is the largest thing on the first screen
 *    (Google's LCP element), but LiteSpeed lazy-loads it, so it only starts
 *    downloading after the page's scripts have run. It now loads straight
 *    away with high priority.
 *
 *    On job pages the same banner is the title band's background; it is
 *    preloaded so the browser does not wait for the CSS to find it.
 *
 * 3. Job pages on phones. The company box ("company" card under the title)
 *    is 40 px wider than the screen, so the whole page could be dragged
 *    sideways and phones zoomed the page out slightly.
 *
 * 4. Ad slots on phones lose their side frame, so full-width ads sit flush
 *    with the screen edges instead of spilling over a narrower card. Unfilled
 *    ad units are hidden, and Auto ads may not drop a unit straight under the
 *    header, where it shoved the first screen down after it had drawn.
 *
 * Undo: deactivate this snippet (site_ops.py speed-fixes-off).
 */

// 1. Font Awesome kit: print nothing for the theme's two Font Awesome scripts.
add_filter( 'script_loader_tag', function ( $tag, $handle, $src ) {
    if ( is_admin() ) {
        return $tag;
    }
    // The kit is printed by the Rara Theme Companion plugin (public/js/fontawesome/);
    // the theme ships its own copy under js/. Either one is the same kit.
    if ( in_array( $handle, array( 'all', 'v4-shims' ), true )
        && preg_match( '#/(themes/jobscout|plugins/raratheme-companion)/#', (string) $src ) ) {
        return '';
    }
    return $tag;
}, 10, 3 );

// 2. Homepage banner: not lazy-loaded, fetched first.
add_filter( 'get_header_image_tag_attributes', function ( $attr ) {
    $attr['loading']        = 'eager';
    $attr['fetchpriority']  = 'high';
    $attr['data-no-lazy']   = '1';
    $attr['data-skip-lazy'] = '1';
    $attr['class']          = trim( ( isset( $attr['class'] ) ? $attr['class'] : '' ) . ' skip-lazy' );
    return $attr;
} );
add_filter( 'litespeed_media_lazy_img_excludes', function ( $list ) {
    $list   = is_array( $list ) ? $list : array();
    $list[] = 'techjobs360-banner';
    return $list;
} );

// Job pages: the title band uses the same banner as a CSS background, and it is
// the LCP element there too. A CSS background is only found after the styles are
// parsed (PageSpeed: 1.5 s of "resource load delay"), so tell the browser early.
add_action( 'wp_head', function () {
    if ( is_admin() || ! is_singular( 'job_listing' ) ) {
        return;
    }
    $url = get_header_image();
    if ( $url ) {
        echo '<link rel="preload" as="image" href="' . esc_url( $url ) . '" fetchpriority="high">' . "\n";
    }
}, 1 );

// CSS for 1 and 3.
add_action( 'wp_head', function () {
    if ( is_admin() ) {
        return;
    }
    $arrow = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 448 512'%3E%3Cpath d='M201.4 374.6c12.5 12.5 32.8 12.5 45.3 0l160-160c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L224 306.7 86.6 169.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l160 160z'/%3E%3C/svg%3E";
    $pin   = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 384 512'%3E%3Cpath d='M215.7 499.2C267 435 384 279.4 384 192C384 86 298 0 192 0S0 86 0 192c0 87.4 117 243 168.3 307.2c12.3 15.3 35.1 15.3 47.4 0zM192 128a64 64 0 1 1 0 128 64 64 0 1 1 0-128z'/%3E%3C/svg%3E";
    echo '<style id="tj360-mobile-speed">'
        . 'i.fa-angle-down,i.fa-map-marker-alt,i.fa-location-dot{display:inline-block;height:1em;vertical-align:-.125em;'
        . 'background-color:currentColor;-webkit-mask:no-repeat center/contain;mask:no-repeat center/contain;font-style:normal}'
        . 'i.fa-angle-down{width:.875em;-webkit-mask-image:url("' . $arrow . '");mask-image:url("' . $arrow . '")}'
        . 'i.fa-map-marker-alt,i.fa-location-dot{width:.75em;-webkit-mask-image:url("' . $pin . '");mask-image:url("' . $pin . '")}'
        . '.single_job_listing .company{box-sizing:border-box!important;max-width:100%!important}'
        // Ad slots on phones: AdSense runs full-width ads edge to edge, so the slot
        // drops its side frame. (Snippet 206 frames the slot later in its CSS with
        // !important, so this needs the extra "html body" to take effect.)
        . '@media (max-width:640px){html body .tj360-ad-slot{padding-left:0!important;padding-right:0!important;'
        . 'border-left:0!important;border-right:0!important;border-radius:0!important;box-shadow:none!important;background:transparent!important}}'
        // Google's own recipe for unfilled ad units: hide the empty box, so an ad
        // Google could not fill does not leave a blank gap the height of a screen.
        . 'ins.adsbygoogle[data-ad-status="unfilled"]{display:none!important}'
        . '.tj360-ad-slot:has(>ins.adsbygoogle[data-ad-status="unfilled"]),'
        . '.google-auto-placed:has(>ins.adsbygoogle[data-ad-status="unfilled"]){display:none!important}'
        // No Auto ads unit directly under the header. Once ads could load, Google put a
        // 375 px ad there that arrives after the page has drawn and pushes the whole
        // first screen down (PageSpeed CLS 0.45 on phones). Same as an "excluded area"
        // in AdSense; snippet 206 already keeps Auto ads out of the header itself.
        . '#masthead + .google-auto-placed{display:none!important}'
        . '</style>' . "\n";
}, 99 );
