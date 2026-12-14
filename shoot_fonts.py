"""Phone pictures and real heading/text fonts of a few typical TechJobs360 pages (read-only).

Usage: python shoot_fonts.py <label>
Pages: home, jobs list, newest job, newest article, the in-hand salary tool.
Writes stats/fonts/<label>.json and stats/screens/fonts-<label>-<page>.png (top of the page, phone size).
"""
import json
import os
import re
import sys
import time

import requests
from playwright.sync_api import sync_playwright

LABEL = re.sub(r"[^a-z0-9_-]", "", (sys.argv[1] if len(sys.argv) > 1 else "shot").lower()) or "shot"
SITE = os.getenv("TJ_SITE", "https://www.techjobs360.com")
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 tj360-screenshot"


def newest(rest_path):
    try:
        r = requests.get(f"{SITE}/wp-json/wp/v2/{rest_path}?per_page=1&_fields=link", timeout=30, headers={"User-Agent": UA})
        items = r.json()
        return items[0]["link"] if isinstance(items, list) and items else None
    except Exception:
        return None


JS = """() => {
  const pick = sel => { const e = document.querySelector(sel); if (!e) return null; const c = getComputedStyle(e);
    return {text: (e.innerText || '').trim().slice(0, 50), family: c.fontFamily.slice(0, 70), size: c.fontSize, weight: c.fontWeight,
            spacing: c.letterSpacing, synthesis: c.fontSynthesis || ''}; };
  return {
    fonts_loaded: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '') + ' ' + f.weight)
      .filter((v, i, a) => a.indexOf(v) === i).slice(0, 20),
    heading_var: getComputedStyle(document.documentElement).getPropertyValue('--tj-font-heading').trim().slice(0, 80),
    override_present: !!document.getElementById('tj360-heading-font'),
    h1: pick('h1'), h2: pick('.entry-content h2, main h2, h2'), h3: pick('.entry-content h3, main h3, h3'),
    para: pick('.entry-content p, main p'),
    page_scroll_width: document.documentElement.scrollWidth, viewport_width: window.innerWidth
  };
}"""


def main():
    pages = {"home": f"{SITE}/", "jobs": f"{SITE}/jobs/", "job": newest("job-listings"), "article": newest("posts"),
             "inhand": f"{SITE}/in-hand-salary-calculator/"}
    os.makedirs("stats/fonts", exist_ok=True)
    os.makedirs("stats/screens", exist_ok=True)
    report = {"label": LABEL, "taken_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": {}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, url in pages.items():
            if not url:
                report["pages"][name] = {"error": "no url"}
                continue
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
            pg = ctx.new_page()
            rec = {"url": url}
            try:
                sep = "&" if "?" in url else "?"
                resp = pg.goto(f"{url}{sep}tjfresh={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
                rec["status"] = resp.status if resp else None
                pg.wait_for_timeout(4000)
                pg.evaluate("document.fonts.ready")
                rec.update(pg.evaluate(JS))
                pg.screenshot(path=f"stats/screens/fonts-{LABEL}-{name}.png")
            except Exception as e:
                rec["error"] = str(e)[:300]
            report["pages"][name] = rec
            print(LABEL, name, rec.get("status"), rec.get("error", ""))
            ctx.close()
        b.close()
    with open(f"stats/fonts/{LABEL}.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
