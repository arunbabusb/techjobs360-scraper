<?php
/**
 * TJ360 Article Interactivity - career guides only (category Career Guide).
 * Adds, with plain CSS + a small script and no outside libraries:
 *  reading-progress bar, "In this guide" contents list, FAQ as tap-to-open
 *  answers, tickable checklists with a progress count, scrollable tables on
 *  phones, and a "Was this useful?" / share row. Styling for the guide boxes
 *  and pictures lives here too. Undo: deactivate snippet "TJ360 Article Interactivity".
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! function_exists( 'tj360ui_on' ) ) {
function tj360ui_on() { return is_singular( 'post' ) && has_category( 245 ); }

add_action( 'wp_head', function () { if ( ! tj360ui_on() ) { return; } ?>
<style id="tj360-ui-css">
#tj-progress{position:fixed;top:0;left:0;height:4px;width:0;background:#7c3aed;z-index:99999;transition:width .1s}
.tj-key{background:#f5f3ff;border-left:4px solid #7c3aed;padding:14px 18px;border-radius:0 8px 8px 0;margin:20px 0}.tj-key ul{margin:8px 0 0}
.tj-fig{margin:22px 0}.tj-fig img{width:100%;height:auto;border-radius:10px;display:block}.tj-fig figcaption{font-size:13px;color:#64748b;margin-top:6px}
.tj-tablewrap{overflow-x:auto;margin:18px 0}.tj-tablewrap table{width:100%;border-collapse:collapse}
.tj-tablewrap th,.tj-tablewrap td,.tj-post table th,.tj-post table td{border:1px solid #e2e8f0;padding:10px;text-align:left}.tj-post table thead th{background:#f1f5f9}
.tj-toc{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px 18px;margin:20px 0}.tj-toc strong{display:block;margin-bottom:6px}.tj-toc ol{margin:0 0 0 18px;padding:0}.tj-toc a{text-decoration:none}
.tj-faq details{border:1px solid #e2e8f0;border-radius:8px;margin:8px 0;padding:0 14px;background:#fff}.tj-faq summary{cursor:pointer;font-weight:600;padding:12px 0;list-style:none}.tj-faq summary::before{content:"+";display:inline-block;width:20px;color:#7c3aed;font-weight:700}.tj-faq details[open] summary::before{content:"\2212"}.tj-faq details p{margin:0 0 12px}
.tj-check li{list-style:none;margin-left:-20px;padding:4px 0}.tj-check input{margin-right:8px;transform:scale(1.2);accent-color:#7c3aed}.tj-check li.done{color:#64748b;text-decoration:line-through}
.tj-count{font-size:14px;color:#6d28d9;font-weight:600;margin:0 0 6px}
.tj-actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:28px 0 8px;padding:14px 16px;border:1px solid #e2e8f0;border-radius:10px;background:#f8fafc}
.tj-actions button{border:1px solid #7c3aed;background:#fff;color:#6d28d9;border-radius:20px;padding:8px 16px;font-size:15px;cursor:pointer}.tj-actions button:hover,.tj-actions button.on{background:#7c3aed;color:#fff}
</style>
<?php } );

add_action( 'wp_footer', function () { if ( ! tj360ui_on() ) { return; } ?>
<script id="tj360-ui-js">
(function(){try{
var c=document.querySelector('.td-post-content,.tdb_single_content .tdb-block-inner,.entry-content,.post-content,article');
if(!c||c.dataset.tjui){return;} c.dataset.tjui=1; c.classList.add('tj-post');
var bar=document.createElement('div');bar.id='tj-progress';document.body.appendChild(bar);
function prog(){var r=c.getBoundingClientRect(),t=r.height-window.innerHeight*0.6;var p=Math.min(1,Math.max(0,(-r.top)/Math.max(t,1)));bar.style.width=(p*100)+'%';}
window.addEventListener('scroll',prog,{passive:true});prog();
var key='tj:'+location.pathname;function get(k){try{return localStorage.getItem(k)}catch(e){return null}}function set(k,v){try{localStorage.setItem(k,v)}catch(e){}}
var h2s=[].slice.call(c.querySelectorAll('h2'));
// tables scroll on phones
[].forEach.call(c.querySelectorAll('table'),function(t){if(t.parentNode.className!=='tj-tablewrap'){var w=document.createElement('div');w.className='tj-tablewrap';t.parentNode.insertBefore(w,t);w.appendChild(t);}});
// contents list
var heads=h2s.filter(function(h){return !/^faq/i.test(h.textContent.trim());});
if(heads.length>=3){var toc=document.createElement('nav');toc.className='tj-toc';toc.innerHTML='<strong>In this guide</strong><ol></ol>';var ol=toc.querySelector('ol');
heads.forEach(function(h,i){h.id=h.id||('sec'+(i+1));var li=document.createElement('li'),a=document.createElement('a');a.href='#'+h.id;a.textContent=h.textContent;li.appendChild(a);ol.appendChild(li);});
var anchor=c.querySelector('.tj-key');if(anchor&&anchor.nextSibling){anchor.parentNode.insertBefore(toc,anchor.nextSibling);}else{h2s[0].parentNode.insertBefore(toc,h2s[0]);}}
// FAQ accordion
h2s.forEach(function(h){if(!/^faq/i.test(h.textContent.trim())){return;}
var box=document.createElement('div');box.className='tj-faq';h.parentNode.insertBefore(box,h.nextSibling);
var n=box.nextSibling,cur=null;
while(n){var nx=n.nextSibling;if(n.nodeType===1&&n.tagName==='H2'){break;}
if(n.nodeType===1&&n.tagName==='H3'){cur=document.createElement('details');var s=document.createElement('summary');s.textContent=n.textContent;cur.appendChild(s);box.appendChild(cur);n.parentNode.removeChild(n);}
else if(cur&&n.nodeType===1){cur.appendChild(n);}
n=nx;}});
// checklists
var idx=0;h2s.forEach(function(h){if(!/checklist|step|plan|week|prepare|action|routine|schedule|roadmap/i.test(h.textContent)){return;}
var n=h.nextSibling;while(n&&!(n.nodeType===1&&n.tagName==='H2')){if(n.nodeType===1&&n.tagName==='UL'&&!n.closest('.tj-key,.tj-toc,.tj-faq')){(function(ul,i){var items=[].slice.call(ul.children).filter(function(x){return x.tagName==='LI'});if(items.length<3){return;}
ul.classList.add('tj-check');var cnt=document.createElement('p');cnt.className='tj-count';ul.parentNode.insertBefore(cnt,ul);var saved=(get(key+':c'+i)||'').split(',');
items.forEach(function(li,j){var cb=document.createElement('input');cb.type='checkbox';cb.checked=saved.indexOf(String(j))>-1;li.insertBefore(cb,li.firstChild);if(cb.checked){li.className='done';}
cb.addEventListener('change',function(){li.className=cb.checked?'done':'';upd();});});
function upd(){var d=[];items.forEach(function(li,j){if(li.firstChild.checked){d.push(j);}});cnt.textContent='Your progress: '+d.length+' of '+items.length+' done';set(key+':c'+i,d.join(','));}upd();})(n,idx++);}
n=n.nextSibling;}});
// useful + share
var a=document.createElement('div');a.className='tj-actions';a.innerHTML='<span><strong>Was this guide useful?</strong></span><button type="button" data-v="yes">Yes</button><button type="button" data-v="no">Not really</button><button type="button" data-s="1">Share</button><span class="tj-msg"></span>';
var msg=a.querySelector('.tj-msg'),v=get(key+':v');if(v){msg.textContent='Thanks for your feedback.';}
a.addEventListener('click',function(e){var b=e.target.closest('button');if(!b){return;}
if(b.dataset.s){if(navigator.share){navigator.share({title:document.title,url:location.href}).catch(function(){});}else if(navigator.clipboard){navigator.clipboard.writeText(location.href);msg.textContent='Link copied.';}return;}
set(key+':v',b.dataset.v);[].forEach.call(a.querySelectorAll('button[data-v]'),function(x){x.classList.toggle('on',x===b)});msg.textContent=b.dataset.v==='yes'?'Great, glad it helped. Browse open jobs at /jobs/.':'Thanks. Tell us what was missing: hello@techjobs360.com';});
c.appendChild(a);
}catch(e){}})();
</script>
<?php } );
}
