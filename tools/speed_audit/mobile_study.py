"""Read-only phone study: one-tap test, blocked taps, overflow, small tap targets, screenshots.
Usage: python mobile_study.py OUTDIR URL [URL ...]"""
import json, sys, re, os
from playwright.sync_api import sync_playwright

outdir, urls = sys.argv[1], sys.argv[2:]
os.makedirs(outdir + '/shots', exist_ok=True)
CHECK = r'''() => {
  const vw = innerWidth, vh = innerHeight;
  const sel = 'a[href], button, [role=button], [onclick], summary, label[for], .menu-toggle, [aria-expanded]';
  const els = [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= vh && r.left >= 0 && r.right <= vw && cs.visibility !== 'hidden' && cs.display !== 'none'; });
  const blocked = [], small = [];
  for (const e of els) { const r = e.getBoundingClientRect(); const x = r.left + r.width/2, y = r.top + r.height/2;
    const hit = document.elementFromPoint(x, y);
    if (hit && hit !== e && !e.contains(hit) && !hit.contains(e)) {
      const d = h => (h.tagName.toLowerCase() + (h.id ? '#' + h.id : '') + (typeof h.className === 'string' && h.className ? '.' + h.className.trim().split(/\s+/).slice(0,3).join('.') : ''));
      let chain = [], c = hit; for (let i = 0; c && i < 4; i++, c = c.parentElement) chain.push(d(c));
      blocked.push({el: d(e), text: (e.innerText || e.getAttribute('aria-label') || '').trim().slice(0, 50), covered_by: chain.join(' < '), pos: getComputedStyle(hit).position, z: getComputedStyle(hit).zIndex}); }
    if ((r.width < 32 || r.height < 32) && (e.innerText || '').trim().length < 40) small.push((e.innerText || e.getAttribute('aria-label') || e.tagName).trim().slice(0, 30) + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  const over = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.right > vw + 2 && r.width > 0 && getComputedStyle(e).position !== 'fixed'; })
     .slice(0, 12).map(e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).slice(0,2).join('.') : '') + ` right=${Math.round(e.getBoundingClientRect().right)}`);
  const hoverRules = [];
  for (const ss of document.styleSheets) { let rules; try { rules = ss.cssRules; } catch (e) { continue; }
    for (const r of rules || []) { if (r.selectorText && /:hover/.test(r.selectorText) && /display|visibility|opacity|transform|max-height/.test(r.style ? r.style.cssText : '')) hoverRules.push(r.selectorText.slice(0, 100)); } }
  return {scrollWidth: document.documentElement.scrollWidth, vw, links_in_view: els.length, blocked, small: small.slice(0, 25), small_count: small.length, overflow: over, hover_reveal_rules: hoverRules.slice(0, 30)};
}'''

def desc(loc):
    try:
        return loc.evaluate("e => (e.innerText || e.getAttribute('aria-label') || e.className || e.tagName).toString().trim().slice(0,60)")
    except Exception:
        return '?'

