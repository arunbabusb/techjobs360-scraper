"""Render each built tool page in Chromium, type inputs, and check results and JS errors."""
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0
def page_for(pw, slug, errs):
    b = pw.chromium.launch(); p = b.new_page(viewport={"width": 390, "height": 900})
    p.on("pageerror", lambda e: errs.append(str(e)))
    html = open(os.path.join(HERE, "out", f"{slug}.html"), encoding="utf-8").read()
    p.set_content(f"<!doctype html><html><head><meta charset=utf-8></head><body>{html}</body></html>")
    return b, p
def check(name, cond, got=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name + (f"  [{got}]" if got else ""))
    fails += 0 if cond else 1
with sync_playwright() as pw:
    errs = []
    b, p = page_for(pw, "in-hand-salary-calculator", errs)
    t = p.inner_text("#ih-compare"); check("12L CTC: new regime tax 0", "new regime ₹0" in t, t)
    p.fill("#ih-ctc", "2000000"); p.dispatch_event("#ih-ctc", "input")
    m = p.inner_text("#ih-month"); check("20L CTC shows monthly", "/ month" in m, m)
    p.select_option("#ih-regime", "old"); check("old regime fields shown", p.is_visible("#ih-80c"))
    p.click("text=6 L"); check("chip sets CTC", p.input_value("#ih-ctc") == "600000")
    p.select_option("#ih-regime", "new")
    p.fill("#ih-ctc", "2400000"); p.dispatch_event("#ih-ctc", "input")
    p.fill("#ih-var", "240000"); p.dispatch_event("#ih-var", "input")
    check("without-variable tile", p.inner_text("#ih-fix-m") == "₹1,38,204 / month", p.inner_text("#ih-fix-m"))
    check("variable after tax shown", "Variable after tax" in p.inner_text("#ih-var-net"), p.inner_text("#ih-var-net"))
    p.eval_on_selector("#ih-payout", "e => { e.value = 50; e.dispatchEvent(new Event('input')) }")
    check("payout 50% of 2.4L", "₹1,20,000" in p.inner_text("#ih-payout-v"), p.inner_text("#ih-payout-v"))
    check("currency switch buttons", p.locator("#tjc-inhand .ih-cur button").count() == 4)
    p.screenshot(path=os.path.join(HERE, "out", "inhand.png"), full_page=True); b.close()
    b, p = page_for(pw, "tech-salary-calculator", errs)
    d = p.inner_text("#hk-diff"); check("hike shows diff", "/ month" in d, d)
    check("hike table rows", p.locator("#hk-table tr").count() == 9)
    p.screenshot(path=os.path.join(HERE, "out", "hike.png"), full_page=True); b.close()
    b, p = page_for(pw, "remote-income-calculator", errs)
    check("remote: $40x20x48=38,400", p.inner_text("#rm-usd") == "$38,400", p.inner_text("#rm-usd"))
    check("remote: 44ADA taxable 50%", p.inner_text("#rm-taxable") == "₹16,89,600", p.inner_text("#rm-taxable"))
    p.screenshot(path=os.path.join(HERE, "out", "remote.png"), full_page=True); b.close()
    b, p = page_for(pw, "notice-period-calculator", errs)
    p.fill("#np-date", "2026-12-01"); p.dispatch_event("#np-date", "input")
    check("notice 90 days from 1 Dec -> 28 Feb", "28 Feb" in p.inner_text("#np-last"), p.inner_text("#np-last"))
    p.fill("#np-join", "2027-02-01"); p.dispatch_event("#np-join", "input")
    check("buyout 28 days x 50000/30", p.inner_text("#np-amt") == "₹46,667", p.inner_text("#np-bdays") + " " + p.inner_text("#np-amt"))
    p.screenshot(path=os.path.join(HERE, "out", "notice.png"), full_page=True); b.close()
    b, p = page_for(pw, "gratuity-calculator", errs)
    check("gratuity 50k x15/26 x7 = 2,01,923", p.inner_text("#gr-amt") == "₹2,01,923", p.inner_text("#gr-amt"))
    p.fill("#gr-y", "3"); p.dispatch_event("#gr-y", "input")
    check("3 yrs permanent not eligible", "Not yet" in p.inner_text("#gr-elig"))
    p.screenshot(path=os.path.join(HERE, "out", "gratuity.png"), full_page=True); b.close()
    check("no JS errors", not errs, "; ".join(errs)[:300])
sys.exit(1 if fails else 0)
