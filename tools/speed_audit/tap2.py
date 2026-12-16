"""Read-only second phone test: menus, pop-ups and first-tap behaviour like a real visitor (scroll, then tap)."""
import json, sys, os, re
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; os.makedirs(OUT + '/tap2', exist_ok=True)
log = []
def note(*a):
    s = ' '.join(str(x) for x in a); print(s); log.append(s)

def shot(pg, name):
    try: pg.screenshot(path=f'{OUT}/tap2/{name}.png')
    except Exception as e: note('shot fail', name, e)

def tap_center(pg, loc):
    box = loc.bounding_box()
    if not box: return None
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    hit = pg.evaluate("([x,y]) => { const h = document.elementFromPoint(x,y); if(!h) return 'none'; let c=h, s=[]; for(let i=0;c&&i<4;i++,c=c.parentElement) s.push(c.tagName.toLowerCase()+(c.id?'#'+c.id:'')+(typeof c.className==='string'&&c.className?'.'+c.className.trim().split(/\\s+/).slice(0,2).join('.'):'')); return s.join(' < '); }", [x, y])
    pg.touchscreen.tap(x, y)
    return hit

def visible_menu(pg, sel):
    return pg.evaluate("(sel) => [...document.querySelectorAll(sel)].some(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 100 && r.height > 100 && r.right > 50 && r.left < innerWidth - 50 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.1; })", sel)

