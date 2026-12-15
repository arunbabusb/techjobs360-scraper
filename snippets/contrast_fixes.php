<?php
/**
 * TJ360 - contrast fixes (Arun, 15 Dec 2026: "some colors are not visible in light").
 *
 * Text and buttons that fell below the WCAG AA contrast ratio (4.5:1 for normal text)
 * on the site's white pages. Every fix uses a colour the site already has: the darker
 * green #15803d of the Post Jobs button, slate grey #64748b, or a darker shade of the
 * same WhatsApp / Telegram colour. Rolled out one stage at a time; the installer
 * (contrast_fixes.py) writes the stage number into TJ360_CONTRAST_STAGE below.
 *   1 "Advertisement" labels   #94a3b8 -> #64748b   (2.6 -> 4.8)
 *   2 "Job opening" label      #059669 -> #047857   (3.8 -> 5.5)
 *   3 site name in the header  #16a34a -> #15803d   (3.3 -> 5.0)
 *   4 share buttons            WhatsApp #25d366 -> #0f7a5a (2.0 -> 5.3), Telegram #0088cc -> #006fa6 (3.9 -> 5.5)
 *   5 green buttons            #16a34a -> #15803d   (3.3 -> 5.0)
 *   6 "In this guide" links    green on grey -> dark text #1e293b; other green links #15803d,
 *     breadcrumbs and sidebar links #166534, grey labels on grey #475569
 * Undo: deactivate this snippet (python contrast_fixes.py off).
 */
if ( ! defined( 'TJ360_CONTRAST_STAGE' ) ) { define( 'TJ360_CONTRAST_STAGE', 0 ); }
add_action( 'wp_head', function () {
	$s = (int) TJ360_CONTRAST_STAGE;
	$css = '';
	if ( $s >= 1 ) {
		$css .= 'html body .tj360-ad-label,html body .tj360-ad-slot .tj360-ad-label,html body .tj360-calc-ad-slot .tj360-ad-label{color:#64748b!important}';
	}
	if ( $s >= 2 ) {
		$css .= 'html body span[style*="#059669"],html body strong[style*="#059669"]{color:#047857!important}';
	}
	if ( $s >= 3 ) {
		$css .= 'html body .site-title,html body .site-title a,html body .site-title a:visited{color:#15803d!important}';
	}
	if ( $s >= 4 ) {
		$css .= 'html body .tj-btn-share-wa,html body .tj360a-share a[href*="whatsapp"]{background:#0f7a5a!important;background-color:#0f7a5a!important;color:#fff!important}'
			. 'html body .tj-btn-share-tg,html body .tj360a-share a[href*="t.me/share"]{background:#006fa6!important;background-color:#006fa6!important;color:#fff!important}';
	}
	if ( $s >= 5 ) {
		$css .= 'html body .tj-apply-top,html body .tj-home-more a,html body .tj-like-tg,html body .tj-ms-panel button,'
			. 'html body .tj360-salary-teaser-btn,html body .tj360c .tj360c-filter.is-current,'
			. 'html body .job_filters .search_submit input,html body .job_filters .search_submit button,'
			. 'html body .tj-post h2.tj-h .n,html body .tj-step .sn,html body .entry-content .tj-links a:not(.alt){background:#15803d!important;background-color:#15803d!important}'
			. 'html body .entry-content .tj-links a.alt{color:#15803d!important}'
			. 'html body .wp-block-search__button{background:#15803d!important;background-color:#15803d!important;color:#fff!important}'
			. 'html body .tj360c .tj360c-filter.is-current{border-color:#15803d!important}'
			. 'html body .tj-post{--tjv:#15803d}';
	}
	if ( $s >= 6 ) {
		$css .= 'html body .tj-post .tj-toc a,html body #tj-sheet .tj-toc a,html body .entry-content .tj-toc a{color:#1e293b!important;text-decoration:none!important}'
			. 'html body .tj-post .tj-toc a:hover,html body .tj-post .tj-toc li.on a{color:#15803d!important;text-decoration:underline!important}'
			// Other green links and grey labels found by the live check (contrast_check.py).
			. 'html body .tj-av-learn a,html body .tj-note a,html body .entry-content details a,html body .tjc-links a{color:#15803d!important}'
			. 'html body #crumbs a,html body #crumbs a span,html body .widget-area a:not(.wp-element-button),html body .page-numbers{color:#166534!important}'
			. 'html body #crumbs .current,html body #crumbs .current span,html body .widget-area .widget-title,html body .wp-block-search__label,html body .tj-meta .chip{color:#475569!important}'
			. 'html body .nav-previous .meta-nav,html body .nav-next .meta-nav{color:#64748b!important}'
			// Stronger selectors where a theme or snippet 206 rule with an id still won.
			. 'html body #primary .tj-note a,html body #primary details a,html body #content .tj-note a,html body #content details a{color:#15803d!important}'
			. 'html body #secondary a:not(.wp-element-button),html body #secondary .widget a{color:#166534!important}'
			. 'html body #secondary .widget-title,html body #secondary .wp-block-search__label{color:#475569!important}';
	}
	if ( $css ) {
		echo '<style id="tj360-contrast" data-no-optimize="1">' . $css . '</style>' . "\n";
	}
}, 120 );
