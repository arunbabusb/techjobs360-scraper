"""Read-only: on a phone-sized browser, do the delayed ad/analytics scripts start after a scroll (and not before)?"""
import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844})
        reqs, errs = [], []
        pg.on("request", lambda r: reqs.append(r.url))
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        pg.on("console", lambda m: errs.append("console: " + m.text[:160]) if m.type == "error" else None)
        await pg.goto("https://www.techjobs360.com/jobs/", wait_until="load")
        await pg.wait_for_timeout(2500)
        before = [u for u in reqs if "googlesyndication" in u or "googletagmanager" in u]
        await pg.mouse.wheel(0, 600)
        await pg.wait_for_timeout(5000)
        after = [u for u in reqs if "googlesyndication" in u or "googletagmanager" in u or "google-analytics" in u
                 or "fundingchoices" in u or "doubleclick" in u]
        ads = await pg.evaluate("document.querySelectorAll('ins.adsbygoogle[data-ad-status], ins.adsbygoogle iframe').length")
        delayed = await pg.evaluate("document.querySelectorAll('script[type=\"tj360/delay\"]').length")
        print(f"::notice title=delay check::before scroll: {len(before)} ad/analytics requests; after scroll: {len(after)} "
              f"(e.g. {[u.split('?')[0][:70] for u in after[:4]]}); ad slots filled/processed: {ads}")
        await b.close()

asyncio.run(main())
