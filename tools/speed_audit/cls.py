"""Read-only: record what moves while Avoltium pages load (layout shifts), with ads allowed and blocked."""
import json, re, sys
from playwright.sync_api import sync_playwright
ADS = re.compile(r'(googlesyndication|doubleclick|fundingchoices|adtrafficquality)')
OBS = """window.__ls=[];new PerformanceObserver(l=>{for(const e of l.getEntries()){if(e.hadRecentInput)continue;
window.__ls.push({t:Math.round(e.startTime),v:+e.value.toFixed(3),src:(e.sources||[]).map(s=>{const n=s.node;return n&&n.nodeType===1?(n.tagName.toLowerCase()+(n.id?'#'+n.id:'')+(n.className&&typeof n.className==='string'?'.'+n.className.trim().split(/\\s+/).slice(0,2).join('.'):''))+' '+JSON.stringify([s.previousRect.y,s.currentRect.y]):'?'})})}}).observe({type:'layout-shift',buffered:true});"""
pages = ['https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', 'https://www.avoltium.in/pump-power-calculator/', 'https://www.avoltium.in/free-courses/', 'https://www.avoltium.in/']
with sync_playwright() as p:
    b = p.chromium.launch()
    for block in (False, True):
        for phone in (False, True):
            ctx = b.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}))
            ctx.add_init_script(OBS)
            for u in pages:
                pg = ctx.new_page()
                if block: pg.route('**/*', lambda r: r.abort() if ADS.search(r.request.url) else r.continue_())
                pg.goto(u, wait_until='load', timeout=120000); pg.wait_for_timeout(6000)
                ls = pg.evaluate('window.__ls')
                ins = pg.evaluate("() => [...document.querySelectorAll('ins.adsbygoogle, .google-auto-placed, iframe[id^=aswift]')].map(e => e.tagName + ' ' + (e.className||'').toString().slice(0,40) + ' top ' + Math.round(e.getBoundingClientRect().top+scrollY) + ' h ' + Math.round(e.getBoundingClientRect().height))")
                print(json.dumps({'ads_blocked': block, 'phone': phone, 'url': u[22:70], 'CLS': round(sum(x['v'] for x in ls), 3), 'shifts': [x for x in ls if x['v'] > 0.01][:4], 'ad_boxes': ins[:5]}))
                pg.close()
            ctx.close()
    b.close()
