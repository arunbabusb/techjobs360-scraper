"""TJ360 one-tap snippet (16 Dec 2026). While LIVE is false it only acts on pages opened with ?tjfix=1."""
NAME = "TJ360 - one-tap job cards and section links"
CODE = r"""
/**
 * TJ360 - one-tap job cards and section links (16 Dec 2026, Arun asked: job details did not open in one tap).
 * 1. Job lists (home, /jobs/, categories): a tap anywhere on a job card opens the job. Before, only the
 *    title did, and the location opened Google Maps in a new tab.
 * 2. Job pages: the "Job details / Job description / ..." links land with their heading at the top;
 *    they stopped short while pictures and ads further down were still loading.
 * Nothing changes in how the pages look. Undo: switch this snippet off.
 */
add_action('wp_footer', function () {
    if (is_admin()) { return; }
    if (!(__LIVE__ || (isset($_GET['tjfix']) && $_GET['tjfix'] === '1'))) { return; }
    ?><script id="tj360-tapfix">(function(){
var single=document.body.classList.contains('single-job_listing');
if(!single){
document.addEventListener('click',function(e){
 if(e.defaultPrevented||e.button>0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
 var t=e.target;if(!t||!t.closest)return;
 var c=t.closest('article.job_listing,article.tj360c-card');if(!c)return;
 var a=c.querySelector('.entry-title a[href],.tj360c-title a[href]');if(!a)return;
 var l=t.closest('a,button,input,select,textarea,label,summary');
 if(l===a)return;
 if(l&&!l.classList.contains('google_map_link'))return;
 e.preventDefault();e.stopPropagation();window.location.href=a.href;
},true);
var st=document.createElement('style');st.textContent='article.job_listing,article.tj360c-card{cursor:pointer}';document.head.appendChild(st);
}
document.addEventListener('click',function(e){
 var a=e.target&&e.target.closest&&e.target.closest('a[href^="#section-"]');if(!a)return;
 var el=document.getElementById(a.getAttribute('href').slice(1));if(!el)return;
 e.preventDefault();
 function go(){window.scrollTo({top:el.getBoundingClientRect().top+window.pageYOffset-16,behavior:'instant'});}
 go();setTimeout(go,400);setTimeout(go,1200);
 if(history.replaceState){history.replaceState(null,'',a.getAttribute('href'));}
});
})();</script><?php
}, 99);
"""
PURGE = r"""
add_action('init', function () {
    if (get_option('tj360_tapfix_purged') === '1') { return; }
    update_option('tj360_tapfix_purged', '1', false);
    do_action('litespeed_purge_all');
}, 99);
"""
def code(live):
    return CODE.replace('__LIVE__', 'true' if live else 'false').strip() + "\n" + (PURGE.strip() + "\n" if live else "")
