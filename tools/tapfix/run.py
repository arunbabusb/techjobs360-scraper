"""Install the one-tap snippet in preview, check look (?tjfix=0 vs ?tjfix=1) and taps on a phone,
then switch it on for visitors only if both pass. Usage: run.py preview|live|off"""
import os, sys, re, time, json, io, base64, requests
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
sys.path.insert(0, os.path.dirname(__file__)); import snippet as S
URL = os.environ['TECHJOBS_WP_URL'].rstrip('/'); AUTH = (os.environ['TECHJOBS_WP_USERNAME'], os.environ['TECHJOBS_WP_APP_PASSWORD'])
CS = URL + '/wp-json/code-snippets/v1/snippets'; H = {'User-Agent': 'techjobs360-deploy/1.0'}
SITE = 'https://www.techjobs360.com'
ADS = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality)')
FREEZE = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'
def listing():
    for _ in range(8):
        try:
            d = requests.get(CS, auth=AUTH, timeout=60, headers=H, params={'_ts': time.time()}).json()
            if isinstance(d, list): return d
        except Exception: pass
        time.sleep(4)
    raise SystemExit('no snippet list')
def install(live):
    ex = next((s for s in listing() if s['name'] == S.NAME), None)
    body = {'name': S.NAME, 'code': S.code(live), 'scope': 'global', 'priority': 10, 'active': True}
    r = requests.put(f"{CS}/{ex['id']}", auth=AUTH, json=body, timeout=120, headers=H) if ex else requests.post(CS, auth=AUTH, json=body, timeout=120, headers=H)
    if r.status_code not in (200, 201): raise SystemExit(f'install failed {r.status_code} {r.text[:300]}')
    print('snippet', r.json().get('id'), 'live' if live else 'preview', 'active', r.json().get('active'))
def off():
    ex = next((s for s in listing() if s['name'] == S.NAME), None)
    if ex:
        requests.put(f"{CS}/{ex['id']}", auth=AUTH, json={**{k: ex[k] for k in ('name', 'code', 'scope', 'priority')}, 'active': False}, timeout=120, headers=H); print('switched off', ex['id'])
def shot(ctx, url, full=True):
    pg = ctx.new_page(); pg.route('**/*', lambda r: r.abort() if ADS.search(r.request.url) else r.continue_())
    resp = pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(2000); pg.add_style_tag(content=FREEZE)
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 14000), 700): pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(100)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1200)
    img = Image.open(io.BytesIO(pg.screenshot(full_page=full))).convert('RGB'); st = resp.status if resp else 0; pg.close(); return img, st
def diff(a, b):
    return -1 if a.size != b.size else sum(1 for v in ImageChops.difference(a, b).convert('L').getdata() if v > 16)
def taps(ctx, q):
    out = {}
    pg = ctx.new_page(); pg.route('**/*', lambda r: r.abort() if ADS.search(r.request.url) else r.continue_())
    for name, path in (('home', '/'), ('jobs', '/jobs/'), ('category', '/category/software-engineering/')):
        for what, sel in (('company line', 'article.job_listing .company-name, article.tj360c-card .tj360c-meta, article.tj360c-card p'), ('location', 'article.job_listing a.google_map_link')):
            pg.goto(SITE + path + q, wait_until='load', timeout=120000); pg.wait_for_timeout(1500)
            loc = pg.locator(sel).first
            if not loc.count(): out[f'{name} {what}'] = 'not on page'; continue
            loc.scroll_into_view_if_needed(); b = loc.bounding_box(); before = pg.url; n = len(ctx.pages)
            pg.touchscreen.tap(b['x'] + min(8, b['width'] / 2), b['y'] + b['height'] / 2); pg.wait_for_timeout(2500)
            out[f'{name} {what}'] = ('opened job' if '/job/' in pg.url and pg.url != before else 'new tab' if len(ctx.pages) > n else 'nothing')
            for extra in ctx.pages[n:]: extra.close()
    pg.goto(SITE + '/jobs/' + q, wait_until='load'); href = pg.locator('article.job_listing .entry-title a').first.get_attribute('href')
    for sec in ('section-specs', 'section-description', 'section-salary'):
        pg.goto(href + q, wait_until='load', timeout=120000); pg.wait_for_timeout(1500)
        a = pg.locator(f'a[href="#{sec}"]').first
        if not a.count(): out[sec] = 'no link'; continue
        a.scroll_into_view_if_needed(); b = a.bounding_box(); pg.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); pg.wait_for_timeout(2500)
        out[sec] = round(pg.evaluate(f"document.getElementById('{sec}').getBoundingClientRect().top"))
    pg.close(); return out
def check():
    rnd = str(int(time.time() * 1000)); bad = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for phone in (False, True):
            ctx = br.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}), reduced_motion='reduce')
            for path in ('/', '/jobs/', '/category/software-engineering/', '/in-hand-salary-calculator/', '/cv-builder/'):
                full = path != '/'  # the home page's length changes from load to load, so compare its first screen
                A = [shot(ctx, f'{SITE}{path}?tjfix=0&r={rnd}', full) for _ in range(3)]; B = [shot(ctx, f'{SITE}{path}?tjfix=1&r={rnd}', full) for _ in range(3)]
                ds = [diff(a[0], b[0]) for a in A for b in B]; best = min([d for d in ds if d >= 0] or [-1]); noise = max(diff(A[0][0], A[1][0]), diff(A[0][0], A[2][0]))
                box = None
                if best > 0:
                    pair = min(((diff(a[0], b[0]), a[0], b[0]) for a in A for b in B if a[0].size == b[0].size), key=lambda t: t[0], default=None)
                    if pair: box = ImageChops.difference(pair[1], pair[2]).convert('L').point(lambda v: 255 if v > 16 else 0).getbbox()
                ok = B[0][1] == 200 and best >= 0 and (best == 0 or (noise > 0 and best <= noise * 1.2) or best <= 2000)
                print(json.dumps({'phone': phone, 'page': path, 'status': [x[1] for x in B], 'best_diff': best, 'noise': noise, 'box': box, 'ok': ok}))
                if not ok: bad.append((phone, path))
            if phone:
                before = taps(ctx, f'?tjfix=0&r={rnd}'); after = taps(ctx, f'?tjfix=1&r={rnd}')
                print('TAPS without fix', json.dumps(before)); print('TAPS with fix', json.dumps(after))
                if any(v != 'opened job' for k, v in after.items() if ('company' in k or 'location' in k) and v != 'not on page'): bad.append('card taps')
                if any(not (isinstance(v, int) and -5 <= v <= 120) for k, v in after.items() if k.startswith('section')): bad.append('section links')
            ctx.close()
        br.close()
    return bad
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'off': off(); sys.exit(0)
    install(False); bad = check()
    if bad: print('PREVIEW FAILED', bad); off(); sys.exit(1)
    print('PREVIEW OK')
    if mode == 'live':
        install(True); time.sleep(20)
        for path in ('/', '/jobs/', '/category/software-engineering/', '/cv-builder/'):
            r = requests.get(SITE + path + f'?chk={time.time()}', headers={'User-Agent': 'Mozilla/5.0 Chrome/131'}, timeout=60)
            print('live check', path, r.status_code, 'tapfix script present', 'tj360-tapfix' in r.text)
            if r.status_code != 200: off(); raise SystemExit('page not 200; switched off')
        print('LIVE OK')