with sync_playwright() as p:
    b = p.chromium.launch()
    dev = p.devices['Pixel 7']
    # ---------- TechJobs360
    for path in ['/', '/jobs/']:
        ctx = b.new_context(**dev); pg = ctx.new_page()
        url = 'https://www.techjobs360.com' + path
        pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(2000)
        slug = 'tj_home' if path == '/' else 'tj_jobs'
        # menu button
        btn = pg.locator('button.toggle-btn, .mobile-menu-opener, .toggle-button, button[aria-controls*="menu"], .mobile-header button, button.menu-toggle, .tj-ms-menu, [class*="hamburger"]').first
        note(f'\n## {url}\n menu button found: {btn.count()}', btn.evaluate("e => e.outerHTML.slice(0,200)") if btn.count() else '')
        if btn.count():
            hit = tap_center(pg, btn); pg.wait_for_timeout(1500)
            note(' tap menu button, element under finger:', hit)
            note(' menu open after 1 tap:', visible_menu(pg, '.mobile-header .menu, .mobile-menu, .mobile-menu-wrapper, nav.main-navigation, .menu-list, .tj-ms-panel, [class*="mobile"] .nav-menu'))
            shot(pg, slug + '_menu_after_1tap')
            pg.goto(url, wait_until='load'); pg.wait_for_timeout(1500)
        # visitor scrolls, then taps first job
        pg.mouse.wheel(0, 0); pg.evaluate('window.scrollTo(0, 500)')
        pg.touchscreen.tap(5, 5) if False else None
        pg.wait_for_timeout(5000)
        has_card = pg.evaluate("() => !!document.querySelector('#webpushr-card-notification') && getComputedStyle(document.querySelector('#webpushr-notification-card-wrapper')||document.body).display !== 'none'")
        anchors = pg.evaluate("() => [...document.querySelectorAll('ins.adsbygoogle, #google-anno-sa, iframe[id^=aswift]')].filter(e=>e.getBoundingClientRect().height>0).map(e => (e.id||e.tagName)+' '+Math.round(e.getBoundingClientRect().top)+'px h'+Math.round(e.getBoundingClientRect().height)+' pos '+getComputedStyle(e).position)")
        note(' after scroll: webpushr card shown:', has_card, '| ad/anno boxes:', anchors[:6])
        shot(pg, slug + '_after_scroll')
        job = pg.locator('a[href*="/job/"]:visible').first
        job.scroll_into_view_if_needed(); pg.wait_for_timeout(800)
        title = job.inner_text()[:50]; before = pg.url
        hit = tap_center(pg, job); pg.wait_for_timeout(3000)
        note(f' tap first job "{title}": under finger = {hit}; navigated: {pg.url != before} -> {pg.url[:90]}')
        if pg.url == before:
            shot(pg, slug + '_job_tap_failed')
        ctx.close()
    # job page
    ctx = b.new_context(**dev); pg = ctx.new_page()
    pg.goto('https://www.techjobs360.com/jobs/', wait_until='load'); href = pg.locator('a[href*="/job/"]').first.get_attribute('href')
    pg.goto(href, wait_until='load'); pg.wait_for_timeout(2500)
    note('\n## job page', href)
    pages = []
    ctx.on('page', lambda np: pages.append(np))
    for label in ['Apply now', 'Job details', 'Job description']:
        loc = pg.get_by_text(label, exact=False).first
        if not loc.count(): note(' no', label); continue
        loc.scroll_into_view_if_needed(); pg.wait_for_timeout(600)
        before = pg.url; y0 = pg.evaluate('scrollY')
        hit = tap_center(pg, loc); pg.wait_for_timeout(2500)
        note(f' tap "{label}": under finger = {hit}; url change {pg.url != before}; scrolled {pg.evaluate("scrollY") - y0}px; new tabs {len(pages)} {[x.url[:80] for x in pages]}')
        shot(pg, 'tj_job_' + re.sub(r'\W+', '_', label))
    ctx.close()
    # ---------- Avoltium
    for url in ['https://www.avoltium.in/', 'https://www.avoltium.in/pump-power-calculator/']:
        ctx = b.new_context(**dev); pg = ctx.new_page()
        pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(2500)
        slug = 'av_home' if url.endswith('.in/') else 'av_calc'
        note(f'\n## {url}')
        rej = pg.locator('#cookieadmin_reject_button')
        note(' cookie banner showing:', rej.count() > 0 and rej.is_visible())
        if rej.count() and rej.is_visible():
            h = pg.evaluate("() => { const c = document.querySelector('.cookieadmin_law_container'); return c ? Math.round(c.getBoundingClientRect().height) : 0 }")
            note(' cookie banner height px:', h, 'of', pg.evaluate('innerHeight'))
            hit = tap_center(pg, rej); pg.wait_for_timeout(1200); note(' tap Reject All: under finger', hit, '| banner gone:', not rej.is_visible())
        btn = pg.locator('.tdb-mobile-menu-button:visible, #tdb-mobile-menu-button:visible, .td-mobile-nav-button:visible, a[aria-label="Main menu"]:visible, .tdb_mobile_menu a:visible, .av-mm-btn:visible, [class*="mobile-menu"] button:visible').first
        note(' menu button found:', btn.count(), btn.evaluate("e => e.outerHTML.slice(0,160)") if btn.count() else '')
        if btn.count():
            hit = tap_center(pg, btn); pg.wait_for_timeout(1500)
            note(' tap menu button: under finger', hit)
            note(' menu open after 1 tap:', visible_menu(pg, '#td-mobile-nav, .td-mobile-container, .td-menu-mob-open-menu #td-mobile-nav, .av-mm-panel, [class*="mobile-menu"] nav, [class*="mobile-nav"]'))
            shot(pg, slug + '_menu_after_1tap')
            link = pg.locator('#td-mobile-nav a:visible, .av-mm-panel a:visible, [class*="mobile-nav"] a:visible').filter(has_text=re.compile('Pumps|Calculators|Learn|News')).first
            if link.count():
                t = link.inner_text()[:30]; before = pg.url
                hit = tap_center(pg, link); pg.wait_for_timeout(3000)
                note(f' tap menu link "{t}": under finger {hit}; navigated {pg.url != before} -> {pg.url[:80]}')
                if pg.url == before: shot(pg, slug + '_menu_link_failed')
            else:
                note(' no visible menu link found in open menu')
        pg.goto(url, wait_until='load'); pg.wait_for_timeout(1500)
        pg.evaluate('window.scrollTo(0, 900)'); pg.wait_for_timeout(1500)
        logo = pg.locator('a.tdb-logo-a:visible').first
        if logo.count():
            box = logo.bounding_box(); note(' sticky logo box after scroll:', box)
            shot(pg, slug + '_scrolled_header')
        ctx.close()
    b.close()
open(OUT + '/tap2/log.txt', 'w').write('\n'.join(log))
