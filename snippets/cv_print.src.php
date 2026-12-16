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
html.tjcv-printing #tj-a4-document{width:auto!important;max-width:none!important;min-height:0!important;margin:0!important;padding:12mm 14mm!important;-webkit-box-decoration-break:clone;box-decoration-break:clone;box-shadow:none!important;border:0!important;border-radius:0!important}
html.tjcv-printing #tj-a4-document *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
html.tjcv-printing #tj-a4-document li,html.tjcv-printing #tj-a4-document p{break-inside:avoid;page-break-inside:avoid}
html.tjcv-printing #tj-a4-document .a4-section-title{break-after:avoid;page-break-after:avoid}
html.tjcv-shot #tj-a4-document{width:210mm!important;margin:12mm auto!important;padding:12mm 14mm!important;box-shadow:0 0 0 1px #cbd5e1!important}
html.tjcv-printing .tjcv-keep::before,html.tjcv-printing .tjcv-keep::after{display:none!important;content:none!important}
html.tjcv-printing .tjcv-keep{outline:0!important}
@media print{@page{size:A4 portrait;margin:0}}
CSS
	. "</style>\n";
	echo '<script id="tjcv-js">' . <<<'JS'
(function(){
  var paper=document.getElementById('tj-a4-document');
  if(!paper){return;}
  // Print guard: while printing, everything except the printed sheet is hidden with an inline
  // "display:none !important". Ads set their own inline "!important" styles and can come back
  // when the page is resized for printing, so a watcher re-hides anything that reappears.
  var pgSaved=[],pgObs=null,pgKeep=null;
  function pgHide(el){
    if(!el||el.tagName==='SCRIPT'||el.tagName==='STYLE'||el.tagName==='LINK'||el===document.head||el===document.body){return;}
    for(var i=0;i<pgSaved.length;i++){if(pgSaved[i][0]===el){if(el.style.getPropertyValue('display')!=='none'||el.style.getPropertyPriority('display')!=='important'){el.style.setProperty('display','none','important');}return;}}
    pgSaved.push([el,el.getAttribute('style')]);el.style.setProperty('display','none','important');
  }
  function pgEnforce(){
    if(!pgKeep){return;}
    var chain=[],n=pgKeep;
    while(n&&n!==document.documentElement){chain.push(n);n=n.parentNode;}
    for(var c=document.documentElement.firstElementChild;c;c=c.nextElementSibling){if(c!==document.body){pgHide(c);}}
    for(var k=0;k<chain.length;k++){var p=chain[k].parentNode;if(!p||p===document.documentElement){continue;}
      for(var s=p.firstElementChild;s;s=s.nextElementSibling){if(s!==chain[k]){pgHide(s);}}}
  }
  function pgStart(keep){
    pgStop();pgKeep=keep;pgEnforce();
    if(window.MutationObserver){pgObs=new MutationObserver(pgEnforce);pgObs.observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:['style','class','hidden']});}
  }
  function pgStop(){
    if(pgObs){pgObs.disconnect();pgObs=null;}
    for(var i=0;i<pgSaved.length;i++){var el=pgSaved[i][0],st=pgSaved[i][1];if(st===null){el.removeAttribute('style');}else{el.setAttribute('style',st);}}
    pgSaved=[];pgKeep=null;
  }
  var keep=[],paperStyle=null;
  function before(){
    var root=document.documentElement;
    if(root.classList.contains('tjcv-printing')){return;}
    keep=[];
    // Theme rules tied to the post id (border, shadow, rounded corners) outrank a class,
    // so the wrappers around the CV are flattened inline and put back afterwards.
    for(var n=paper.parentNode;n&&n!==document.body;n=n.parentNode){
      n.classList.add('tjcv-keep');keep.push([n,n.getAttribute('style')]);
      var f={border:'0',outline:'0','box-shadow':'none','border-radius':'0',background:'#fff',margin:'0',padding:'0','max-width':'none',width:'auto'};
      for(var k in f){n.style.setProperty(k,f[k],'important');}
    }
    paperStyle=paper.getAttribute('style');
    paper.style.setProperty('padding','12mm 14mm','important');paper.style.setProperty('margin','0','important');paper.style.setProperty('border','0','important');paper.style.setProperty('box-shadow','none','important');
    root.classList.add('tjcv-printing');
    pgStart(paper);
  }
  function after(){
    var root=document.documentElement;
    if(!root.classList.contains('tjcv-printing')){return;}
    pgStop();
    if(paperStyle===null){paper.removeAttribute('style');}else{paper.setAttribute('style',paperStyle);}
    for(var j=0;j<keep.length;j++){var m=keep[j][0],st=keep[j][1];m.classList.remove('tjcv-keep');if(st===null){m.removeAttribute('style');}else{m.setAttribute('style',st);}}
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
