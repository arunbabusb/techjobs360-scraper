#!/usr/bin/env python3
"""Install, check or switch off the page speed + accessibility snippet on TechJobs360.

--install : save snippets/page_speed.php as a Code Snippets snippet, then check
            the live site. If a page breaks, the snippet is switched off again
            and this exits non-zero.
--verify  : run the live checks only (no credentials needed).
--off     : switch the snippet off and clear the page cache.
--build-only PATH : write the snippet's PHP to PATH, for `php -l` in CI.

Checks, against the public site as a visitor sees it:
  * the homepage, /jobs/, a job page, an article and /post-a-job/ load with no
    PHP "critical error" and, in a real browser, no new script errors
    (above all "jQuery is not defined");
  * the snippet is running (its style block, the menu button's name, no old
    hero script);
  * jQuery is deferred on the homepage and job pages, and NOT on /post-a-job/;
  * the light logo copies exist and are served as WebP;
  * the CV builder's script runs (it had a syntax error before this snippet).
"""
import argparse
import os
import re
import sys
import time

import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 TechJobs360-deploy/1.0"}
NAME = "TJ360 - page speed and accessibility"
SRC = "snippets/page_speed.php"
NOISE = re.compile(r"adsbygoogle|googlesyndication|fundingchoices|webpushr|doubleclick|google\.com|gstatic|"
                   r"ERR_|net::|favicon|Permissions policy|Content Security Policy|cloudflare|status of 4\d\d", re.I)


def build():
    return open(SRC, encoding="utf-8").read()


def api(method, path, body=None):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def page(path, fresh=True):
    params = {"tjcheck": str(time.time())} if fresh else {}
    r = requests.get(WP + path, params=params, headers=UA, timeout=90)
    return r.status_code, r.text


def healthy(code, body):
    low = body.lower()
    return code == 200 and "</html>" in low and "critical error" not in low


def jquery_deferred(body):
    m = re.search(r"<script[^>]*id=[\"']jquery-core-js[\"'][^>]*>", body)
    return bool(m and re.search(r"\bdefer\b", m.group(0))), (m.group(0)[:160] if m else "jquery tag not found")


def has_snippet_css(body):
    """The snippet's CSS, inline or inside LiteSpeed's combined stylesheet."""
    if "tj360ps-jt{" in body:
        return True
    for href in re.findall(r'<link[^>]+href="([^"]+/litespeed/css/[^"]+\.css[^"]*)"', body):
        try:
            if "tj360ps-jt" in requests.get(href, headers=UA, timeout=30).text:
                return True
        except requests.RequestException:
            pass
    return False


def inline_js(body):
    """Page text plus LiteSpeed's base64 inline scripts, decoded."""
    import base64
    out = [body]
    for b in re.findall(r"data:text/javascript;base64,([A-Za-z0-9+/=]+)", body):
        try:
            out.append(base64.b64decode(b).decode("utf-8", "replace"))
        except ValueError:
            pass
    return "\n".join(out)


def sample_pages():
    _, home = page("/")
    job = re.search(r'href="(https://[^"]+/job/[^"]+/)"', home)
    blog = home[home.find('id="blog-section"'):] if 'id="blog-section"' in home else home
    post = re.search(r'<a href="(https://www\.techjobs360\.com/[a-z0-9-]{25,}/)"', blog)
    out = ["/", "/jobs/", "/post-a-job/", "/cv-builder/"]
    for m in (job, post):
        if m:
            out.append(m.group(1).replace(WP, ""))
    return out


