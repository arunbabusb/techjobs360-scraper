<?php
/**
 * TJ360 - CV builder: preview below the form, clean A4 PDF (Arun, 16 Dec 2026).
 * Screen: the live CV preview moves below the form at full A4 width, so it is easy to read.
 * Print / Save as PDF: only the CV itself is printed on A4. The site header, menu, footer,
 * ads, form and buttons are all left out.
 * TJ360_CV_MODE: 'preview' = only on /cv-builder/?cvnew=1 (for Arun to try first),
 * 'live' = for everyone. Undo: deactivate this snippet.
 */
if ( ! defined( 'TJ360_CV_MODE' ) ) { define( 'TJ360_CV_MODE', 'preview' ); }

add_action( 'wp_footer', function () {
	if ( ! is_page( 'cv-builder' ) ) { return; }
	if ( 'live' !== TJ360_CV_MODE && empty( $_GET['cvnew'] ) ) { return; }
	$show_print = ! empty( $_GET['cvprint'] );
	echo '<style id="tjcv-css">' . <<<'CSS'
#tj-cv-suite .tj-workspace-grid{grid-template-columns:1fr!important}
#tj-cv-suite .tj-preview-panel{position:static!important}
#tj-cv-suite .tj-a4-paper-wrapper{padding:24px!important}
#tj-cv-suite #tj-a4-document{width:210mm!important;max-width:100%!important;min-height:297mm!important;margin:0 auto!important;padding:16mm 15mm!important}
#tj-cv-suite #tj-a4-document p,#tj-cv-suite #tj-a4-document li{font-size:inherit!important;line-height:1.5!important}
#tj-cv-suite #tj-a4-document p{margin:0 0 6px!important}
#tj-cv-suite #tj-a4-document ul{margin:4px 0 8px 18px!important;padding:0!important}
#tj-cv-suite #tj-a4-document li{margin:0 0 3px!important;padding:0!important}
@media (max-width:820px){#tj-cv-suite .tj-a4-paper-wrapper{padding:10px!important}#tj-cv-suite #tj-a4-document{min-height:0!important;padding:22px 18px!important}}
html.tjcv-printing,html.tjcv-printing body{background:#fff!important}
html.tjcv-printing body{margin:0!important;padding:0!important}
html.tjcv-printing .tjcv-keep{display:block!important;visibility:visible!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;background:#fff!important;max-width:none!important;width:auto!important;min-height:0!important;position:static!important;overflow:visible!important;transform:none!important}
html.tjcv-printing #tj-a4-document,html.tjcv-printing #tj-a4-document *{visibility:visible!important}
html.tjcv-printing #tj-a4-document{width:auto!important;max-width:none!important;min-height:0!important;margin:0!important;padding:0!important;box-shadow:none!important;border:0!important;border-radius:0!important}
html.tjcv-printing #tj-a4-document *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
html.tjcv-printing #tj-a4-document li,html.tjcv-printing #tj-a4-document p{break-inside:avoid;page-break-inside:avoid}
html.tjcv-printing #tj-a4-document .a4-section-title{break-after:avoid;page-break-after:avoid}
html.tjcv-shot #tj-a4-document{width:210mm!important;margin:12mm auto!important;padding:12mm 14mm!important;box-shadow:0 0 0 1px #cbd5e1!important}
@media print{@page{size:A4 portrait;margin:12mm 14mm}}
CSS
	. "</style>\n";
	echo '<script id="tjcv-js">' . <<<'JS'
(function(){
  var paper=document.getElementById('tj-a4-document');
  if(!paper){return;}
  var saved=[],keep=[];
  function hide(el){saved.push([el,el.getAttribute('style')]);el.style.setProperty('display','none','important');}
  function before(){
    var root=document.documentElement;
    if(root.classList.contains('tjcv-printing')){return;}
    saved=[];keep=[];
    var node=paper;
    while(node&&node!==document.body){
      var p=node.parentNode;if(!p){break;}
      for(var c=p.firstElementChild;c;c=c.nextElementSibling){if(c!==node){hide(c);}}
      if(node!==paper){node.classList.add('tjcv-keep');keep.push(node);}
      node=p;
    }
    root.classList.add('tjcv-printing');
  }
  function after(){
    var root=document.documentElement;
    if(!root.classList.contains('tjcv-printing')){return;}
    for(var i=0;i<saved.length;i++){var el=saved[i][0],st=saved[i][1];if(st===null){el.removeAttribute('style');}else{el.setAttribute('style',st);}}
    for(var j=0;j<keep.length;j++){keep[j].classList.remove('tjcv-keep');}
    root.classList.remove('tjcv-printing','tjcv-shot');
  }
  window.addEventListener('beforeprint',before);
  window.addEventListener('afterprint',after);
  if(window.matchMedia){var mq=window.matchMedia('print');var f=function(e){if(e.matches){before();}else{after();}};if(mq.addEventListener){mq.addEventListener('change',f);}else if(mq.addListener){mq.addListener(f);}}
  window.tjcvPrintView=function(){before();document.documentElement.classList.add('tjcv-shot');};
  window.tjcvPrintViewOff=after;
})();
JS
	. ( $show_print ? "\nwindow.addEventListener('load',function(){if(window.tjcvPrintView){window.tjcvPrintView();}});" : '' )
	. "</script>\n";
}, 60 );
