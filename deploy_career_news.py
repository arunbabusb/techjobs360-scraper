#!/usr/bin/env python3
"""Install, check or switch off Career News (India and World) on TechJobs360.

--install : save server_engine/tj360_career_news.php as a Code Snippets snippet,
            collect the first stories, create the /career-news/ page if it is
            missing, add "Career News" to the header menu next to "Career Guide",
            then check the live site. If a check fails, everything this run
            added is undone and this exits non-zero.
--verify  : run the live checks only (no credentials needed).
--refresh : collect stories now (admin call) and print what each feed gave.
--off     : switch the snippet off, set the page to draft, clear the cache.
--rundown-dry : show what today's Career Rundown article would contain.
--rundown-now : write today's Career Rundown now (a draft unless the mode is publish).
--rundown-mode draft|publish|off : how the daily 08:45 IST rundown is saved.
--build-only PATH : write the snippet's PHP to PATH, for `php -l` in CI.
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
NAME = "TJ360 Career News"
SRC = "server_engine/tj360_career_news.php"
SLUG = "career-news"
TITLE = "Career News: India & World"
CONTENT = (
    "<!-- wp:paragraph -->\n<p>The day&#8217;s stories about jobs, hiring, layoffs, pay, skills and the "
    "workplace, from leading Indian and international publishers. Tap a headline to read the full story on "
    "the publisher&#8217;s site.</p>\n<!-- /wp:paragraph -->\n\n"
    "<!-- wp:shortcode -->\n[tj360_career_news]\n<!-- /wp:shortcode -->"
)
MIN_PER_REGION = 5


def build():
    return open(SRC, encoding="utf-8").read()


def api(method, path, body=None, params=None):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, params=params, headers=UA, timeout=180)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def page(path):
    r = requests.get(WP + path, params={"tjcheck": str(time.time())}, headers=UA, timeout=90)
    return r.status_code, r.text


def healthy(code, body):
    low = body.lower()
    return code == 200 and "</html>" in low and "critical error" not in low


def find_snippet():
    return next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)


def purge():
    try:
        requests.post(f"{WP}/wp-json/litespeed/v1/purge_all", auth=AUTH, headers=UA, timeout=30)
    except requests.RequestException as e:
        print(f"  cache purge not available ({type(e).__name__})")


def refresh():
    res = api("POST", "/tj360cn/v1/refresh")
    rep = res.get("report") or {}
    print(f"  refresh (v{res.get('version')}): " + ", ".join(f"{k}={v}" for k, v in rep.items()))
    return rep


def rundown(dry, force=False, mode=""):
    body = {"dry": dry, "force": force}
    if mode:
        body["mode"] = mode
    r = api("POST", "/tj360cn/v1/rundown", body)
    r.pop("html", None)
    print("  rundown:", ", ".join(f"{k}={v}" for k, v in r.items()))
    return r


def ensure_page():
    """Return (page_id, created_now)."""
    found = api("GET", "/wp/v2/pages", params={"slug": SLUG, "status": "publish,draft,private", "context": "edit"})
    if found:
        p = found[0]
        if p.get("status") != "publish":
            api("POST", f"/wp/v2/pages/{p['id']}", {"status": "publish"})
        if "[tj360_career_news" not in (p.get("content", {}).get("raw") or ""):
            api("POST", f"/wp/v2/pages/{p['id']}", {"content": CONTENT})
        print(f"  page #{p['id']} /{SLUG}/ ready")
        return p["id"], False
    p = api("POST", "/wp/v2/pages", {"title": TITLE, "slug": SLUG, "status": "publish", "content": CONTENT,
                                     "comment_status": "closed", "ping_status": "closed"})
    print(f"  page #{p['id']} /{SLUG}/ created")
    return p["id"], True


def ensure_menu_item(page_id):
    """Add 'Career News' after 'Career Guide' in the header menu. Returns the new item id, or None."""
    try:
        items = api("GET", "/wp/v2/menu-items", params={"per_page": 100, "context": "edit"})
    except RuntimeError as e:
        print(f"  note: menu not changed ({str(e)[:120]}); add 'Career News' in Appearance > Menus")
        return None
    title = lambda it: re.sub(r"<[^>]+>", "", (it.get("title") or {}).get("rendered") or "").strip()
    if any(title(it).lower() == "career news" or SLUG in (it.get("url") or "") for it in items):
        print("  menu already links to Career News")
        return None
    guide = next((it for it in items if title(it).lower() == "career guide"), None)
    if not guide:
        print("  note: no 'Career Guide' menu item to sit next to; add 'Career News' in Appearance > Menus")
        return None
    item = api("POST", "/wp/v2/menu-items", {
        "title": "Career News", "type": "post_type", "object": "page", "object_id": page_id,
        "menus": guide["menus"], "parent": guide.get("parent", 0),
        "menu_order": int(guide.get("menu_order") or 0) + 1, "status": "publish"})
    print(f"  menu item #{item['id']} 'Career News' added after 'Career Guide'")
    return item["id"]


def verify():
    ok = True
    code, home = page("/")
    good = healthy(code, home)
    print(f"  {'ok ' if good else 'BAD'} {code} homepage")
    ok &= good
    code, body = page(f"/{SLUG}/")
    good = healthy(code, body)
    print(f"  {'ok ' if good else 'BAD'} {code} /{SLUG}/")
    ok &= good
    for region in ("india", "world"):
        sec = re.search(rf'<section class="tjcn-sec" id="tjcn-{region}".*?</section>', body, re.S)
        n = len(re.findall(r'class="tjcn-card"', sec.group(0))) if sec else 0
        good = n >= MIN_PER_REGION
        print(f"  {'ok ' if good else 'BAD'} {region}: {n} stories")
        ok &= good
    titles = re.findall(r'<h3 class="tjcn-title"><a href="[^"]+"[^>]*>([^<]+)</a>', body)
    for t in titles[:4]:
        print(f"      - {t[:100]}")
    good = 'id="tj-career-news"' in home
    print(f"  {'ok ' if good else 'BAD'} homepage 'Career news today' strip")
    ok &= good
    icons = sorted(set(u for u in re.findall(r'class="tjcn-logo"[^>]*?(?:data-src|src)="([^"]+)"', body) if not u.startswith("data:")))
    print(f"  publisher logos: {len(icons)}")
    if icons:
        r = requests.get(icons[0], headers=UA, timeout=30)
        good = r.status_code == 200 and r.headers.get("content-type", "").startswith("image/")
        print(f"  {'ok ' if good else 'BAD'} {icons[0].rsplit('/', 1)[-1]}: {r.status_code} {r.headers.get('content-type')}")
        ok &= good
    # Story pages: every headline opens a page on this site.
    links = re.findall(r'<h3 class="tjcn-title"><a href="([^"]+)"', body)
    internal = [u for u in links if u.startswith(WP + "/career-news/")]
    good = bool(links) and len(internal) == len(links)
    print(f"  {'ok ' if good else 'BAD'} headlines open on this site: {len(internal)}/{len(links)}")
    ok &= good
    if internal:
        code, st = page(internal[0].replace(WP, ""))
        checks = [
            ("story page loads", healthy(code, st)),
            ("story page is noindex", bool(re.search(r'<meta name=["\']robots["\'][^>]*noindex', st))),
            ("link to the publisher's full story", "Read the full story on" in st),
            ("jobs on the story page", 'class="tjcn-job"' in st),
            ("more news on the story page", "More " in st and "career news" in st),
        ]
        for label, cond in checks:
            print(f"  {'ok ' if cond else 'BAD'} {label}")
            ok &= cond
        print(f"  summary in our words on {internal[0].rsplit('/', 2)[-2]}: {'yes' if 'What happened' in st else 'not yet (publisher excerpt shown)'}")
    chips = re.findall(r'class="tjcn-chip"[^>]*>([^<]+)<', body)
    print(f"  company job chips on the page: {len(chips)} {chips[:3]}")
    hire = body.count('class="tjcn-hire"')
    good = hire >= 1
    print(f"  {'ok ' if good else 'BAD'} 'Hiring now' rows: {hire}")
    ok &= good
    return ok


def install():
    code, body = page("/")
    if not healthy(code, body):
        print("Homepage not healthy before the change; nothing installed.")
        return 1
    ex = find_snippet()
    previous = (ex or {}).get("code") if (ex or {}).get("active") else None
    snip = {"name": NAME, "code": build().split("<?php", 1)[-1], "scope": "global", "active": True,
            "desc": "Career news, India and World, from publishers' public RSS feeds, refreshed every 2 hours. "
                    "Page /career-news/ and a homepage strip. Source: server_engine/tj360_career_news.php"}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", snip)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:300]}")
    if not s.get("active"):
        print("Code Snippets refused to activate it; nothing changed on the site.")
        return 1
    page_id, created, menu_id = None, False, None
    try:
        rep = refresh()
        if min(int(rep.get("india", 0)), int(rep.get("world", 0))) < MIN_PER_REGION:
            raise RuntimeError("too few stories collected")
        page_id, created = ensure_page()
        menu_id = ensure_menu_item(page_id)
        purge()
        time.sleep(8)
        print("Checking the live site:")
        if verify():
            try:
                rundown(dry=True)  # shows what tomorrow's article would contain
            except Exception as e:  # the news pages are fine; report only
                print(f"  note: rundown dry run failed: {e}")
            print("\nInstalled and working.")
            return 0
    except Exception as e:  # undo below
        print(f"  error: {e}")
    print("\nA check failed; undoing this run's changes.")
    if menu_id:
        api("DELETE", f"/wp/v2/menu-items/{menu_id}", params={"force": "true"})
    if previous:
        # The working version that was live before this run goes back in, so the
        # page never shows a bare [shortcode].
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"code": previous, "active": True})
        purge()
        print("The previous working version of the snippet is back; the site is as it was.")
        return 1
    if page_id:
        api("POST", f"/wp/v2/pages/{page_id}", {"status": "draft"})
    api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
    purge()
    print("Snippet switched OFF and the page set to draft; the site is back to how it was.")
    return 1


def off():
    ex = find_snippet()
    if ex:
        api("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
        print(f"snippet #{ex['id']} switched off")
    found = api("GET", "/wp/v2/pages", params={"slug": SLUG, "context": "edit"})
    if found:
        api("POST", f"/wp/v2/pages/{found[0]['id']}", {"status": "draft"})
        print(f"page #{found[0]['id']} set to draft")
    purge()
    return 0


def main():
    ap = argparse.ArgumentParser()
    for f in ("install", "verify", "refresh", "off", "rundown-now", "rundown-dry"):
        ap.add_argument(f"--{f}", action="store_true")
    ap.add_argument("--rundown-mode", default="", choices=["", "draft", "publish", "off"])
    ap.add_argument("--build-only", default="")
    a = ap.parse_args()
    if a.build_only:
        open(a.build_only, "w", encoding="utf-8").write(build())
        return 0
    if a.install:
        return install()
    if a.off:
        return off()
    if a.rundown_now or a.rundown_dry or a.rundown_mode:
        r = rundown(dry=a.rundown_dry or not a.rundown_now, force=a.rundown_now, mode=a.rundown_mode)
        return 0 if r.get("ok") or a.rundown_mode else 1
    if a.refresh:
        refresh()
        return 0
    if a.verify:
        print("Checking the live site:")
        return 0 if verify() else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
