#!/usr/bin/env python3
"""Install / test the server-side career article engine on TechJobs360.

--install : save the snippet (mode defaults to DRAFT), check the site still loads
--dry     : write one article with the saved AI keys, check it, save nothing
--now     : write one article now (saved as draft or published per mode)
--mode X  : draft | publish | off
--log     : print the engine's own log
"""
import argparse, json, os, re, sys, time
import requests
import career_articles as ca

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-deploy/1.0"}
NAME = "TJ360 Career Article Engine"


def api(m, path, body=None, timeout=300):
    r = requests.request(m, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=timeout)
    if r.status_code >= 400:
        raise RuntimeError(f"{m} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def build():
    topics = [{"name": ca.TOPICS[c][0], "slug": ca.TOPICS[c][1], "items": [[t[0], t[1], t[2]] for t in ca.TOPICS[c][2]]} for c in ca.ORDER]
    code = open("server_engine/tj360_career_engine.php", encoding="utf-8").read()
    j = json.dumps(topics, ensure_ascii=False).replace("\\", "\\\\").replace("'", "\\'")
    return code.replace("__TJ360CA_TOPICS__", j)


def site_ok():
    for p in ("/", "/jobs/"):
        try:
            r = requests.get(WP + p, headers=UA, timeout=90)
            ok = r.status_code == 200 and "</html>" in r.text.lower() and "critical error" not in r.text.lower()
        except requests.RequestException:
            ok = False
        print(f"  {p}: {'OK' if ok else 'PROBLEM'}")
        if not ok:
            return False
    return True


GUIDE = "/system-design-interviews-a-beginner-s-framework-that-works/"


def purge_guides():
    """Ask LiteSpeed to drop its cache so guides pick up the new script (best effort)."""
    try:
        requests.post(f"{WP}/wp-json/litespeed/v1/purge_all", auth=AUTH, headers=UA, timeout=30)
    except requests.RequestException as e:
        print(f"  cache purge not available ({type(e).__name__}); pages refresh as the cache expires")

def guide_ok(ver):
    """A career guide still loads and carries the new script version."""
    try:
        r = requests.get(WP + GUIDE, params={"tjv": int(time.time())}, headers=UA, timeout=90)
        ok = r.status_code == 200 and "</html>" in r.text.lower() and "critical error" not in r.text.lower()
        has = f'data-v="{ver}"' in r.text if ver else "tj360-ui-js" in r.text
    except requests.RequestException:
        ok = has = False
    print(f"  guide page: {'OK' if ok else 'PROBLEM'}; script v{ver}: {'found' if has else 'NOT found'}")
    return ok and has


def main():
    ap = argparse.ArgumentParser()
    for f in ("install", "dry", "now", "log", "install-ui"):
        ap.add_argument("--" + f, action="store_true")
    ap.add_argument("--mode", default="")
    ap.add_argument("--upgrade", default="", help="post id: add pictures, optionally publish")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--build-only", default="")
    a = ap.parse_args()
    if a.build_only:
        open(a.build_only, "w", encoding="utf-8").write(build()); return 0
    if a.install:
        if not site_ok():
            return 1
        ex = next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)
        body = {"name": NAME, "code": build().split("<?php", 1)[-1], "scope": "global", "active": True,
                "desc": "Daily career guide via free AI keys (Tools > AI Keys). Mode: draft by default."}
        s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
        if not s.get("active"):
            s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
        print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:300]}")
        time.sleep(5)
        if not site_ok():
            api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False}); print("switched OFF"); return 1
    if a.install_ui:
        if not site_ok():
            return 1
        NAME2 = "TJ360 Article Interactivity"
        code = open("server_engine/tj360_article_ui.php", encoding="utf-8").read().split("<?php", 1)[-1]
        ver = (re.search(r'data-v="([^"]+)"', code) or [None, ""])[1]
        ex = next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME2), None)
        prev = {"code": ex["code"], "active": bool(ex.get("active"))} if ex else None
        body = {"name": NAME2, "code": code, "scope": "front-end", "active": True, "desc": "Interactive career guides: contents, step cards, scripts, tools, FAQ, checklists."}
        s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
        if not s.get("active"):
            s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
        print(f"UI snippet #{s['id']} v{ver} active={s.get('active')} err={str(s.get('code_error') or '')[:300]}")
        purge_guides()
        time.sleep(5)
        if not (site_ok() and guide_ok(ver)):
            if prev:
                api("POST", f"/code-snippets/v1/snippets/{s['id']}", prev)
                purge_guides()
                print("UI check failed: previous version restored")
            else:
                api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False}); print("UI check failed: switched OFF")
            return 1
    if a.mode:
        print(api("POST", "/tj360/v1/career", {"action": "mode", "mode": a.mode}))
    if a.dry or a.now:
        print(json.dumps(api("POST", "/tj360/v1/career", {"action": "dry" if a.dry else "now"}), indent=1))
    if a.upgrade:
        print(json.dumps(api("POST", "/tj360/v1/career", {"action": "upgrade", "id": int(a.upgrade), "publish": a.publish}), indent=1))
    if a.log:
        print(json.dumps(api("POST", "/tj360/v1/career", {"action": "log"}), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
