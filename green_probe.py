"""Read-only: every place a green colour shows on typical TechJobs360 pages (for the blue restyle).

Usage: python green_probe.py <label>   -> stats/contrast/greens-<label>.json
Lists, per page and width, each distinct (element path, property, colour) where text, background
or border colour is green, plus :root custom properties that hold a green.
"""
import json, os, re, sys, time
import requests
from playwright.sync_api import sync_playwright
from contrast_check import SITE, UA, newest

LABEL = re.sub(r"[^a-z0-9_-]", "", (sys.argv[1] if len(sys.argv) > 1 else "probe").lower()) or "probe"
JS = r"""() => {
  const parse = s => { const m = s && s.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return {r:p[0], g:p[1], b:p[2], a: p.length > 3 ? p[3] : 1}; };
  const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const green = c => c && c.a > 0.05 && c.g > c.r + 25 && c.g > c.b + 15;
  const path = el => { const parts = []; let e = el;
    for (let i = 0; i < 3 && e && e.nodeType === 1 && e.tagName !== 'BODY'; i++) {
      let s = e.tagName.toLowerCase(); if (e.id) s += '#' + e.id;
      const cl = [...e.classList].slice(0, 3); if (cl.length) s += '.' + cl.join('.'); parts.unshift(s); e = e.parentElement; }
    return parts.join(' > '); };
  const out = {}, add = (k, v) => { out[k] = out[k] || v; };
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('ins,iframe,script,style,noscript,.webpushr-container')) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    const cs = getComputedStyle(el);
    const txt = [...el.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim());
    const checks = [['color', cs.color, txt || el.tagName === 'svg'], ['background', cs.backgroundColor, true],
                    ['border', cs.borderTopColor, parseFloat(cs.borderTopWidth) > 0], ['border-left', cs.borderLeftColor, parseFloat(cs.borderLeftWidth) > 0],
                    ['bgimage', cs.backgroundImage, cs.backgroundImage !== 'none']];
    for (const [prop, val, on] of checks) {
      if (!on) continue;
      if (prop === 'bgimage') { const ms = (val.match(/rgba?\([^)]+\)/g) || []).map(parse).filter(green);
        if (ms.length) add(path(el) + ' | bgimage', {prop, colours: ms.map(hex), text: (el.innerText||'').trim().slice(0,30)}); continue; }
      const c = parse(val); if (green(c)) add(path(el) + ' | ' + prop + ' ' + hex(c), {prop, colour: hex(c), text: txt ? (el.innerText||'').trim().slice(0,30) : ''});
    }
  }
  const vars = {}; const rs = getComputedStyle(document.documentElement);
  for (const sh of document.styleSheets) { let rules; try { rules = sh.cssRules; } catch (e) { continue; }
    for (const ru of rules || []) { if (ru.selectorText && /(^|,)\s*(:root|html)/.test(ru.selectorText) && ru.style) {
      for (const n of ru.style) if (n.startsWith('--')) vars[n] = rs.getPropertyValue(n).trim(); } } }
  const gv = {}; for (const [k, v] of Object.entries(vars)) if (/#(1[0-9a-f]a34a|15803d|166534|22c55e|16a34a|059669|10b981)/i.test(v) || /green/i.test(k)) gv[k] = v;
  return {items: out, root_vars: gv};
}"""

def main():
    stamp = str(int(time.time()))
    pages = {"home": f"{SITE}/", "jobs": f"{SITE}/jobs/", "job": newest("job-listings?per_page=1&_fields=link"),
             "guide": newest("posts?categories=245&per_page=1&_fields=link"), "inhand": f"{SITE}/in-hand-salary-calculator/",
             "news": f"{SITE}/career-news/", "category": f"{SITE}/category/software-engineering/"}
    rep = {"label": LABEL, "pages": {}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, url in pages.items():
            if not url: continue
            for view, vp, mob in (("desktop", {"width": 1366, "height": 900}, False), ("phone", {"width": 390, "height": 844}, True)):
                ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, user_agent=UA); pg = ctx.new_page()
                rec = {"url": url}
                try:
                    res = pg.goto(url + ("&" if "?" in url else "?") + "tjcb=" + stamp, wait_until="domcontentloaded", timeout=60000)
                    rec["status"] = res.status if res else None; pg.wait_for_timeout(2500)
                    rec.update(pg.evaluate(JS))
                except Exception as e:
                    rec["error"] = str(e)[:200]
                rep["pages"][f"{name}-{view}"] = rec; ctx.close()
        b.close()
    os.makedirs("stats/contrast", exist_ok=True)
    json.dump(rep, open(f"stats/contrast/greens-{LABEL}.json", "w"), indent=1, ensure_ascii=False)
    for k, v in rep["pages"].items(): print(k, v.get("status"), len(v.get("items") or {}))

if __name__ == "__main__":
    main()
