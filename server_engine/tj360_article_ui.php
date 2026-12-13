<?php
/**
 * TJ360 Article Interactivity v2.0 - career guides only (category Career Guide).
 * Plain CSS + one small script, no outside libraries. Works on every guide already
 * published and every new one, without rewriting the posts:
 *  - reading-progress bar, reading time, text-size buttons
 *  - "In this guide" contents list plus a floating "section x of y" pill that opens it
 *  - key points as a tick-list summary card
 *  - sub-sections (h3) as cards; "Step 1 ... (8-10 Minutes)" as numbered steps with a
 *    time chip; "Script ..." sections as say-this cards with a Copy button;
 *    "Scenario ..." as scenario cards
 *  - "Common mistakes" lists with cross marks, tables as cards on phones
 *  - FAQ as tap-to-open answers, tickable checklists with a progress count
 *  - topic tools: capacity estimator (system design), ATS keyword checker (CV),
 *    offer hike checker (offers / pay), and links to the matching free calculators
 *  - "Was this useful?" / share row
 * Undo: deactivate snippet "TJ360 Article Interactivity".
 */
if ( ! defined( 'ABSPATH' ) ) { return; }
if ( ! function_exists( 'tj360ui_on' ) ) {
function tj360ui_on() { return is_singular( 'post' ) && has_category( 245 ); }

add_action( 'wp_head', function () { if ( ! tj360ui_on() ) { return; } ?>
<style id="tj360-ui-css">
#tj-progress{position:fixed;top:0;left:0;height:4px;width:0;background:#16a34a;z-index:99999;transition:width .1s}
.tj-post{--tjv:#16a34a;--tjv2:#15803d;--tjbg:#f0fdf4;--tjline:#e2e8f0;--tjmut:#64748b;font-size:var(--tjfs,17px);line-height:1.75}
.tj-post p,.tj-post li{font-size:inherit}
.tj-meta{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 0 18px;font-size:14px;color:var(--tjmut)}
.tj-meta .chip{background:#f1f5f9;border-radius:999px;padding:4px 12px}
.tj-meta .sz{margin-left:auto;display:flex;gap:6px}
.tj-meta .sz button{border:1px solid var(--tjline);background:#fff;border-radius:8px;min-width:40px;min-height:36px;cursor:pointer;font-weight:700;color:#334155}
.tj-key{background:var(--tjbg);border:1px solid #bbf7d0;border-left:4px solid var(--tjv);padding:16px 18px;border-radius:12px;margin:20px 0}
.tj-key>strong{display:block;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--tjv2)}
.tj-post .tj-key ul{margin:10px 0 0!important;padding:0!important}.tj-post .tj-key li{list-style:none!important;position:relative;padding:6px 0 6px 30px!important;border-top:1px dashed #bbf7d0}.tj-key li:first-child{border-top:0}
html body .site-main .entry-content .tj-key ul li::before,html body .tj-post .tj-key ul li::before{content:"\2713"!important;display:block!important;position:absolute;left:0;top:7px;width:20px;height:20px;color:var(--tjv)!important;font-size:17px;line-height:20px;text-align:center;font-weight:900}
.tj-fig{margin:22px 0}.tj-fig img{width:100%;height:auto;border-radius:10px;display:block}.tj-fig figcaption{font-size:13px;color:var(--tjmut);margin-top:6px}
.tj-tablewrap{overflow-x:auto;margin:18px 0;border:1px solid var(--tjline);border-radius:10px}.tj-tablewrap table{width:100%;border-collapse:collapse;margin:0}
.tj-tablewrap th,.tj-tablewrap td,.tj-post table th,.tj-post table td{border:1px solid var(--tjline);padding:10px;text-align:left;vertical-align:top}.tj-post table thead th{background:#f1f5f9}
.tj-toc{background:#f8fafc;border:1px solid var(--tjline);border-radius:12px;padding:14px 18px;margin:20px 0}.tj-toc strong{display:block;margin-bottom:6px}
.tj-toc ol{margin:0;padding:0;counter-reset:t}.tj-post .tj-toc li{list-style:none!important;counter-increment:t;padding:5px 0 5px 36px!important;position:relative}
.tj-post .tj-toc li::before,#tj-sheet .tj-toc li::before{content:counter(t,decimal-leading-zero);display:block;position:absolute;left:0;top:6px;font:700 12px/1 ui-monospace,Menlo,monospace;color:var(--tjv2);background:var(--tjbg);border-radius:6px;padding:4px 5px}
.tj-toc a{text-decoration:none!important;color:#1e293b!important}.tj-toc a:hover,.tj-toc li.on a{color:var(--tjv2);text-decoration:underline}
.tj-post h2.tj-h{display:flex;gap:12px;align-items:baseline;scroll-margin-top:70px}
.tj-post h2.tj-h .n{flex:none;font:700 13px/1 ui-monospace,Menlo,monospace;color:#fff;background:var(--tjv);border-radius:7px;padding:6px 7px;transform:translateY(-3px)}
.tj-post h3{scroll-margin-top:70px}
.tj-card{border:1px solid var(--tjline);border-radius:12px;padding:4px 18px 6px;margin:16px 0;background:#fff;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.tj-card>h3{margin:14px 0 8px}
.tj-step{position:relative;padding-left:62px}
.tj-step .sn{position:absolute;left:16px;top:16px;width:34px;height:34px;border-radius:50%;background:var(--tjv);color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center}
.tj-step:not(:last-of-type)::after{content:"";position:absolute;left:32px;top:54px;bottom:-18px;width:2px;background:#bbf7d0}
.tj-time{display:inline-block;font-size:13px;font-weight:600;color:var(--tjv2);background:var(--tjbg);border-radius:999px;padding:3px 10px;margin:0 0 6px}
.tj-say{background:var(--tjbg);border:1px solid #bbf7d0;border-left:4px solid var(--tjv);position:relative}
.tj-say::before{content:"\201C";position:absolute;right:14px;top:-6px;font:700 64px/1 Georgia,serif;color:#86efac}
.tj-say>h3{color:var(--tjv2)!important;font-size:14px;letter-spacing:.06em;text-transform:uppercase}
.tj-post .tj-say p{font-style:italic;font-size:1.02em}
.tj-say .cp{border:1px solid var(--tjv);background:#fff;color:var(--tjv2);border-radius:8px;padding:6px 12px;margin:0 0 12px;cursor:pointer;font-size:14px}
.tj-scn{border-left:4px solid #0ea5e9}
.tj-scn>h3::before{content:"Scenario";display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#0369a1}
.tj-post .tj-bad li{list-style:none!important;position:relative;padding-left:30px!important;margin:8px 0}
html body .site-main .entry-content ul.tj-bad li::before,html body .tj-post ul.tj-bad li::before{content:"\2715"!important;display:block!important;background-image:none!important;position:absolute;left:0;top:3px;width:20px;height:20px;border-radius:50%;background-color:#fee2e2!important;color:#b91c1c;font-size:12px;line-height:20px;text-align:center;font-weight:800}
.tj-post code{background:#f1f5f9;border-radius:5px;padding:1px 6px;font-size:.9em;color:#0f172a}
.tj-faq details{border:1px solid var(--tjline);border-radius:10px;margin:8px 0;padding:0 14px;background:#fff}.tj-faq summary{cursor:pointer;font-weight:600;padding:12px 0;list-style:none}.tj-faq summary::-webkit-details-marker{display:none}.tj-faq summary::before{content:"+";display:inline-block;width:20px;color:var(--tjv);font-weight:700}.tj-faq details[open] summary::before{content:"\2212"}.tj-faq details p{margin:0 0 12px}
.tj-check li{list-style:none;margin-left:-20px;padding:4px 0}.tj-check input{margin-right:8px;transform:scale(1.2);accent-color:var(--tjv)}.tj-check li.done{color:var(--tjmut);text-decoration:line-through}
.tj-count{font-size:14px;color:var(--tjv2);font-weight:600;margin:0 0 6px}
.tj-tool{border:2px solid var(--tjv);border-radius:14px;padding:16px 18px;margin:26px 0;background:linear-gradient(180deg,#f0fdf4,#fff)}
.tj-tool h3{margin:0 0 4px}.tj-tool .sub{margin:0 0 12px;color:var(--tjmut);font-size:15px}
.tj-tool .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.tj-tool label{display:block;font-size:13px;font-weight:600;color:#334155}
.tj-tool input,.tj-tool textarea{width:100%;box-sizing:border-box;border:1px solid #cbd5e1;border-radius:8px;padding:9px 10px;font-size:16px;margin-top:4px;background:#fff}
.tj-tool textarea{min-height:110px;font-size:14px}
.tj-out{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:14px 0 8px}
.tj-out div{background:#fff;border:1px solid #bbf7d0;border-radius:10px;padding:10px 12px}.tj-out b{display:block;font-size:20px;color:#0f172a}.tj-out span{font-size:13px;color:var(--tjmut)}
.tj-work{font-size:14px;color:#334155;margin:6px 0 0}.tj-work summary{cursor:pointer;font-weight:600;color:var(--tjv2)}
.tj-kw{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.tj-kw span{border-radius:999px;padding:3px 10px;font-size:13px}.tj-kw .y{background:#dcfce7;color:#166534}.tj-kw .n{background:#fee2e2;color:#991b1b}
.tj-tool .btn,.tj-links a{display:inline-block;background:var(--tjv);color:#fff!important;border:0;border-radius:10px;padding:10px 16px;font-weight:600;text-decoration:none!important;cursor:pointer;font-size:15px}
.tj-links{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}.tj-links a.alt{background:#fff;color:var(--tjv2)!important;border:1px solid var(--tjv)}
#tj-pill{position:fixed;left:50%;top:10px;transform:translate(-50%,-90px);z-index:9998;max-width:min(92vw,520px);background:#0f172a!important;color:#fff!important;border:0;font-weight:600;border-radius:999px;padding:10px 18px;font-size:14px;box-shadow:0 6px 20px rgba(0,0,0,.25);transition:transform .25s;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;cursor:pointer}
#tj-pill.show{transform:translate(-50%,0)}
#tj-sheet{position:fixed;inset:0;z-index:99998;background:rgba(15,23,42,.5);display:none}
#tj-sheet.open{display:block}
#tj-sheet .in{position:absolute;left:0;right:0;bottom:0;max-height:75vh;overflow:auto;background:#fff;border-radius:16px 16px 0 0;padding:16px 18px 24px}
#tj-sheet .tj-toc{margin:0;border:0;background:#fff;padding:0}
#tj-sheet .x{float:right;border:0;background:#f1f5f9;border-radius:8px;padding:6px 12px;cursor:pointer}
.tj-actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:28px 0 8px;padding:14px 16px;border:1px solid var(--tjline);border-radius:10px;background:#f8fafc}
.tj-actions button{border:1px solid var(--tjv);background:#fff;color:var(--tjv2);border-radius:20px;padding:8px 16px;font-size:15px;cursor:pointer}.tj-actions button:hover,.tj-actions button.on{background:var(--tjv);color:#fff}
@media (min-width:900px){#tj-sheet .in{left:auto;right:24px;bottom:70px;width:420px;border-radius:16px}}
@media (max-width:640px){
 .tj-post{font-size:var(--tjfs,16.5px)}
 .tj-card{padding:2px 14px 4px}.tj-step{padding-left:54px}.tj-step .sn{left:12px;width:30px;height:30px}.tj-step:not(:last-of-type)::after{left:26px}
 .tj-tablewrap.cards{border:0;overflow:visible}
 .tj-tablewrap.cards table,.tj-tablewrap.cards tbody,.tj-tablewrap.cards tr,.tj-tablewrap.cards td{display:block;width:100%;box-sizing:border-box}
 .tj-tablewrap.cards thead{display:none}
 .tj-tablewrap.cards tr{border:1px solid var(--tjline);border-radius:12px;margin:0 0 12px;padding:6px 12px;background:#fff}
 .tj-tablewrap.cards td{border:0;border-top:1px dashed var(--tjline);padding:8px 0}.tj-tablewrap.cards td:first-child{border-top:0;font-weight:700;font-size:1.05em}
 .tj-tablewrap.cards td[data-l]:not(:first-child)::before{content:attr(data-l);display:block;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--tjv2);font-weight:600}
}
@media print{#tj-progress,#tj-pill,#tj-sheet,.tj-actions,.tj-meta .sz{display:none!important}}
</style>
<?php } );

add_action( 'wp_footer', function () { if ( ! tj360ui_on() ) { return; } ?>
<script id="tj360-ui-js" data-v="2.0">
(function(){try{
var c=document.querySelector('.td-post-content,.tdb_single_content .tdb-block-inner,.entry-content,.post-content,article');
if(!c||c.dataset.tjui){return;} c.dataset.tjui=1; c.classList.add('tj-post');
function el(t,cl,h){var e=document.createElement(t);if(cl){e.className=cl;}if(h!=null){e.innerHTML=h;}return e;}
function txt(n){return (n.textContent||'').replace(/\s+/g,' ').trim();}
function after(ref,n){ref.parentNode.insertBefore(n,ref.nextSibling);}
var key='tj:'+location.pathname;function get(k){try{return localStorage.getItem(k)}catch(e){return null}}function set(k,v){try{localStorage.setItem(k,v)}catch(e){}}
var slug=location.pathname.toLowerCase(),title=(document.title||'').toLowerCase();
function about(re){return re.test(slug)||re.test(title);}
var bar=el('div');bar.id='tj-progress';document.body.appendChild(bar);
var h2s=[].slice.call(c.querySelectorAll('h2')).filter(function(h){return !h.closest('.tj-tool,.sharedaddy,nav')&&txt(h);});
var isFaq=function(h){return /^(faq|frequently asked)/i.test(txt(h));};
var heads=h2s.filter(function(h){return !isFaq(h)&&!/table of contents/i.test(txt(h));});

// reading time + text size
var words=txt(c).split(' ').length,mins=Math.max(1,Math.round(words/220));
var meta=el('div','tj-meta','<span class="chip">&#128337; '+mins+' min read</span>'+(heads.length?'<span class="chip">'+heads.length+' sections</span>':'')+'<span class="sz"><button type="button" data-z="-1" aria-label="Smaller text">A&minus;</button><button type="button" data-z="1" aria-label="Larger text">A+</button></span>');
c.insertBefore(meta,c.firstElementChild&&c.firstElementChild.tagName==='STYLE'?c.firstElementChild.nextSibling:c.firstChild);
var fs=parseFloat(get('tj:fs'))||0;function applyFs(){c.style.setProperty('--tjfs',fs?(16.5+fs)+'px':'');}applyFs();
meta.addEventListener('click',function(e){var b=e.target.closest('button[data-z]');if(!b){return;}fs=Math.max(-2,Math.min(5,fs+Number(b.dataset.z)*1.5));set('tj:fs',fs);applyFs();});

// numbered section headings
heads.forEach(function(h,i){h.id=h.id||('sec'+(i+1));if(!h.querySelector('.n')){h.classList.add('tj-h');h.insertBefore(el('span','n',(i<9?'0':'')+(i+1)),h.firstChild);}});

// tables: scroll on desktop, cards on phones
[].forEach.call(c.querySelectorAll('table'),function(t){var w=t.parentNode;if(w.className.indexOf('tj-tablewrap')<0){w=el('div','tj-tablewrap');t.parentNode.insertBefore(w,t);w.appendChild(t);}
var hs=[].map.call(t.querySelectorAll('thead th, tr:first-child th'),txt);if(hs.length>=2){w.classList.add('cards');[].forEach.call(t.querySelectorAll('tbody tr'),function(r){[].forEach.call(r.children,function(td,j){if(hs[j]){td.setAttribute('data-l',hs[j]);}});});}});

// contents list
var toc=null;if(heads.length>=3){toc=el('nav','tj-toc','<strong>In this guide</strong><ol></ol>');toc.setAttribute('aria-label','In this guide');var ol=toc.querySelector('ol');
heads.forEach(function(h){var li=el('li'),a=el('a');a.href='#'+h.id;a.textContent=txt(h).replace(/^\d+\s*/,'');li.appendChild(a);ol.appendChild(li);});
var oldToc=[].filter.call(c.querySelectorAll('h2,h3'),function(h){return /table of contents/i.test(txt(h));})[0];
var anchor=c.querySelector('.tj-key');if(!oldToc){if(anchor){after(anchor,toc);}else{heads[0].parentNode.insertBefore(toc,heads[0]);}}else{toc=null;}}

// sub-sections as cards: steps, scripts, scenarios
h2s.forEach(function(h){if(isFaq(h)){return;}var n=h.nextElementSibling,cur=null,cards=[];
while(n&&n.tagName!=='H2'){var nx=n.nextElementSibling;
if(n.tagName==='H3'&&!/table of contents/i.test(txt(n))&&!n.closest('.tj-tool')){cur=el('div','tj-card');n.parentNode.insertBefore(cur,n);cur.appendChild(n);cards.push(cur);
var t=txt(n),m=t.match(/^step\s*(\d+)\s*[:.\-–]?\s*(.*)$/i);
if(m){cur.classList.add('tj-step');var sn=el('span','sn',m[1]);cur.insertBefore(sn,n);var tm=m[2].match(/\(([^)]*\b(min|minute|minutes|hour|hours|day|days|week|weeks)\b[^)]*)\)\s*$/i);
n.textContent=m[2].replace(/\s*\([^)]*\)\s*$/,'')||t;if(tm){after(n,el('span','tj-time','&#9201; '+tm[1]));}}
else if(/^script\b/i.test(t)){cur.classList.add('tj-say');n.textContent=t.replace(/^script\s*(for|:)?\s*/i,'Say this: ');}
else if(/^scenario\s*\d*/i.test(t)){cur.classList.add('tj-scn');n.textContent=t.replace(/^scenario\s*\d*\s*[:.\-–]?\s*/i,'');}}
else if(cur&&!(n.classList&&(n.classList.contains('tj-tool')||/adsbygoogle|tj-ad|advert/i.test(n.className+' '+n.innerHTML.slice(0,200))))){cur.appendChild(n);}
else if(cur){cur=null;}
n=nx;}
if(cards.length===1&&!/tj-step|tj-say|tj-scn/.test(cards[0].className)){cards[0].classList.add('solo');}});
// script cards get a copy button
[].forEach.call(c.querySelectorAll('.tj-say'),function(s){var ps=[].filter.call(s.querySelectorAll('p'),function(p){return txt(p);});if(!ps.length){return;}var b=el('button','cp','Copy script');b.type='button';s.appendChild(b);
b.addEventListener('click',function(){var t=ps.map(txt).join('\n');if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy script'},1500);});}});});

// mistakes lists
h2s.forEach(function(h){if(!/mistake|avoid|pitfall|red flag|don.t/i.test(txt(h))){return;}var n=h.nextElementSibling;while(n&&n.tagName!=='H2'){if(n.tagName==='UL'){n.classList.add('tj-bad');}n=n.nextElementSibling;}});

// FAQ accordion
h2s.forEach(function(h){if(!isFaq(h)){return;}
var box=el('div','tj-faq');after(h,box);var n=box.nextSibling,cur=null;
while(n){var nx=n.nextSibling;if(n.nodeType===1&&n.tagName==='H2'){break;}
if(n.nodeType===1&&n.tagName==='H3'){cur=el('details');var s=el('summary');s.textContent=txt(n);cur.appendChild(s);box.appendChild(cur);n.parentNode.removeChild(n);}
else if(cur&&n.nodeType===1){cur.appendChild(n);}
n=nx;}});

// checklists
var idx=0;h2s.forEach(function(h){if(!/checklist|step|plan|week|prepare|action|routine|schedule|roadmap|day/i.test(txt(h))){return;}
var n=h.nextSibling;while(n&&!(n.nodeType===1&&n.tagName==='H2')){if(n.nodeType===1&&n.tagName==='UL'&&!n.closest('.tj-key,.tj-toc,.tj-faq')&&!n.classList.contains('tj-bad')){(function(ul,i){var items=[].slice.call(ul.children).filter(function(x){return x.tagName==='LI'});if(items.length<3){return;}
ul.classList.add('tj-check');var cnt=el('p','tj-count');ul.parentNode.insertBefore(cnt,ul);var saved=(get(key+':c'+i)||'').split(',');
items.forEach(function(li,j){var cb=el('input');cb.type='checkbox';cb.setAttribute('aria-label','Done');cb.checked=saved.indexOf(String(j))>-1;li.insertBefore(cb,li.firstChild);if(cb.checked){li.className='done';}
cb.addEventListener('change',function(){li.className=cb.checked?'done':'';upd();});});
function upd(){var d=[];items.forEach(function(li,j){if(li.firstChild.checked){d.push(j);}});cnt.textContent='Your progress: '+d.length+' of '+items.length+' done';set(key+':c'+i,d.join(','));}upd();})(n,idx++);}
n=n.nextSibling;}});

// ---- topic tools ----
function num(v){v=parseFloat(String(v).replace(/,/g,''));return isFinite(v)?v:0;}
function fmt(x,d){if(!isFinite(x)){return '-';}return x.toLocaleString('en-IN',{maximumFractionDigits:d==null?(x<10?2:0):d});}
function bytes(b){var u=['B','KB','MB','GB','TB','PB'],i=0;while(b>=1000&&i<u.length-1){b/=1000;i++;}return fmt(b,b<10?2:1)+' '+u[i];}
var faqBox=c.querySelector('.tj-faq'),place=faqBox?faqBox.previousElementSibling:null;
function addTool(node){if(place&&place.tagName==='H2'){place.parentNode.insertBefore(node,place);}else{var act=c.querySelector('.tj-actions');c.appendChild(node);}}
function links(arr){var d=el('div','tj-links');arr.forEach(function(a,i){var x=el('a',i?'alt':'',a[0]);x.href=a[1];d.appendChild(x);});return d;}

if(about(/system[- ]design/)){
var t=el('div','tj-tool','<h3>Try it: back-of-the-envelope estimator</h3><p class="sub">Interviewers expect quick capacity maths in step 1. Change the numbers and watch the load and storage update.</p>'+
'<div class="grid"><label>New items written per day<input inputmode="numeric" data-k="w" value="3,300,000"></label><label>Reads per write<input inputmode="decimal" data-k="r" value="10"></label><label>Average item size (bytes)<input inputmode="numeric" data-k="s" value="500"></label><label>Keep data for (years)<input inputmode="decimal" data-k="y" value="5"></label><label>Peak traffic multiple<input inputmode="decimal" data-k="p" value="3"></label></div>'+
'<div class="tj-out"></div><details class="tj-work"><summary>Show the working</summary><div class="wk"></div></details>');
addTool(t);var o=t.querySelector('.tj-out'),wk=t.querySelector('.wk');
var calc=function(){var v={};[].forEach.call(t.querySelectorAll('input'),function(i){v[i.dataset.k]=num(i.value);});
var wq=v.w/86400,rq=wq*v.r,st=v.w*365*v.y*v.s,bw=rq*v.p*v.s;
o.innerHTML='<div><b>'+fmt(wq)+'</b><span>writes / second (average)</span></div><div><b>'+fmt(rq)+'</b><span>reads / second (average)</span></div><div><b>'+fmt(rq*v.p)+'</b><span>reads / second at peak</span></div><div><b>'+bytes(st)+'</b><span>storage over '+fmt(v.y,1)+' years</span></div><div><b>'+bytes(bw)+'/s</b><span>read bandwidth at peak</span></div>';
wk.innerHTML='<p>Writes/s = '+fmt(v.w,0)+' &divide; 86,400 s = <b>'+fmt(wq)+'</b></p><p>Reads/s = '+fmt(wq)+' &times; '+fmt(v.r,1)+' = <b>'+fmt(rq)+'</b>; at peak &times; '+fmt(v.p,1)+' = <b>'+fmt(rq*v.p)+'</b></p><p>Storage = '+fmt(v.w,0)+' &times; 365 &times; '+fmt(v.y,1)+' years &times; '+fmt(v.s,0)+' B = <b>'+bytes(st)+'</b></p><p>Say it aloud: &ldquo;About '+fmt(Math.round(rq*v.p))+' reads a second at peak, so one database plus a cache is enough to start; '+bytes(st)+' of data means we should plan '+(st>2e12?'for sharding':'for one primary with replicas')+'.&rdquo;</p>';};
t.addEventListener('input',calc);calc();}

if(about(/\b(cv|resume|ats)\b|cv-|resume-|-ats-/)){
var stop=' a an the and or of to in for on with at by from as is are be this that will you your we our us it its into over per via using use have has can able strong good work working team experience years year role job ideal candidate looking etc including include across within who what which they their them must should plus also both well more other new not all any may such';
var t2=el('div','tj-tool','<h3>Try it: ATS keyword checker</h3><p class="sub">Paste a job description and your CV text. Nothing leaves your browser.</p><div class="grid"><label>Job description<textarea data-k="jd" placeholder="Paste the job ad here"></textarea></label><label>Your CV text<textarea data-k="cv" placeholder="Paste your CV text here"></textarea></label></div><div class="res"></div>');
addTool(t2);var res=t2.querySelector('.res');
var toks=function(s){return (s.toLowerCase().match(/[a-z][a-z0-9+#.\-]{1,}/g)||[]).map(function(w){return w.replace(/[.\-]+$/,'');}).filter(function(w){return w.length>1&&stop.indexOf(' '+w+' ')<0&&!/^\d+$/.test(w);});};
var go=function(){var jd=t2.querySelector('[data-k=jd]').value,cv=t2.querySelector('[data-k=cv]').value;if(jd.length<40||cv.length<40){res.innerHTML='<p class="sub">Paste both texts to see your match.</p>';return;}
var f={};toks(jd).forEach(function(w){f[w]=(f[w]||0)+1;});var top=Object.keys(f).sort(function(a,b){return f[b]-f[a];}).slice(0,30),cvs=' '+toks(cv).join(' ')+' ';
var have=top.filter(function(w){return cvs.indexOf(' '+w+' ')>-1;}),miss=top.filter(function(w){return have.indexOf(w)<0;}),pct=Math.round(100*have.length/Math.max(1,top.length));
res.innerHTML='<div class="tj-out"><div><b>'+pct+'%</b><span>of the top '+top.length+' job-ad words appear in your CV</span></div></div><p><strong>Missing</strong> (add the ones that are true for you):</p><div class="tj-kw">'+(miss.map(function(w){return '<span class="n">'+w+'</span>';}).join('')||'<span class="y">None missing</span>')+'</div><p><strong>Found</strong></p><div class="tj-kw">'+have.map(function(w){return '<span class="y">'+w+'</span>';}).join('')+'</div>';};
t2.addEventListener('input',go);go();t2.appendChild(links([['Build an ATS-friendly CV','/cv-builder/']]));}

if(about(/offer|negotiat|ctc|in-hand|salary|compensation|service-compan|product-compan/)){
var t3=el('div','tj-tool','<h3>Try it: offer hike checker</h3><p class="sub">Enter yearly amounts in any currency.</p><div class="grid"><label>Current yearly pay (fixed + variable)<input inputmode="decimal" data-k="cur" value="12,00,000"></label><label>Offered yearly pay<input inputmode="decimal" data-k="off" value="15,00,000"></label><label>Variable / bonus part of the offer (%)<input inputmode="decimal" data-k="var" value="10"></label></div><div class="tj-out"></div>');
addTool(t3);var o3=t3.querySelector('.tj-out');
var c3=function(){var g=function(k){return num(t3.querySelector('[data-k='+k+']').value);};var cu=g('cur'),of=g('off'),vp=Math.min(100,g('var'));
var fx=of*(1-vp/100),hk=cu?((of/cu-1)*100):0,hf=cu?((fx/cu-1)*100):0;
o3.innerHTML='<div><b>'+fmt(hk,1)+'%</b><span>headline hike</span></div><div><b>'+fmt(hf,1)+'%</b><span>hike on guaranteed (fixed) pay only</span></div><div><b>'+fmt(fx/12,0)+'</b><span>fixed pay per month, before tax</span></div><div><b>'+fmt(of*1.1,0)+'</b><span>a counter 10% above the offer</span></div>';};
t3.addEventListener('input',c3);c3();t3.appendChild(links([['In-hand salary calculator','/in-hand-salary-calculator/'],['Compare two offers','/job-offer-comparison-calculator/'],['Notice period calculator','/notice-period-calculator/']]));}

if(about(/interview|roadmap|career-in-ai|first-90-days|backend/)&&!c.querySelector('.tj-links')){addTool(links([['Browse open tech jobs','/jobs/'],['Build your CV','/cv-builder/'],['Tech salary calculator','/tech-salary-calculator/']]));}

// floating "section x of y" pill + contents sheet
if(toc&&heads.length>=3){var pill=el('button');pill.id='tj-pill';pill.type='button';document.body.appendChild(pill);
var sheet=el('div','','<div class="in" role="dialog" aria-label="In this guide"><button type="button" class="x">Close</button></div>');sheet.id='tj-sheet';sheet.querySelector('.in').appendChild(toc.cloneNode(true));document.body.appendChild(sheet);
pill.addEventListener('click',function(){sheet.classList.add('open');});
sheet.addEventListener('click',function(e){if(e.target===sheet||e.target.closest('.x')||e.target.closest('a')){sheet.classList.remove('open');}});
var lis=[].slice.call(toc.querySelectorAll('li')).concat([].slice.call(sheet.querySelectorAll('li')));
var cur=-2;var spy=function(){var y=window.innerHeight*0.3,k=-1;for(var i=0;i<heads.length;i++){if(heads[i].getBoundingClientRect().top<y){k=i;}}
var tb=toc.getBoundingClientRect().bottom,cr=c.getBoundingClientRect();pill.classList.toggle('show',tb<0&&cr.bottom>window.innerHeight*0.6);
if(k!==cur){cur=k;pill.textContent=k<0?'In this guide':('☰  '+(k+1)+' of '+heads.length+' · '+txt(heads[k]).replace(/^\d+\s*/,''));lis.forEach(function(li,j){li.classList.toggle('on',j%heads.length===k);});}};
window.addEventListener('scroll',spy,{passive:true});spy();}

function prog(){var r=c.getBoundingClientRect(),t=r.height-window.innerHeight*0.6;var p=Math.min(1,Math.max(0,(-r.top)/Math.max(t,1)));bar.style.width=(p*100)+'%';}
window.addEventListener('scroll',prog,{passive:true});prog();

// useful + share
var a=el('div','tj-actions','<span><strong>Was this guide useful?</strong></span><button type="button" data-v="yes">Yes</button><button type="button" data-v="no">Not really</button><button type="button" data-s="1">Share</button><span class="tj-msg" aria-live="polite"></span>');
var msg=a.querySelector('.tj-msg'),v=get(key+':v');if(v){msg.textContent='Thanks for your feedback.';}
a.addEventListener('click',function(e){var b=e.target.closest('button');if(!b){return;}
if(b.dataset.s){if(navigator.share){navigator.share({title:document.title,url:location.href}).catch(function(){});}else if(navigator.clipboard){navigator.clipboard.writeText(location.href);msg.textContent='Link copied.';}return;}
set(key+':v',b.dataset.v);[].forEach.call(a.querySelectorAll('button[data-v]'),function(x){x.classList.toggle('on',x===b)});msg.textContent=b.dataset.v==='yes'?'Great, glad it helped. Browse open jobs at /jobs/.':'Thanks. Tell us what was missing: hello@techjobs360.com';});
c.appendChild(a);
}catch(e){if(window.console){console.warn('tj360ui',e);}}})();
</script>
<?php } );
}
