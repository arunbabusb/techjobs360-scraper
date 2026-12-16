<?php
/**
 * TJ360 - salary tools print sheet (16 Dec 2026, Arun picked "Print sheet, plain").
 * Adds Save as PDF, Print and Copy link with my inputs to the salary tools, and a plain
 * A4 sheet (Arial, black text, grey D9D9D9 table headers) built from the tool's own
 * inputs, results and tables. Loads only on the tool pages in TJ360_PRINT_LIVE.
 * Undo: deactivate this snippet.
 */
if ( ! defined( 'TJ360_PRINT_LIVE' ) ) { define( 'TJ360_PRINT_LIVE', '' ); }

add_action( 'wp_footer', function () {
	if ( ! is_page() ) { return; }
	$slug = get_post_field( 'post_name', get_queried_object_id() );
	if ( ! in_array( $slug, array_map( 'trim', explode( ',', TJ360_PRINT_LIVE ) ), true ) ) { return; }
	echo '<style id="tjp-css">' . <<<'CSS'
.tjp-wrap{margin:0 0 16px}
.tjp-bar{display:flex;flex-wrap:wrap;gap:8px}
.tjp-btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:9px;border:1px solid #b6d4f5;background:#fff;color:#004182;font:600 14px/1 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer}
.tjp-btn:hover{border-color:#0a66c2;background:#f3f8fe}
.tjp-btn:focus-visible{outline:2px solid #0a66c2;outline-offset:2px}
.tjp-btn.tjp-main{background:#0a66c2;border-color:#0a66c2;color:#fff}
.tjp-btn.tjp-main:hover{background:#004182}
.tjp-hint{margin:8px 0 0!important;font-size:13px;color:#475569}
.tjp-hint:empty{display:none}
#tjp-sheet{display:none}
@media print{
@page{size:A4;margin:0}
html.tjp-printing body>*:not(#tjp-sheet){display:none!important}
ins.adsbygoogle,.adsbygoogle,.google-auto-placed,.adsbygoogle-noablate,iframe[id^="aswift"],iframe[id^="google_ads"],iframe[src*="googlesyndication"],div[id^="google_ads"],#google_vignette{display:none!important}
html.tjp-printing{background:#fff!important}
html.tjp-printing body{background:#fff!important;margin:0!important;padding:0!important}
html.tjp-printing #tjp-sheet{display:block!important}
html.tjp-printing #tjp-sheet,html.tjp-printing #tjp-sheet *{visibility:visible!important}
#tjp-sheet{padding:14mm;-webkit-box-decoration-break:clone;box-decoration-break:clone;font-family:Arial,Helvetica,sans-serif;color:#000;font-size:10.5pt;line-height:1.4}
#tjp-sheet *{color:#000!important;background:transparent;box-shadow:none!important}
#tjp-sheet .tjp-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-bottom:1.5pt solid #000;padding:0 0 6pt;margin:0 0 8pt}
#tjp-sheet .tjp-k{margin:0;font-size:8.5pt;letter-spacing:.08em}
#tjp-sheet h1{margin:2pt 0 0;font:700 15pt Arial,Helvetica,sans-serif}
#tjp-sheet .tjp-meta{text-align:right;font-size:8.5pt;white-space:nowrap}
#tjp-sheet .tjp-lead{margin:0 0 8pt;font-size:9pt}
#tjp-sheet h2{margin:12pt 0 4pt;font:700 11pt Arial,Helvetica,sans-serif;break-after:avoid;page-break-after:avoid}
#tjp-sheet table{width:100%;border-collapse:collapse;margin:0 0 4pt}
#tjp-sheet th{background:#D9D9D9!important;-webkit-print-color-adjust:exact;print-color-adjust:exact;border:.75pt solid #000;padding:3pt 5pt;text-align:left;font-weight:700}
#tjp-sheet td{border:.75pt solid #000;padding:3pt 5pt;vertical-align:top}
#tjp-sheet tr{break-inside:avoid;page-break-inside:avoid}
#tjp-sheet ol,#tjp-sheet ul{margin:0 0 4pt;padding-left:16pt}
#tjp-sheet .tjp-foot{display:flex;justify-content:space-between;gap:12px;border-top:.75pt solid #000;margin:14pt 0 0;padding:5pt 0 0;font-size:8pt}
}
CSS
	. "</style>\n<script id=\"tjp-js\">\n" . <<<'JS'
__PRINT_JS__
JS
	. "\n</script>\n";
}, 60 );