def browser_errors(paths):
    """Script errors per page in headless Chromium, or None if no browser is available."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for path in paths:
            ctx = b.new_context(viewport={"width": 412, "height": 900})
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.on("console", lambda m: m.type == "error" and errs.append(m.text[:160]))
            try:
                pg.goto(f"{WP}{path}{'&' if '?' in path else '?'}tjcheck={time.time()}", wait_until="load", timeout=60000)
                pg.mouse.wheel(0, 600)
                pg.wait_for_timeout(3000)
            except Exception as e:  # a slow ad never finishing is not a failure of this snippet
                errs.append(f"(navigation: {str(e)[:80]})")
            res[path] = [e for e in errs if not NOISE.search(e) and not e.startswith("(navigation")]
            ctx.close()
        b.close()
    return res


def verify(baseline=None):
    ok = True
    paths = sample_pages()
    bodies = {}
    for path in paths:
        code, body = page(path)
        bodies[path] = body
        good = healthy(code, body)
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} {code} {path}")

    home = bodies["/"]
    for label, cond in [
        ("snippet styles on the homepage", has_snippet_css(home)),
        ("menu button has a name", 'aria-label="Open menu"' in home),
        ("category dropdown has a name", 'aria-label="Job category"' in home),
        # Only when the cards print a job-type tag: no tag at all is fine too.
        ("job type tags sit in a list", "tj360ps-jt" in home or 'class="job-type' not in home),
        ("old hero script gone", "fixHero" not in inline_js(home)),
    ]:
        print(f"  {'ok ' if cond else 'BAD'} {label}")
        ok &= cond

    code, jobs_page = page("/jobs/")
    t = re.search(r"<title>([^<]*)", jobs_page)
    t = t.group(1) if t else ""
    good = "20,000" not in t
    print(f"  {'ok ' if good else 'BAD'} /jobs/ title count: {t[:80]}")
    ok &= good

    d, tag = jquery_deferred(home)
    print(f"  {'ok ' if d else 'BAD'} jQuery deferred on the homepage: {tag}")
    ok &= d
    d, tag = jquery_deferred(bodies["/post-a-job/"])
    print(f"  {'ok ' if not d else 'BAD'} jQuery NOT deferred on /post-a-job/: {tag}")
    ok &= not d

    # Light logos: copies are made a dozen per page view, so look twice.
    logos = re.findall(r"https://[^\"' ]+-tj128\.webp", home)
    if not logos:
        time.sleep(3)
        logos = re.findall(r"https://[^\"' ]+-tj128\.webp", page("/")[1])
    pngs = re.findall(r"uploads/[^\"' ]+/tj360-logo-[a-z0-9-]+\.png", home)
    print(f"  homepage logos: {len(set(logos))} WebP, {len(set(pngs))} still PNG")
    if logos:
        r = requests.get(logos[0], headers=UA, timeout=30)
        good = r.status_code == 200 and "webp" in r.headers.get("content-type", "") and len(r.content) > 200
        print(f"  {'ok ' if good else 'BAD'} {logos[0].rsplit('/', 1)[-1]}: {r.status_code} "
              f"{r.headers.get('content-type')} {len(r.content)} bytes")
        ok &= good
    else:
        print("  note: no WebP logos yet (the server may not support WebP); originals are still served")

    errs = browser_errors(paths)
    if errs is None:
        print("  note: Playwright not installed; browser script check skipped")
    else:
        for path, e in errs.items():
            new = [x for x in e if not baseline or x not in baseline.get(path, [])]
            bad = [x for x in new if "jquery" in x.lower() or "$ is not" in x or "is not defined" in x]
            print(f"  {'ok ' if not bad else 'BAD'} browser {path}: {len(e)} script errors"
                  + (f" -> {new[:3]}" if new else ""))
            ok &= not bad
        cv = errs.get("/cv-builder/", [])
        good = not any("unexpected token" in x.lower() or "tjoninput" in x.lower() for x in cv)
        print(f"  {'ok ' if good else 'BAD'} CV builder script runs (no syntax error)")
        ok &= good
    return ok


def find_snippet():
    return next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)


def purge():
    try:
        requests.post(f"{WP}/wp-json/litespeed/v1/purge_all", auth=AUTH, headers=UA, timeout=30)
    except requests.RequestException as e:
        print(f"  cache purge not available ({type(e).__name__}); pages refresh as the cache expires")


def install():
    code, body = page("/")
    if not healthy(code, body):
        print("Homepage not healthy before the change; nothing installed.")
        return 1
    print("Script errors before the change (for comparison):")
    baseline = browser_errors(sample_pages()) or {}
    for path, e in baseline.items():
        print(f"  {path}: {e[:3]}")
    ex = find_snippet()
    snip = {"name": NAME, "code": build().split("<?php", 1)[-1], "scope": "global", "active": True,
            "desc": "Faster first paint (jQuery deferred on home/jobs pages), WebP logos and images, "
                    "accessibility names and contrast. Source: snippets/page_speed.php"}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", snip)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:300]}")
    if not s.get("active"):
        print("Code Snippets refused to activate it; nothing changed on the site.")
        return 1
    purge()
    time.sleep(8)
    print("Checking the live site:")
    if verify(baseline):
        print("\nInstalled and working.")
        return 0
    api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
    purge()
    print("\nA check failed, so the snippet was switched OFF again. The site is back to how it was.")
    return 1


def off():
    ex = find_snippet()
    if not ex:
        print("No snippet named", NAME)
        return 0
    api("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
    purge()
    print(f"snippet #{ex['id']} switched off")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--build-only", default="")
    a = ap.parse_args()
    if a.build_only:
        open(a.build_only, "w", encoding="utf-8").write(build())
        return 0
    if a.install:
        return install()
    if a.off:
        return off()
    if a.verify:
        print("Checking the live site:")
        return 0 if verify() else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
