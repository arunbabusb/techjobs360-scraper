"""Read-only: text colour contrast on typical TechJobs360 pages, as a visitor's browser draws them.

Usage: python contrast_check.py <label>
Pages: home, jobs list, newest job, newest career guide, in-hand salary tool, career news;
each at desktop (1366 px) and phone (390 px) width, with a cache-busting query so the
check sees the current page. For every visible piece of text it works out the text colour
and the colour behind it and flags anything under WCAG AA (4.5:1, or 3:1 for large text).
Writes stats/contrast/<label>.json. Exits 1 if a page does not load.
"""
import json
import os
import re
import sys
import time

import requests
from playwright.sync_api import sync_playwright

LABEL = re.sub(r"[^a-z0-9_-]", "", (sys.argv[1] if len(sys.argv) > 1 else "check").lower()) or "check"
SITE = os.getenv("TJ_SITE", "https://www.techjobs360.com")
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 tj360-contrast-check"

JS = r"""() => {
  const parse = s => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return {r:p[0], g:p[1], b:p[2], a: p.length > 3 ? p[3] : 1}; };
  const lin = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const L = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
  const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const blend = (top, under) => ({r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a), a: 1});
  const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const bgOf = el => { const layers = []; let e = el;
    while (e && e.nodeType === 1) { const cs = getComputedStyle(e);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') {
        const bi = parse(cs.backgroundColor); if (!bi || bi.a < 1) return null; }
      const bc = parse(cs.backgroundColor); if (bc && bc.a > 0) { layers.push(bc); if (bc.a >= 1) break; }
      e = e.parentElement; }
    let c = {r:255, g:255, b:255, a:1}; for (let i = layers.length - 1; i >= 0; i--) c = blend(layers[i], c); return c; };
  const path = el => { const parts = []; let e = el;
    for (let i = 0; i < 3 && e && e.nodeType === 1 && e.tagName !== 'BODY'; i++) {
      let s = e.tagName.toLowerCase(); if (e.id) s += '#' + e.id;
      const cl = [...e.classList].slice(0, 2); if (cl.length) s += '.' + cl.join('.'); parts.unshift(s); e = e.parentElement; }
    return parts.join(' > '); };
  const out = [], seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const t = n.nodeValue.trim(); if (t.length < 2) continue;
    const el = n.parentElement; if (!el) continue;
    if (el.closest('ins,iframe,script,style,noscript,svg,[aria-hidden="true"],.webpushr-container,#webpushr-prompt-wrapper')) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    let hidden = false; for (let e = el; e; e = e.parentElement) { if (getComputedStyle(e).display === 'none') { hidden = true; break; } }
    if (hidden) continue;
    const fg0 = parse(cs.color); if (!fg0) continue;
    const bg = bgOf(el); if (!bg) continue;
    const fg = fg0.a < 1 ? blend(fg0, bg) : fg0;
    const size = parseFloat(cs.fontSize), weight = parseInt(cs.fontWeight, 10) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const cr = ratio(fg, bg), need = large ? 3 : 4.5;
    const key = path(el) + '|' + hex(fg) + '|' + hex(bg);
    if (cr < need && !seen.has(key)) { seen.add(key);
      out.push({where: path(el), text: t.slice(0, 40), fg: hex(fg), bg: hex(bg), ratio: Math.round(cr * 100) / 100, size, weight, need}); }
  }
  return out;
}"""


def newest(rest_path):
    try:
        r = requests.get(f"{SITE}/wp-json/wp/v2/{rest_path}", timeout=30, headers={"User-Agent": UA})
        items = r.json()
        return items[0]["link"] if isinstance(items, list) and items else None
    except Exception:
        return None


def main():
    stamp = str(int(time.time()))
    pages = {"home": f"{SITE}/", "jobs": f"{SITE}/jobs/", "job": newest("job-listings?per_page=1&_fields=link"),
             "guide": newest("posts?categories=245&per_page=1&_fields=link"),
             "inhand": f"{SITE}/in-hand-salary-calculator/", "news": f"{SITE}/career-news/"}
    os.makedirs("stats/contrast", exist_ok=True)
    report = {"label": LABEL, "taken_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": {}}
    broken = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, url in pages.items():
            if not url:
                report["pages"][name] = {"error": "no url"}
                continue
            for view, vp, mobile in (("desktop", {"width": 1366, "height": 900}, False), ("phone", {"width": 390, "height": 844}, True)):
                ctx = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, user_agent=UA)
                pg = ctx.new_page()
                rec = {"url": url}
                try:
                    res = pg.goto(url + ("&" if "?" in url else "?") + "tjcb=" + stamp, wait_until="domcontentloaded", timeout=60000)
                    rec["status"] = res.status if res else None
                    pg.wait_for_timeout(2500)
                    rec["contrast_css"] = pg.evaluate("() => !!document.getElementById('tj360-contrast')")
                    rec["low_contrast"] = pg.evaluate(JS)
                except Exception as e:
                    rec["error"] = str(e)[:200]
                if rec.get("status") != 200:
                    broken.append(f"{name}/{view}: {rec.get('status') or rec.get('error')}")
                report["pages"][f"{name}-{view}"] = rec
                ctx.close()
        b.close()
    with open(f"stats/contrast/{LABEL}.json", "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    for k, v in report["pages"].items():
        lows = v.get("low_contrast") or []
        print(f"{k}: status={v.get('status')} fix_css={v.get('contrast_css')} low={len(lows)}")
        for x in lows[:25]:
            print(f"    {x['ratio']:>5} {x['fg']} on {x['bg']} {x['size']}px/{x['weight']} '{x['text']}' @ {x['where']}")
    if broken:
        print("::error::pages not loading: " + "; ".join(broken))
        sys.exit(1)


if __name__ == "__main__":
    main()
