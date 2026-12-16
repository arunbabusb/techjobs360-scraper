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
 *  11 footer, deep blue         #0a3d73, white headings, pale blue links (Arun picked it, 16 Dec)
 *  12 footer bottom bars        #08325f
 *  13 job list page numbers     rounded squares (Arun picked A, 16 Dec)
 *  14 Save as PDF button         white text on the blue fill (dark text read 2.57:1)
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
			. 'html:not(#tj0):not(#tj1) body .tj-post{--tjv:#0a66c2;--tjv2:#004182;--tjbg:#e8f3ff}'
			. 'html:not(#tj0):not(#tj1) body a.btn,html:not(#tj0):not(#tj1) body .header-btn a,html:not(#tj0):not(#tj1) body .tj-apply-top,html:not(#tj0):not(#tj1) body .tj-home-more a,html:not(#tj0):not(#tj1) body .tj-like-tg,html:not(#tj0):not(#tj1) body .tj-ms-panel button,'
			. 'html:not(#tj0):not(#tj1) body .tj360-salary-teaser-btn,html:not(#tj0):not(#tj1) body .tj360c .tj360c-filter.is-current,html:not(#tj0):not(#tj1) body a.tj360c-filter.is-current,html:not(#tj0):not(#tj1) body .tj360c-btn,'
			. 'html:not(#tj0):not(#tj1) body .tj-post h2.tj-h .n,html:not(#tj0):not(#tj1) body .tj-step .sn,html:not(#tj0):not(#tj1) body .entry-content .tj-links a:not(.alt),html:not(#tj0):not(#tj1) body .wp-block-search__button,'
			. 'html:not(#tj0):not(#tj1) body a.load_more_jobs,html:not(#tj0):not(#tj1) body button.toggle-btn,html:not(#tj0):not(#tj1) body .tjcn-tab.is-active,html:not(#tj0):not(#tj1) body a#tjcn-tab-india.tjcn-tab[aria-selected=true],html:not(#tj0):not(#tj1) body .tjcn-tab[aria-selected=true],'
			. 'html:not(#tj0):not(#tj1) body .page-numbers.current,html:not(#tj0):not(#tj1) body .tjcn-logo.tjcn-letter,html:not(#tj0):not(#tj1) body .tj360c-tile,html:not(#tj0):not(#tj1) body .tj360-share-bar .tj-btn-share-li'
			. ',html:not(#tj0):not(#tj1) body .menu-wrap .btn-wrap a.btn,html:not(#tj0):not(#tj1) body .tj-elig-chip i'
			. '{background:#0a66c2!important;background-color:#0a66c2!important;border-color:#0a66c2!important;color:#fff!important}'
			. 'html:not(#tj0):not(#tj1) body a.btn:hover,html:not(#tj0):not(#tj1) body .tj-apply-top:hover,html:not(#tj0):not(#tj1) body .tj-home-more a:hover,html:not(#tj0):not(#tj1) body .tj-like-tg:hover,html:not(#tj0):not(#tj1) body .tj360c-btn:hover,html:not(#tj0):not(#tj1) body a.load_more_jobs:hover{background:#004182!important;background-color:#004182!important}'
			. 'html:not(#tj0):not(#tj1) body .job_filters .search_submit input,html:not(#tj0):not(#tj1) body .job_filters .search_submit button,html:not(#tj0):not(#tj1) body .search_jobs input[type=submit],html:not(#tj0):not(#tj1) body #banner-section input[type=submit],html:not(#tj0):not(#tj1) body #banner-section button[type=submit],html:not(#tj0):not(#tj1) body .search_submit input,html:not(#tj0):not(#tj1) body .search_submit button{background-color:#0a66c2!important;border-color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body #tj-progress{background:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body a.load_more_jobs strong,html:not(#tj0):not(#tj1) body a.load_more_jobs span{color:#fff!important}';
	}
	if ( $s >= 8 ) {
		$css .= 'html:not(#tj0):not(#tj1) body .site-title,html:not(#tj0):not(#tj1) body .site-title a,html:not(#tj0):not(#tj1) body .site-title a:visited{color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body span[style*="#059669"],html:not(#tj0):not(#tj1) body strong[style*="#059669"]{color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body #crumbs a,html:not(#tj0):not(#tj1) body #crumbs a span,html:not(#tj0):not(#tj1) body .tj-art-all,html:not(#tj0):not(#tj1) body .tj-art-cat,html:not(#tj0):not(#tj1) body .tj-tool-n,html:not(#tj0):not(#tj1) body .tj-tool-ic,html:not(#tj0):not(#tj1) body .tj-like-h,html:not(#tj0):not(#tj1) body .tj-like-more,'
			. 'html:not(#tj0):not(#tj1) body .tjcn-chip,html:not(#tj0):not(#tj1) body .tjc .v,html:not(#tj0):not(#tj1) body #ih-month,html:not(#tj0):not(#tj1) body .entry-content .tj-links a.alt,html:not(#tj0):not(#tj1) body .tj-av-learn a,html:not(#tj0):not(#tj1) body #primary .tj-note a,html:not(#tj0):not(#tj1) body #primary details a,html:not(#tj0):not(#tj1) body #content .tj-note a,html:not(#tj0):not(#tj1) body #content details a,'
			. 'html:not(#tj0):not(#tj1) body .tj-key>strong,html:not(#tj0):not(#tj1) body .tj-time,html:not(#tj0):not(#tj1) body .tj-say>h3,html:not(#tj0):not(#tj1) body .tjc-links a,html:not(#tj0):not(#tj1) body .widget-area a:not(.wp-element-button),html:not(#tj0):not(#tj1) body #secondary a:not(.wp-element-button),html:not(#tj0):not(#tj1) body .page-numbers:not(.current),'
			. 'html:not(#tj0):not(#tj1) body a[href*="avoltium.in"] span,html:not(#tj0):not(#tj1) body .tjcn-head a,html:not(#tj0):not(#tj1) body a.tj-all,html:not(#tj0):not(#tj1) body .tj-home-news a.tj-all,html:not(#tj0):not(#tj1) body .tjcn-home-head a,html:not(#tj0):not(#tj1) body #tj-from-avoltium a,html:not(#tj0):not(#tj1) body .tjcn-hire-head a,html:not(#tj0):not(#tj1) body .job-manager-pagination a,html:not(#tj0):not(#tj1) body :is(.tj360-pillar-article,.tj360-tools-box,.tj360c-box,.widget,.tj-av-learn) a:not([class]){color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-post .tj-toc a:hover,html:not(#tj0):not(#tj1) body .tj-post .tj-toc li.on a,html:not(#tj0):not(#tj1) body .tj-post .tj-toc li::before{color:#004182!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-say .cp,html:not(#tj0):not(#tj1) body .tj-like-more,html:not(#tj0):not(#tj1) body .tj-tool{border-color:#b6d4f5!important}';
	}
	if ( $s >= 9 ) {
		$css .= 'html:not(#tj0):not(#tj1) body .tj-new,html:not(#tj0):not(#tj1) body span.tj-new,html:not(#tj0):not(#tj1) body .tj360c-chip,html:not(#tj0):not(#tj1) body .tj360-pillar-article div>span[style*="#dcfce7"],html:not(#tj0):not(#tj1) body .tj360-pillar-article div>span[style*="166534"],html:not(#tj0):not(#tj1) body .tj360c-chip.tj-new,html:not(#tj0):not(#tj1) body .tj360c-chip-remote,html:not(#tj0):not(#tj1) body .tjc-tag{background:#e8f3ff!important;color:#004182!important}'
			. 'html:not(#tj0):not(#tj1) body li.job-type,html:not(#tj0):not(#tj1) body .job-type,html:not(#tj0):not(#tj1) body .tj360ps-jt li{color:#004182!important;border-color:#b6d4f5!important;background:#fff!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-tool,html:not(#tj0):not(#tj1) body .tj360-tools-box,html:not(#tj0):not(#tj1) body .tj-like,html:not(#tj0):not(#tj1) body .tjcn-hire,html:not(#tj0):not(#tj1) body .tjcn-chip,html:not(#tj0):not(#tj1) body .tjc-big,html:not(#tj0):not(#tj1) body .tj-key,html:not(#tj0):not(#tj1) body .tj-key li,html:not(#tj0):not(#tj1) body .tj-say,html:not(#tj0):not(#tj1) body .tj-like-more{border-color:#b6d4f5!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-key,html:not(#tj0):not(#tj1) body .tj-say,html:not(#tj0):not(#tj1) body .tjc-note,html:not(#tj0):not(#tj1) body .tj360-pillar-article>div,html:not(#tj0):not(#tj1) body #ih-ctcnote,html:not(#tj0):not(#tj1) body .tj-av-learn{border-left-color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-key,html:not(#tj0):not(#tj1) body .tj-say{background:#f3f8fe!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-tool,html:not(#tj0):not(#tj1) body .tjc-big{background:#f3f8fe!important}'
			. 'html:not(#tj0):not(#tj1) body .tj360-pillar-article table tr,html:not(#tj0):not(#tj1) body .tj360-pillar-article tr{border-color:#b6d4f5!important}'
			. 'html:not(#tj0):not(#tj1) body .tj-key ul li::before,html:not(#tj0):not(#tj1) body .tj-post .tj-key ul li::before{color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body a.skip-link{color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body .site-footer .tj360-foot a,html:not(#tj0):not(#tj1) body .tj360-foot a,html:not(#tj0):not(#tj1) body .tj360-foot-h,html:not(#tj0):not(#tj1) body .tj360-foot-brand a,html:not(#tj0):not(#tj1) body .tj360-foot a:hover,html:not(#tj0):not(#tj1) body .tj360-legal a:hover,html:not(#tj0):not(#tj1) body .tj360-foot a[href*="about"]{color:#70b5f9!important}';
	}
	if ( $s >= 10 ) {
		$css .= 'html:not(#tj0):not(#tj1) body .job_description p>a[href]:not([class]):not([style*="background"]){color:#0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body .job_description a[style*="#166534"],html:not(#tj0):not(#tj1) body .job_description a[style*="#16a34a"]{background:#0a66c2!important;color:#fff!important}'
			. 'html:not(#tj0):not(#tj1) body #banner-section,html:not(#tj0):not(#tj1) body .site-banner{background-image:linear-gradient(135deg,#0f172a 0%,#0a3d73 100%)!important;background-color:#0f172a!important}';
	}
	if ( $s >= 11 ) {
		// Footer in deep blue (Arun picked option 3 from the footer preview, 16 Dec 2026).
		$css .= 'html:not(#tj0):not(#tj1) body .tj360-foot{background:#0a3d73!important;color:#d6e6fb!important;border-top:0!important}'
			. 'html:not(#tj0):not(#tj1) body .tj360-foot p{color:#d6e6fb!important}'
			. 'html:not(#tj0):not(#tj1) body .tj360-foot-name,html:not(#tj0):not(#tj1) body .tj360-foot .tj360-foot-h,html:not(#tj0):not(#tj1) body .tj360-foot-h{color:#ffffff!important}'
			. 'html:not(#tj0):not(#tj1) body .site-footer .tj360-foot a,html:not(#tj0):not(#tj1) body .tj360-foot a{color:#d6e6fb!important}'
			. 'html:not(#tj0):not(#tj1) body .tj360-foot .tj360-foot-brand a,html:not(#tj0):not(#tj1) body .tj360-foot-brand a{color:#ffffff!important;font-weight:600}'
			. 'html:not(#tj0):not(#tj1) body .tj360-foot a:hover,html:not(#tj0):not(#tj1) body .tj360-foot a:focus{color:#ffffff!important;text-decoration:underline!important}';
	}
	if ( $s >= 12 ) {
		$css .= 'html:not(#tj0):not(#tj1) body #colophon .footer-b,html:not(#tj0):not(#tj1) body .tj360-legal{background:#08325f!important;border-top:1px solid #0f4c8a!important;color:#d6e6fb!important}'
			. 'html:not(#tj0):not(#tj1) body #colophon .footer-b a,html:not(#tj0):not(#tj1) body #colophon .footer-b,html:not(#tj0):not(#tj1) body .tj360-legal a{color:#d6e6fb!important}'
			. 'html:not(#tj0):not(#tj1) body .tj360-legal a:hover,html:not(#tj0):not(#tj1) body #colophon .footer-b a:hover{color:#ffffff!important}';
	}
	if ( $s >= 13 ) {
		// Page numbers under the job list, rounded squares (Arun picked A from the preview, 16 Dec 2026).
		$css .= 'html:not(#tj0):not(#tj1) body .job-manager-pagination{margin:28px 0 8px!important;text-align:center!important;border:0!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination ul{display:flex!important;flex-wrap:wrap!important;justify-content:center!important;align-items:center!important;gap:8px!important;margin:0!important;padding:0!important;border:0!important;list-style:none!important;background:transparent!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li{display:block!important;margin:0!important;padding:0!important;border:0!important;background:transparent!important;float:none!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li a,html:not(#tj0):not(#tj1) body .job-manager-pagination li span{display:inline-flex!important;align-items:center!important;justify-content:center!important;min-width:44px!important;height:44px!important;padding:0 12px!important;box-sizing:border-box!important;border-radius:10px!important;font-size:17px!important;font-weight:700!important;line-height:1!important;text-decoration:none!important;box-shadow:none!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li a{background:#ffffff!important;color:#0a66c2!important;border:1px solid #b6d4f5!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li a:hover,html:not(#tj0):not(#tj1) body .job-manager-pagination li a:focus{background:#e8f3ff!important;border-color:#0a66c2!important;color:#004182!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li span.current,html:not(#tj0):not(#tj1) body .job-manager-pagination li .current{background:#0a66c2!important;color:#ffffff!important;border:1px solid #0a66c2!important}'
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li span:not(.current){background:transparent!important;border:0!important;color:#475569!important;min-width:28px!important;padding:0 4px!important}'
			// All widths: show only one page either side of the current page, so middle pages fit one row (browsers without :has show them all).
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li:is(:has(+li+li>.current),:has(+li+li+li>.current),li:has(>.current)+li+li,li:has(>.current)+li+li+li):not(:first-child):not(:nth-child(2)):not(:last-child):not(:nth-last-child(2)):not(:has(>span)):not(:has(+li>.current)):not(li:has(>.current)+li){display:none!important}'
			. '@media(max-width:560px){html:not(#tj0):not(#tj1) body .job-manager-pagination ul{gap:4px!important}html:not(#tj0):not(#tj1) body .job-manager-pagination li a,html:not(#tj0):not(#tj1) body .job-manager-pagination li span{min-width:36px!important;height:38px!important;padding:0 5px!important;font-size:15px!important}html:not(#tj0):not(#tj1) body .job-manager-pagination li span:not(.current){min-width:16px!important;padding:0!important}'
			// Phones: also hide the 2nd and 3rd page next to each gap, so first, last, current, its neighbours, arrows and gaps fit one row.
			. 'html:not(#tj0):not(#tj1) body .job-manager-pagination li:is(:has(+li>span:not(.current)),:has(+li+li>span:not(.current)),li:has(>span:not(.current))+li,li:has(>span:not(.current))+li+li):not(:first-child):not(:nth-child(2)):not(:last-child):not(:nth-last-child(2)):not(:has(>span)):not(:has(+li>.current)):not(li:has(>.current)+li){display:none!important}}';
	}
	if ( $s >= 14 ) {
		// Save as PDF button on the salary tools: its label inherited dark text on the blue fill. Colours only.
		$css .= 'html:not(#tj0):not(#tj1) body .tjp-btn.tjp-main,html:not(#tj0):not(#tj1) body .tjp-btn.tjp-main *{color:#ffffff!important;fill:#ffffff!important}';
	}
	if ( $css ) {
		echo '<style id="tj360-contrast" data-no-optimize="1">' . $css . '</style>' . "\n";
	}
}, 120 );
