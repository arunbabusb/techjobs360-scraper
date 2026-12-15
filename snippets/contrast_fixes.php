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
 * Blue style (Arun picked "B. Blue" from the colour preview, 15 Dec 2026), LinkedIn-like:
 * accent #0a66c2 (white on it 5.7:1), dark blue #004182, light tint #e8f3ff, border tint #b6d4f5.
 *   7 buttons                  green fills -> #0a66c2
 *   8 links, site name, labels green text -> #0a66c2 / #004182
 *   9 badges, borders, footer  green tints -> blue tints; footer headings #70b5f9
 *  10 home page banner         green gradient -> navy to blue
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
	if ( $s >= 7 ) {
		$css .= 'html:root{--tj-accent:#0a66c2;--tj-accent-hover:#004182;--primary-color:#0a66c2;--tj360-btn:#0a66c2;--tj360-btn-hover:#004182}'
			. 'html body .tj-post{--tjv:#0a66c2;--tjv2:#004182;--tjbg:#e8f3ff}'
			. 'html body a.btn,html body .header-btn a,html body .tj-apply-top,html body .tj-home-more a,html body .tj-like-tg,html body .tj-ms-panel button,'
			. 'html body .tj360-salary-teaser-btn,html body .tj360c .tj360c-filter.is-current,html body a.tj360c-filter.is-current,html body .tj360c-btn,'
			. 'html body .job_filters .search_submit input,html body .job_filters .search_submit button,html body .search_jobs input[type=submit],html body #banner-section input[type=submit],html body #banner-section button[type=submit],'
			. 'html body .tj-post h2.tj-h .n,html body .tj-step .sn,html body .entry-content .tj-links a:not(.alt),html body .wp-block-search__button,'
			. 'html body a.load_more_jobs,html body button.toggle-btn,html body .tjcn-tab.is-active,html body a#tjcn-tab-india.tjcn-tab[aria-selected=true],html body .tjcn-tab[aria-selected=true],'
			. 'html body .page-numbers.current,html body .tjcn-logo.tjcn-letter,html body .tj360c-tile,html body .tj360-share-bar .tj-btn-share-li'
			. '{background:#0a66c2!important;background-color:#0a66c2!important;border-color:#0a66c2!important;color:#fff!important}'
			. 'html body a.btn:hover,html body .tj-apply-top:hover,html body .tj-home-more a:hover,html body .tj-like-tg:hover,html body .tj360c-btn:hover,html body a.load_more_jobs:hover{background:#004182!important;background-color:#004182!important}'
			. 'html body #tj-progress{background:#0a66c2!important}'
			. 'html body a.load_more_jobs strong,html body a.load_more_jobs span{color:#fff!important}';
	}
	if ( $s >= 8 ) {
		$css .= 'html body .site-title,html body .site-title a,html body .site-title a:visited{color:#0a66c2!important}'
			. 'html body span[style*="#059669"],html body strong[style*="#059669"]{color:#0a66c2!important}'
			. 'html body #crumbs a,html body #crumbs a span,html body .tj-art-all,html body .tj-art-cat,html body .tj-tool-n,html body .tj-tool-ic,html body .tj-like-h,html body .tj-like-more,'
			. 'html body .tjcn-chip,html body .tjc .v,html body #ih-month,html body .entry-content .tj-links a.alt,html body .tj-av-learn a,html body #primary .tj-note a,html body #primary details a,html body #content .tj-note a,html body #content details a,'
			. 'html body .tj-key>strong,html body .tj-time,html body .tj-say>h3,html body .tjc-links a,html body .widget-area a:not(.wp-element-button),html body #secondary a:not(.wp-element-button),html body .page-numbers:not(.current),'
			. 'html body a[href*="avoltium.in"] span,html body .tjcn-head a,html body a.tj-all,html body .tj-home-news a.tj-all{color:#0a66c2!important}'
			. 'html body .tj-post .tj-toc a:hover,html body .tj-post .tj-toc li.on a,html body .tj-post .tj-toc li::before{color:#004182!important}'
			. 'html body .tj-say .cp,html body .tj-like-more,html body .tj-tool{border-color:#b6d4f5!important}';
	}
	if ( $s >= 9 ) {
		$css .= 'html body .tj-new,html body span.tj-new,html body .tj360c-chip.tj-new,html body .tj360c-chip-remote,html body .tjc-tag{background:#e8f3ff!important;color:#004182!important}'
			. 'html body li.job-type,html body .job-type{color:#004182!important;border-color:#b6d4f5!important;background:#fff!important}'
			. 'html body .tj-tool,html body .tj360-tools-box,html body .tj-like,html body .tjcn-hire,html body .tjcn-chip,html body .tjc-big,html body .tj-key,html body .tj-key li,html body .tj-say,html body .tj-like-more{border-color:#b6d4f5!important}'
			. 'html body .tj-key,html body .tj-say,html body .tjc-note,html body #ih-ctcnote,html body .tj-av-learn{border-left-color:#0a66c2!important}'
			. 'html body .tj-key,html body .tj-say{background:#f3f8fe!important}'
			. 'html body .tj-tool,html body .tjc-big{background:#f3f8fe!important}'
			. 'html body .tj-key ul li::before,html body .tj-post .tj-key ul li::before{color:#0a66c2!important}'
			. 'html body .tj360-foot-h,html body .tj360-foot-brand a,html body .tj360-foot a:hover,html body .tj360-legal a:hover,html body .tj360-foot a[href*="about"]{color:#70b5f9!important}';
	}
	if ( $s >= 10 ) {
		$css .= 'html body #banner-section,html body .site-banner{background-image:linear-gradient(135deg,#0f172a 0%,#0a3d73 100%)!important;background-color:#0f172a!important}';
	}
	if ( $css ) {
		echo '<style id="tj360-contrast" data-no-optimize="1">' . $css . '</style>' . "\n";
	}
}, 120 );
