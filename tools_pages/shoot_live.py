"""Pictures and real computed styles of the live salary tool pages (read-only for the site).

Usage: python tools_pages/shoot_live.py <label>
Writes stats/screens/tools-<label>-<slug>-<mobile|desktop>.png (the tool block only)
and stats/tools_ui/<label>.json: HTTP status, fonts loaded, and for headings, text,
labels and tables the font family, size, weight, letter spacing and colour the
browser uses, plus whether anything is wider than the screen.
"""
import json
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

LABEL = re.sub(r"[^a-z0-9_-]", "", (sys.argv[1] if len(sys.argv) > 1 else "shot").lower()) or "shot"
SITE = os.getenv("TJ_SITE", "https://www.techjobs360.com")
SLUGS = ["in-hand-salary-calculator", "tech-salary-calculator", "remote-income-calculator",
         "notice-period-calculator", "gratuity-calculator", "job-offer-comparison-calculator",
         "hourly-salary-converter", "salary-tools"]
PROBES = {"h1": "h1", "tool_h2": ".tjc h2", "section_h2": ".tjc .tjc-sec h2", "card_h2": ".tjc .tjc-card h2",
          "lead": ".tjc .tjc-lead", "para": ".tjc .tjc-sec p", "label": ".tjc label", "input": ".tjc input",
          "big_value": ".tjc .tjc-big .v", "td": ".tjc td", "th": ".tjc th", "summary": ".tjc summary"}

JS = """(probes) => {
  const out = {fonts_loaded: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '') + ' ' + f.weight)
      .filter((v, i, a) => a.indexOf(v) === i).slice(0, 30), styles: {}};
  for (const [k, sel] of Object.entries(probes)) {
    const e = document.querySelector(sel);
    if (!e) { out.styles[k] = null; continue; }
    const c = getComputedStyle(e), r = e.getBoundingClientRect();
    out.styles[k] = {text: (e.innerText || e.value || '').trim().slice(0, 60), family: c.fontFamily, size: c.fontSize,
      weight: c.fontWeight, spacing: c.letterSpacing, line: c.lineHeight, color: c.color, transform: c.textTransform,
      border_bottom: c.borderBottomWidth + ' ' + c.borderBottomStyle, margin: c.marginTop + ' / ' + c.marginBottom,
      width: Math.round(r.width)};
  }
  const tool = document.querySelector('.tjc');
  out.tool_found = !!tool;
  out.page_scroll_width = document.documentElement.scrollWidth;
  out.viewport_width = window.innerWidth;
  out.too_wide = [...document.querySelectorAll('.tjc table, .tjc .tjc-scroll')].map(t => ({
    tag: t.tagName.toLowerCase() + (t.className ? '.' + String(t.className).split(' ').join('.') : ''),
    scroll: t.scrollWidth, client: t.clientWidth})).filter(t => t.scroll > t.client + 1);
  const chain = []; let n = tool;
  while (n && n.tagName !== 'BODY') { chain.push(n.tagName.toLowerCase() + (n.id ? '#' + n.id : '') + (typeof n.className === 'string' && n.className ? '.' + n.className.trim().split(/\\s+/).slice(0, 4).join('.') : '')); n = n.parentElement; }
  out.ancestors = chain.slice(0, 8);
  out.body_class = document.body.className.split(/\\s+/).slice(0, 12).join(' ');
  return out;
}"""


def main():
    os.makedirs("stats/screens", exist_ok=True)
    os.makedirs("stats/tools_ui", exist_ok=True)
    report = {"label": LABEL, "taken_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": {}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for slug in SLUGS:
            report["pages"][slug] = {}
            for kind, vp, mobile in (("mobile", {"width": 390, "height": 844}, True), ("desktop", {"width": 1280, "height": 900}, False)):
                if kind == "desktop" and slug != "in-hand-salary-calculator":
                    continue
                ctx = b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                                    user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) "
                                                "Chrome/131.0 Mobile Safari/537.36 tj360-screenshot") if mobile else
                                               "Mozilla/5.0 (tj360-screenshot; +https://www.techjobs360.com)")
                pg = ctx.new_page()
                url = f"{SITE}/{slug}/?tjfresh={int(time.time())}"
                rec = {}
                try:
                    resp = pg.goto(url, wait_until="domcontentloaded", timeout=60000)
                    rec["status"] = resp.status if resp else None
                    pg.wait_for_timeout(3500)
                    pg.evaluate("document.fonts.ready")
                    rec.update(pg.evaluate(JS, PROBES))
                    tool = pg.locator(".tjc").first
                    if tool.count():
                        tool.screenshot(path=f"stats/screens/tools-{LABEL}-{slug}-{kind}.png")
                    else:
                        pg.screenshot(path=f"stats/screens/tools-{LABEL}-{slug}-{kind}.png")
                except Exception as e:  # keep going: one page failing must not hide the rest
                    rec["error"] = str(e)[:300]
                report["pages"][slug][kind] = rec
                print(LABEL, slug, kind, rec.get("status"), rec.get("error", ""))
                ctx.close()
        b.close()
    with open(f"stats/tools_ui/{LABEL}.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
