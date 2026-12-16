"""Read-only page inventory: every CSS/JS file, inline <style>/<script> block, sizes, timing.
Usage: python inventory.py OUT.json URL [URL ...]   (a URL 'JOB' = first /job/ link found on TJ360 home)"""
import json, sys, time, re
from playwright.sync_api import sync_playwright

out, urls = sys.argv[1], sys.argv[2:]
res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for mobile in (False, True):
        ctx = b.new_context(viewport={'width': 412, 'height': 900} if mobile else {'width': 1366, 'height': 900},
                            user_agent=('Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
                                        if mobile else 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'))
        for u in urls:
            if u == 'JOB':
                pg = ctx.new_page(); pg.goto('https://www.techjobs360.com/', wait_until='domcontentloaded', timeout=90000)
                hrefs = pg.eval_on_selector_all('a[href*="/job/"]', 'els => els.map(e => e.href)')
                pg.close()
                u = next((h for h in hrefs if re.search(r'/job/[^/]+/?$', h)), None)
                if not u:
                    continue
                sys.argv.append(u)
            reqs = []
            pg = ctx.new_page()
            def on_resp(r):
                try:
                    req = r.request
                    size = int(r.headers.get('content-length') or 0)
                    reqs.append({'url': r.url, 'type': req.resource_type, 'status': r.status, 'len': size})
                except Exception:
                    pass
            pg.on('response', on_resp)
            t0 = time.time()
            try:
                pg.goto(u, wait_until='load', timeout=120000)
            except Exception as e:
                res.append({'url': u, 'mobile': mobile, 'error': str(e)[:200]}); pg.close(); continue
            load_s = time.time() - t0
            pg.wait_for_timeout(4000)
            nav = pg.evaluate('''() => { const n = performance.getEntriesByType('navigation')[0];
              const paint = Object.fromEntries(performance.getEntriesByType('paint').map(p => [p.name, Math.round(p.startTime)]));
              const rs = performance.getEntriesByType('resource').map(r => ({u: r.name, t: r.initiatorType, b: r.transferSize, d: r.decodedBodySize, dur: Math.round(r.duration)}));
              return {ttfb: Math.round(n.responseStart), dcl: Math.round(n.domContentLoadedEventEnd), load: Math.round(n.loadEventEnd),
                      html_transfer: n.transferSize, html_decoded: n.decodedBodySize, paint, rs}; }''')
            inline = pg.evaluate('''() => {
              const st = [...document.querySelectorAll('style')].map(s => ({id: s.id || '', cls: s.className || '', len: s.textContent.length, head: s.textContent.trim().slice(0, 90)}));
              const sc = [...document.querySelectorAll('script:not([src])')].map(s => ({id: s.id || '', type: s.type || '', len: s.textContent.length, head: s.textContent.trim().slice(0, 90)}));
              const links = [...document.querySelectorAll('link[rel="stylesheet"], link[rel="preload"][as="style"]')].map(l => ({href: l.href, id: l.id || '', media: l.media || ''}));
              const scripts = [...document.querySelectorAll('script[src]')].map(s => ({src: s.src, id: s.id || '', defer: s.defer, async: s.async, type: s.type || ''}));
              return {styles: st, scripts_inline: sc, css_links: links, js_links: scripts, dom_nodes: document.getElementsByTagName('*').length};
            }''')
            res.append({'url': u, 'mobile': mobile, 'wall_load_s': round(load_s, 2), 'nav': nav, 'inline': inline, 'responses': reqs})
            pg.close()
        ctx.close()
    b.close()
json.dump(res, open(out, 'w'), indent=1)
for r in res:
    if 'error' in r:
        print(r['url'], 'ERROR', r['error']); continue
    n, i = r['nav'], r['inline']
    css_files = [x for x in n['rs'] if x['u'].split('?')[0].endswith('.css') or x['t'] == 'link']
    js_files = [x for x in n['rs'] if x['u'].split('?')[0].endswith('.js') or x['t'] == 'script']
    print(f"{'M' if r['mobile'] else 'D'} {r['url']}\n  ttfb {n['ttfb']} ms  fcp {n['paint'].get('first-contentful-paint')}  dcl {n['dcl']}  load {n['load']} ms  html {n['html_decoded']//1024} KB  requests {len(n['rs'])+1}  transfer {(sum(x['b'] for x in n['rs'])+n['html_transfer'])//1024} KB"
          f"\n  css files {len(css_files)} ({sum(x['d'] for x in css_files)//1024} KB)  js files {len(js_files)} ({sum(x['d'] for x in js_files)//1024} KB)"
          f"\n  inline <style> {len(i['styles'])} ({sum(s['len'] for s in i['styles'])//1024} KB)  inline <script> {len(i['scripts_inline'])} ({sum(s['len'] for s in i['scripts_inline'])//1024} KB)  dom {i['dom_nodes']}")
