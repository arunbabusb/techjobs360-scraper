"""Read-only: TechJobs360 job card and job page structure on a phone."""
import json, re
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(**p.devices['Pixel 7'])
    for u in ['https://www.techjobs360.com/', 'https://www.techjobs360.com/jobs/', 'https://www.techjobs360.com/category/software-engineering/']:
        pg = ctx.new_page(); pg.goto(u, wait_until='load', timeout=120000); pg.wait_for_timeout(2500)
        print('##', u)
        print(json.dumps(pg.evaluate("""() => { const c = document.querySelector('article.job_listing, li.job_listing, .tj360c-card, .job_listing');
          if (!c) return 'no card';
          const links = [...c.querySelectorAll('a,button')].map(a => ({tag:a.tagName, cls:a.className, href:(a.getAttribute('href')||'').slice(0,70), target:a.target, text:(a.innerText||'').trim().slice(0,40), pos:getComputedStyle(a).position}));
          return {card_tag: c.tagName, card_cls: c.className.slice(0,120), card_pos: getComputedStyle(c).position, onclick: !!c.onclick, links, outer: c.outerHTML.slice(0,1400)}; }"""), indent=0)[:3000])
        pg.close()
    pg = ctx.new_page(); pg.goto('https://www.techjobs360.com/jobs/', wait_until='load'); href = pg.locator('a[href*="/job/"]').first.get_attribute('href'); pg.goto(href, wait_until='load'); pg.wait_for_timeout(2500)
    print('## job page', href)
    for y in (0, 900, 2000):
        pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(800)
        print('scroll', y, json.dumps(pg.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => { const cs = getComputedStyle(e); return (cs.position === 'fixed' || cs.position === 'sticky') && e.offsetHeight > 20 && e.getBoundingClientRect().bottom > 0 && e.getBoundingClientRect().top < innerHeight; }).map(e => ({el: e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + '.' + (e.className || '').toString().split(' ').slice(0, 3).join('.'), pos: getComputedStyle(e).position, top: Math.round(e.getBoundingClientRect().top), h: e.offsetHeight}))""")))
    for sec in ['section-specs', 'section-description', 'section-salary']:
        pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(500)
        a = pg.locator(f'a[href="#{sec}"]').first
        if not a.count(): print('no link', sec); continue
        a.scroll_into_view_if_needed(); box = a.bounding_box(); pg.touchscreen.tap(box['x'] + box['width']/2, box['y'] + box['height']/2); pg.wait_for_timeout(1500)
        print('after tap', sec, json.dumps(pg.evaluate("""(s) => { const h = document.getElementById(s); const r = h.getBoundingClientRect(); const bar = document.getElementById('tj360-sticky-apply');
           const br = bar ? bar.getBoundingClientRect() : null; const hit = document.elementFromPoint(innerWidth/2, r.top + Math.min(r.height/2, 10));
           return {heading_top: Math.round(r.top), heading_h: Math.round(r.height), bar_top: br && Math.round(br.top), bar_bottom: br && Math.round(br.bottom), bar_visible: bar && bar.classList.contains('is-visible'), heading_hidden_by: hit && !h.contains(hit) ? (hit.tagName + '.' + (hit.className||'').toString().slice(0,50)) : null}; }""", sec)))
    b.close()
