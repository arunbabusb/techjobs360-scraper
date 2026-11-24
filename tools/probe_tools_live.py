"""Read-only: open each live tool page on a phone-sized browser, check results render and no JS errors; list header menu links."""
from playwright.sync_api import sync_playwright
BASE = "https://www.techjobs360.com"
checks = {
    "/in-hand-salary-calculator/": ("#ih-compare", "new regime ₹0"),
    "/tech-salary-calculator/": ("#hk-diff", "/ month"),
    "/remote-income-calculator/": ("#rm-usd", "$38,400"),
    "/notice-period-calculator/": ("#np-last", "20"),
    "/gratuity-calculator/": ("#gr-amt", "₹2,01,923"),
    "/salary-tools/": ("body", "Gratuity calculator"),
}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for path, (sel, want) in checks.items():
        p = b.new_page(viewport={"width": 390, "height": 900})
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)[:120]))
        r = p.goto(BASE + path + "?v=1", wait_until="load")
        p.wait_for_timeout(2500)
        try:
            got = p.inner_text(sel)[:120]
        except Exception as e:  # noqa: BLE001
            got = f"missing: {e}"[:120]
        ok = want in got
        print(f"::notice title={'OK' if ok else 'CHECK'} {r.status} {path}::{got!r} errors={errs[:3]}")
        p.screenshot(path=f"/tmp/{path.strip('/')}.png", full_page=False)
        p.close()
    p = b.new_page(viewport={"width": 1280, "height": 900})
    p.goto(BASE + "/", wait_until="load")
    links = p.eval_on_selector_all("header a, nav a", "els=>els.map(e=>e.textContent.trim()+' '+e.getAttribute('href')).filter(t=>/salar|tool|calcul|cv/i.test(t))")
    print("::notice title=menu links::" + " | ".join(links)[:1500])
    b.close()