res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    dev = p.devices['Pixel 7']
    ctx = b.new_context(**dev)
    for u in urls:
        if u == 'JOB':
            pg = ctx.new_page(); pg.goto('https://www.techjobs360.com/', wait_until='domcontentloaded', timeout=90000)
            hrefs = pg.eval_on_selector_all('a[href*="/job/"]', 'els => els.map(e => e.href)'); pg.close()
            u = next((h for h in hrefs if re.search(r'/job/[^/]+/?$', h)), None)
            if not u: continue
        slug = re.sub(r'[^a-z0-9]+', '_', u.lower().split('//', 1)[1])[:60]
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        pg.on('console', lambda m: errs.append('console: ' + m.text[:160]) if m.type == 'error' else None)
        try:
            pg.goto(u, wait_until='load', timeout=120000); pg.wait_for_timeout(3000)
        except Exception as e:
            res.append({'url': u, 'error': str(e)[:200]}); pg.close(); continue
        pg.screenshot(path=f'{outdir}/shots/{slug}_top.png')
        pg.screenshot(path=f'{outdir}/shots/{slug}_full.png', full_page=True)
        study = {'url': u, 'js_errors': errs[:15], 'positions': []}
        h = pg.evaluate('document.documentElement.scrollHeight')
        for y in (0, 700, 1500, 2600, 4000):
            if y > h: break
            pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(600)
            study['positions'].append({'y': y, **pg.evaluate(CHECK)})
        pg.close()
        # one-tap test on up to 12 tappable things near the top half of the page
        taps = []
        probe = ctx.new_page(); probe.goto(u, wait_until='load', timeout=120000); probe.wait_for_timeout(2500)
        cands = probe.evaluate(r'''() => { const out = []; const seen = new Set();
          const want = 'button, [role=button], [aria-expanded], summary, .menu-toggle, a[href*="/job/"], a[href*="/category/"], .job_listing a, article a, .td-module-title a, a.btn, a[class*=apply]';
          document.querySelectorAll(want).forEach((e, i) => { const r = e.getBoundingClientRect();
             if (r.width < 4 || r.height < 4 || r.top < 0 || r.top > 3000) return;
             const key = (e.innerText||'').trim().slice(0,30) + e.tagName; if (seen.has(key)) return; seen.add(key);
             e.setAttribute('data-tapprobe', String(i)); out.push(String(i)); });
          return out.slice(0, 14); }''')
        probe.close()
        for c in cands:
            tp = ctx.new_page()
            try:
                tp.goto(u, wait_until='load', timeout=120000); tp.wait_for_timeout(2500)
                # re-mark same element index on the fresh page
                tp.evaluate(r'''(c) => { const want = 'button, [role=button], [aria-expanded], summary, .menu-toggle, a[href*="/job/"], a[href*="/category/"], .job_listing a, article a, .td-module-title a, a.btn, a[class*=apply]';
                   const seen = new Set(); document.querySelectorAll(want).forEach((e, i) => { if (String(i) === c) e.setAttribute('data-tapprobe', c); }); }''', c)
                loc = tp.locator(f'[data-tapprobe="{c}"]').first
                if loc.count() == 0: tp.close(); continue
                loc.scroll_into_view_if_needed(timeout=5000); tp.wait_for_timeout(300)
                d = desc(loc); before_url = tp.url
                before = tp.evaluate("() => ({vis: [...document.querySelectorAll('nav, .menu, ul, [aria-expanded], .td-mobile-content, dialog, .modal, details')].filter(e => e.offsetParent !== null).length, exp: [...document.querySelectorAll('[aria-expanded=true]')].length, h: document.body.innerText.length, open: [...document.querySelectorAll('details[open]')].length})")
                box = loc.bounding_box()
                tp.touchscreen.tap(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
                tp.wait_for_timeout(2500)
                after_url = tp.url
                after = tp.evaluate("() => ({vis: [...document.querySelectorAll('nav, .menu, ul, [aria-expanded], .td-mobile-content, dialog, .modal, details')].filter(e => e.offsetParent !== null).length, exp: [...document.querySelectorAll('[aria-expanded=true]')].length, h: document.body.innerText.length, open: [...document.querySelectorAll('details[open]')].length})") if after_url == before_url else None
                if after_url != before_url: outcome = 'navigated'
                elif after != before: outcome = 'changed'
                else:
                    tp.touchscreen.tap(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); tp.wait_for_timeout(2500)
                    outcome = 'NOTHING on 1st tap; 2nd tap ' + ('navigated' if tp.url != before_url else 'changed' if tp.evaluate("() => document.body.innerText.length") != before['h'] else 'nothing')
                taps.append({'target': d, 'outcome': outcome, 'to': after_url if after_url != before_url else ''})
            except Exception as e:
                taps.append({'target': c, 'outcome': 'error ' + str(e)[:120]})
            tp.close()
        study['taps'] = taps
        res.append(study)
        bl = sum(len(pz['blocked']) for pz in study['positions'])
        print(f"\n## {u}\n  js errors {len(errs)}: {errs[:3]}\n  overflow(sideways scroll): {[pz['scrollWidth'] for pz in study['positions']][:1]} vs {study['positions'][0]['vw'] if study['positions'] else '?'}  {study['positions'][0]['overflow'][:5] if study['positions'] else ''}\n  blocked taps {bl}: {[x for pz in study['positions'] for x in pz['blocked']][:6]}\n  small targets {sum(pz['small_count'] for pz in study['positions'])}\n  hover-reveal rules {len(study['positions'][0]['hover_reveal_rules']) if study['positions'] else 0}")
        for t in taps: print('   tap:', t)
    b.close()
json.dump(res, open(outdir + '/mobile_study.json', 'w'), indent=1)
