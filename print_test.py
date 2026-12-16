"""Real Save-as-PDF test for the print sheets (CV builder, salary tools, Avoltium calcs).

Opens each page in Chromium, adds fake ads the way Google places them (a side rail on
<html>, an anchor ad with inline display:block!important, one added after printing
starts, one re-shown by a style change), prints to an A4 PDF and saves a PNG of each
page plus a screenshot of the screen view. Output: stats/print_test/.
"""
import json, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

URLS = sys.argv[1:] or [
    "https://techjobs360.com/cv-builder/?cvnew=1",
    "https://techjobs360.com/in-hand-salary-calculator/",
    "https://avoltium.in/pump-power-calculator/",
    "https://techjobs360.com/gratuity-calculator/",
    "https://avoltium.in/lcoh-calculator/",
]
OUT = Path("stats/print_test"); OUT.mkdir(parents=True, exist_ok=True)
FAKE = """() => {
  const mk=(tag,id,css,txt)=>{const e=document.createElement(tag);e.id=id;e.className='adsbygoogle';e.setAttribute('style',css);e.textContent=txt;return e;};
  document.documentElement.appendChild(mk('div','fake-rail','display:block !important;position:fixed !important;right:0;top:60px;width:160px;height:600px;background:#f0f;z-index:2147483647;color:#fff;font:20px Arial','FAKE SIDE RAIL AD'));
  document.body.appendChild(mk('ins','fake-anchor','display:block !important;position:fixed !important;left:0;right:0;bottom:0;height:90px;background:#0f0;z-index:2147483647;font:20px Arial','FAKE ANCHOR AD'));
}"""
LATE = """() => {
  const e=document.createElement('ins');e.id='fake-late';e.className='adsbygoogle';
  e.setAttribute('style','display:block !important;position:fixed !important;left:0;top:0;width:300px;height:250px;background:#f80;z-index:2147483647;font:20px Arial');
  e.textContent='FAKE LATE AD';document.documentElement.appendChild(e);
  const a=document.getElementById('fake-anchor'); if(a){a.setAttribute('style',a.getAttribute('style').replace('display:none','display:block'));a.style.setProperty('display','block','important');}
}"""
res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900},
                        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36")
    for i, url in enumerate(URLS):
        pg = ctx.new_page(); name = f"{i}"
        r = {"url": url}
        try:
            resp = pg.goto(url, wait_until="load", timeout=90000); r["status"] = resp.status if resp else None
            time.sleep(4)
            # a visitor moves and scrolls, which loads scripts the site delays until then
            pg.mouse.move(300, 300); pg.mouse.wheel(0, 400); time.sleep(1); pg.mouse.wheel(0, -400)
            pg.evaluate("() => { window.print = () => {}; }")
            time.sleep(5)
            pg.screenshot(path=str(OUT / f"{name}-screen.png"), full_page=False)
            pg.evaluate(FAKE)
            pg.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            pg.evaluate(LATE)
            time.sleep(0.5)
            r["visible_fakes"] = pg.evaluate("""() => ['fake-rail','fake-anchor','fake-late'].filter(id=>{const e=document.getElementById(id);return e&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none';})""")
            r["visible_real_ads"] = pg.evaluate("""() => Array.from(document.querySelectorAll('ins.adsbygoogle,iframe[id^=aswift],.google-auto-placed')).filter(e=>!e.id.startsWith('fake')&&e.getClientRects().length>0).length""")
            r["framed"] = pg.evaluate("""() => { const out=[]; for (const e of document.querySelectorAll('*')) { if(!e.getClientRects().length) continue; for (const ps of [null,'::before','::after']) { const c=getComputedStyle(e,ps); if(ps && c.content==='none') continue; const bw=parseFloat(c.borderTopWidth)||0, ow=c.outlineStyle!=='none'?parseFloat(c.outlineWidth)||0:0; if(bw>0||ow>0||c.boxShadow!=='none') { const b=e.getBoundingClientRect(); if(b.width>400) out.push((e.id?'#'+e.id:e.tagName+'.'+String(e.className).slice(0,40))+(ps||'')+' bw='+bw+' ow='+ow+' sh='+c.boxShadow.slice(0,30)+' r='+c.borderTopLeftRadius+' w='+Math.round(b.width)); } } } return out.slice(0,15); }""")
            r["state"] = pg.evaluate("""() => ({cls: document.documentElement.className, sheet: !!document.querySelector('#tjp-sheet,#avp-sheet'), printBtn: !!document.querySelector('.tjp-btn,.avp-btn,[data-tjp],[data-avp]'), shown: Array.from(document.body.children).filter(e=>e.getClientRects().length).map(e=>(e.id||e.tagName)+'.'+String(e.className).slice(0,30)).slice(0,8)})""")
            pdf = OUT / f"{name}.pdf"
            pg.pdf(path=str(pdf), format="A4", prefer_css_page_size=True, print_background=True)
            pg.emulate_media(media="print")
            r["print_view"] = pg.evaluate("""() => { const s=document.querySelector('#tjp-sheet,#avp-sheet,#tj-a4-document'); const c=s&&getComputedStyle(s); const vis=Array.from(document.querySelectorAll('body *')).filter(e=>{const b=e.getBoundingClientRect();return b.width>300&&b.height>100&&getComputedStyle(e).visibility!=='hidden';}).slice(0,6).map(e=>(e.id||e.tagName)+'.'+String(e.className).slice(0,25)+' '+getComputedStyle(e).display); return {sheet: s?s.id:null, display: c&&c.display, vis: c&&c.visibility, h: s&&Math.round(s.getBoundingClientRect().height), text: s?s.innerText.length:0, color: c&&c.color, big: vis}; }""")
            pg.emulate_media(media="screen")
            pg.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            subprocess.run(["pdftoppm", "-png", "-r", "60", str(pdf), str(OUT / name)], check=False)
            txt = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout
            r["pdf_has_fake_text"] = "FAKE" in txt
            r["pdf_pages"] = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[-1].split("\n")[0].strip()
            r["pdf_first_text"] = " ".join(txt.split())[:300]
            r["restored_ok"] = pg.evaluate("() => !document.documentElement.className.match(/printing/)")
        except Exception as e:
            r["error"] = str(e)[:300]
        res.append(r); print(json.dumps(r)); pg.close()
    b.close()
(OUT / "result.json").write_text(json.dumps(res, indent=1))
