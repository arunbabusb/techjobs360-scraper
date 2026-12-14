<?php
/**
 * TJ360 - heading font fix (Arun, 15 Dec 2026: "Font and format to be better").
 *
 * Snippet 206 sets every heading to var(--tj-font-heading) = "Plus Jakarta Sans"
 * at weight 700-800. Its Google Fonts link asks for weights 500-800, but
 * LiteSpeed's "load Google Fonts asynchronously" rewrites the css2 request into
 * the old format, which garbles it: only the 400 face arrives, so browsers fake
 * the bold and headings look smeared and cramped (measured on the live site,
 * stats/tools_ui/before.json). This points the heading font at the visitor's
 * own system font, which has real bold weights and downloads nothing.
 * html:root outranks snippet 206's :root, so load order does not matter.
 * Undo: deactivate this snippet (python site_ops.py heading-font-off).
 */
add_action( 'wp_head', function () {
	echo '<style id="tj360-heading-font" data-no-optimize="1">html:root{--tj-font-heading:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}</style>' . "\n";
}, 99 );
