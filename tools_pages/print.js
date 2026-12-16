// TechJobs360 salary tools: "Save as PDF", "Print" and "Copy link with my inputs".
// Builds a plain A4 sheet (Arial, black text, grey D9D9D9 table headers) from what the
// tool shows: inputs, results and tables. Reads the page only; no tax maths is changed.
// Ctrl+P prints the same sheet. Loaded by snippets/calc_print.php on the tool pages only.
(function(){
  var root=document.querySelector('.tjc'); if(!root||!root.querySelector('input,select'))return;
  function qa(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
  function txt(e){return e?String(e.textContent||'').replace(/\s+/g,' ').trim():'';}
  function vis(e){return !!(e&&(e.offsetWidth||e.offsetHeight||e.getClientRects().length));}
  function el(tag,attrs,text){var e=document.createElement(tag);if(attrs){for(var k in attrs){e.setAttribute(k,attrs[k]);}}if(text!==undefined&&text!==null){e.textContent=text;}return e;}
  var RULES={
    'in-hand-salary-calculator':['Income-tax Act, 1961: new regime slabs (section 115BAC), section 87A rebate and 4% health and education cess, FY 2025-26 and 2026-27.','Employees’ Provident Funds Scheme, 1952: 12% of basic from employee and employer.','Code on Social Security, 2020 (in force 21 Nov 2025): wages at least half of pay; gratuity at 15/26 of monthly wages per year.'],
    'tech-salary-calculator':['Income-tax Act, 1961: new and old regime slabs, section 87A rebate and 4% cess, FY 2025-26 and 2026-27.','Employees’ Provident Funds Scheme, 1952: 12% of basic.'],
    'job-offer-comparison-calculator':['Income-tax Act, 1961: new and old regime slabs, section 87A rebate and 4% cess, FY 2025-26 and 2026-27.','Employees’ Provident Funds Scheme, 1952: 12% of basic.'],
    'remote-income-calculator':['Income-tax Act, 1961: section 44ADA presumptive taxation for professionals, new regime slabs and 4% cess.'],
    'gratuity-calculator':['Code on Social Security, 2020 (in force 21 Nov 2025): gratuity = last wages × 15/26 × years; 1 year for fixed-term staff, 5 years for permanent staff.','Income-tax Act, 1961, section 10(10): gratuity up to ₹20 lakh is tax-free for private-sector employees.'],
    'notice-period-calculator':['Notice period and buyout follow your appointment letter or employment contract.'],
    'hourly-salary-converter':['Arithmetic only: hours × days × working weeks, less unpaid weeks.']
  };
  var slug=(location.pathname.replace(/\/+$/,'').split('/').pop()||'');
  function labelText(l){var c=l.cloneNode(true);qa('small',c).forEach(function(s){s.parentNode.removeChild(s);});return txt(c);}
  function ctlValue(c){
    if(c.tagName==='SELECT'){var o=c.options[c.selectedIndex];return o?txt(o):'';}
    if(c.type==='checkbox'||c.type==='radio'){return c.checked?'Yes':'No';}
    if(c.type==='range'){var d=c.getAttribute('aria-describedby');var x=d&&document.getElementById(d);return x?txt(x):c.value;}
    var v=String(c.value||'').trim();
    if(c.type==='number'&&v!==''&&isFinite(+v)&&Math.abs(+v)>=1000){v=(+v).toLocaleString('en-IN');}
    return v;
  }
  function inputs(){
    var rows=[];
    qa('label[for]',root).forEach(function(l){
      var c=document.getElementById(l.htmlFor); if(!c||!vis(c)||c.type==='hidden')return;
      var v=ctlValue(c); if(v!=='')rows.push([labelText(l),v]);
    });
    return rows;
  }
  function results(){
    var rows=[];
    qa('.tjc-big,[class*="-tile"],.tjc-res',root).forEach(function(r){
      if(!vis(r))return;
      var k=r.querySelector('.k'),v=r.querySelector('.v'),s=r.querySelector('.s');
      if(k&&v&&txt(v)&&txt(v)!=='—')rows.push([txt(k),txt(v)+(s&&txt(s)&&txt(s)!=='—'?' ('+txt(s)+')':'')]);
    });
    return rows;
  }
  function tables(){
    var out=[];
    qa('.tjc-grid table, .tjc-out table, table.tjc-table',root).forEach(function(t){
      if(!vis(t))return;
      var rows=qa('tr',t).filter(vis).map(function(r){return qa('th,td',r).map(txt);}).filter(function(r){return r.join('');});
      if(rows.length>1)out.push(rows);
    });
    return out;
  }
  function notes(){
    return qa('.tjc-note,[id$="-compare"],[id$="-elig"],[id$="-note"]',root).filter(vis).map(txt).filter(function(x,i,a){return x&&a.indexOf(x)===i;});
  }
  function table(head,rows,w){
    var t=el('table'),tr=el('tr');
    head.forEach(function(h,i){tr.appendChild(el('th',w&&w[i]?{style:'width:'+w[i]}:null,h));});t.appendChild(tr);
    rows.forEach(function(r){var row=el('tr');r.forEach(function(c){row.appendChild(el('td',null,c));});t.appendChild(row);});
    return t;
  }
  function build(){
    // Chrome can fire beforeprint more than once; read the page with it fully shown again.
    pgStop();document.documentElement.classList.remove('tjp-printing');
    var old=document.getElementById('tjp-sheet'); if(old)old.parentNode.removeChild(old);
    var s=el('div',{id:'tjp-sheet','aria-hidden':'true'}), n=1, now=new Date();
    var head=el('div',{'class':'tjp-head'}),left=el('div'),right=el('div',{'class':'tjp-meta'});
    left.appendChild(el('p',{'class':'tjp-k'},'TECHJOBS360 · SALARY ESTIMATE'));
    var h1=document.querySelector('h1.entry-title, article h1, h1');
    left.appendChild(el('h1',null,txt(h1)||document.title));
    right.appendChild(el('div',null,'Date: '+now.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})));
    head.appendChild(left);head.appendChild(right);s.appendChild(head);
    s.appendChild(el('p',{'class':'tjp-lead'},'An estimate from the free tool at '+location.host+location.pathname+'. Your employer’s payroll and Form 16 are the final word.'));
    var ins=inputs(),res=results(),tb=tables(),no=notes(),ru=RULES[slug]||[];
    if(ins.length){s.appendChild(el('h2',null,(n++)+'. Your inputs'));s.appendChild(table(['Input','Value'],ins,['50%']));}
    if(res.length){s.appendChild(el('h2',null,(n++)+'. Results'));s.appendChild(table(['Result','Value'],res,['50%']));}
    tb.forEach(function(rows){s.appendChild(el('h2',null,(n++)+'. '+(rows[0][0]||'Details')));s.appendChild(table(rows[0],rows.slice(1)));});
    if(no.length){s.appendChild(el('h2',null,(n++)+'. Notes'));var ul=el('ul');no.forEach(function(x){ul.appendChild(el('li',null,x));});s.appendChild(ul);}
    if(ru.length){s.appendChild(el('h2',null,(n++)+'. Rules used'));var ol=el('ol');ru.forEach(function(x){ol.appendChild(el('li',null,x));});s.appendChild(ol);}
    var f=el('div',{'class':'tjp-foot'});f.appendChild(el('span',null,'Estimate only, not tax advice.'));f.appendChild(el('span',null,'techjobs360.com · Free salary tools'));s.appendChild(f);
    document.body.appendChild(s);document.documentElement.classList.add('tjp-printing');pgStart(s);
  }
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
  window.addEventListener('beforeprint',build);
  window.addEventListener('afterprint',function(){pgStop();document.documentElement.classList.remove('tjp-printing');});
  function ctls(){return qa('input[id],select[id]',root).filter(function(c){return c.type!=='hidden'&&c.type!=='button';});}
  function shareUrl(){var p=[];ctls().forEach(function(c){var v=c.type==='checkbox'?(c.checked?'1':'0'):c.value;if(v!=='')p.push(encodeURIComponent(c.id)+'='+encodeURIComponent(v));});return location.origin+location.pathname+'?'+p.join('&');}
  function restore(){var sp;try{sp=new URLSearchParams(location.search);}catch(e){return;}
    ctls().forEach(function(c){if(!sp.has(c.id))return;var v=sp.get(c.id);if(c.type==='checkbox'){c.checked=v==='1';}else{c.value=v;}
      c.dispatchEvent(new Event('input',{bubbles:true}));c.dispatchEvent(new Event('change',{bubbles:true}));});}
  var bar=el('div',{'class':'tjp-bar',role:'group','aria-label':'Save, print or share this estimate'});
  var b1=el('button',{type:'button','class':'tjp-btn tjp-main'}),b2=el('button',{type:'button','class':'tjp-btn'}),b3=el('button',{type:'button','class':'tjp-btn'});
  b1.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg><span>Save as PDF</span>';
  b2.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M8 14h8v7H8z"/></svg><span>Print</span>';
  b3.appendChild(el('span',null,'Copy link with my inputs'));
  var hint=el('p',{'class':'tjp-hint','aria-live':'polite'},'');
  b1.addEventListener('click',function(){hint.textContent='In the print window, choose "Save as PDF" as the printer.';setTimeout(function(){window.print();},60);});
  b2.addEventListener('click',function(){hint.textContent='';window.print();});
  b3.addEventListener('click',function(){var u=shareUrl(),done=function(){hint.textContent='Link copied. Anyone who opens it sees your inputs.';};
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(done,function(){window.prompt('Copy this link:',u);});}else{window.prompt('Copy this link:',u);}});
  bar.appendChild(b1);bar.appendChild(b2);bar.appendChild(b3);
  var wrap=el('div',{'class':'tjp-wrap'});wrap.appendChild(bar);wrap.appendChild(hint);
  var anchor=root.querySelector('.tjc-grid')||root.firstElementChild; anchor.parentNode.insertBefore(wrap,anchor);
  if(location.search){if(document.readyState==='complete'){restore();}else{window.addEventListener('load',function(){setTimeout(restore,50);});}}
})();
