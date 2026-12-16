#!/usr/bin/env python3
"""Job quality on TechJobs360: one rulebook for which jobs belong on the site and
in which category, and real company logos on the job cards.

Arun, 2 Dec 2026: job cards showed dark tiles with a tiny logo, and a "Manager HR,
Manufacturing & Operations" role sat among the engineering jobs. Jobs arrive from
several sources (server job engine, GitHub pipeline, Apify, remote AI platforms),
each with its own filter, so the rulebook here (job_rules.json) is applied on the
site itself to every new job, whatever its source, and once to the whole database.

    python job_quality.py report        # read-only: off-topic jobs, wrong categories, logo coverage, card markup
    python job_quality.py install-logos # snippet "TJ360 - real logos on job cards" (+ light fallback tile), checked before/after
    python job_quality.py install-gate  # snippet "TJ360 - job quality gate": every new job checked against job_rules.json
    python job_quality.py fix [--apply] # whole database once: off-topic jobs to Drafts, core roles to their discipline (dry run without --apply)
Env: TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD.
"""
import html
import json
import os
import re
import sys
import time
from collections import Counter

import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) TechJobs360-check/1.0"}
RULES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "job_rules.json")))


def api(method, path, body=None, params=None):
    for attempt in range(3):
        try:
            r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, params=params, headers=UA, timeout=120)
        except requests.RequestException as e:
            if attempt == 2:
                raise
            print(f"  {method} {path}: {type(e).__name__}, retrying")
            time.sleep(20)
            continue
        if r.status_code < 500 or attempt == 2:
            break
        print(f"  {method} {path}: HTTP {r.status_code}, retrying")
        time.sleep(20)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:200]}")
    return r


def all_pages(path, params):
    out, page = [], 1
    while True:
        r = api("GET", path, params=dict(params, per_page=100, page=page))
        out += r.json()
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            return out
        page += 1
        time.sleep(1.5)   # the host is small; go gently


def norm(title):
    t = html.unescape(title or "").lower()
    return " " + re.sub(r"[^a-z0-9+#]+", " ", t).strip() + " "


def has(t, words):
    return next((w for w in words if f" {w} " in t), None)


def verdict(title, company=""):
    """('keep'|'off', reason, core discipline slug or None)."""
    t, c = norm(title), norm(company)
    if c.strip() and t.endswith(" at" + c):      # "Role at Company": judge the role, not the company name
        t = t[: -len(" at" + c)] + " "
    if company and c.strip() in RULES["platform_companies"]:
        return "keep", "ai platform", None
    role = has(t, RULES["role_nouns"])
    bad = has(t, RULES["off_topic"])
    if bad and not role:
        return "off", bad, None
    if has(t, RULES["software"]):
        return "keep", "", None
    for term_id, words in RULES["core"]:
        if has(t, words):
            return "keep", "", term_id
    return "keep", "", None


def report():
    cats = all_pages("/wp/v2/job-categories", {"_fields": "id,name,slug,parent,count"})
    by_id = {c["id"]: c for c in cats}
    print("Job categories (id slug parent count):")
    for c in sorted(cats, key=lambda c: -c["count"]):
        if c["count"]:
            print(f"  {c['id']:>5} {c['slug']:<34} parent={c['parent']:<5} {c['count']}")
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish", "_fields": "id,date,title,job-categories,featured_media,meta"})
    print(f"\n{len(jobs)} published job listings.")
    off, wrong, companies = [], [], Counter()
    for j in jobs:
        title = html.unescape(j["title"]["rendered"])
        co = ((j.get("meta") or {}).get("_company_name") or "")
        if isinstance(co, list):
            co = co[0] if co else ""
        companies[co] += 1
        v, why, core = verdict(title, co)
        ids = j.get("job-categories", [])
        cs = [by_id.get(i, {}).get("slug", str(i)) for i in ids]
        if v == "off":
            off.append((j["id"], j["date"][:10], title, co, why, cs))
        elif core and core not in ids and "worldwide-remote-jobs" not in cs:
            wrong.append((j["id"], title, cs, by_id.get(core, {}).get("slug", core)))
    print(f"\nOff-topic by the rulebook: {len(off)}  (reason counts: {Counter(x[4] for x in off).most_common(12)})")
    for x in off[:40]:
        print(f"  {x[0]} {x[1]} | {x[2][:70]} | {x[3][:25]} | {x[4]} | {x[5]}")
    print(f"\nCore roles not in their discipline category: {len(wrong)}  (by target: {Counter(x[3] for x in wrong).most_common()})")
    for x in wrong[:25]:
        print(f"  {x[0]} | {x[1][:70]} | now {x[2]} -> {x[3]}")
    logos = all_pages("/wp/v2/media", {"search": "tj360-logo", "_fields": "slug"})
    have = {m["slug"].replace("tj360-logo-", "") for m in logos if m["slug"].startswith("tj360-logo-")}
    key = lambda c: re.sub(r"[^a-z0-9]+", "", html.unescape(c).lower())
    missing = [(c, n) for c, n in companies.most_common() if c and key(c) not in have]
    covered = sum(n for c, n in companies.items() if c and key(c) in have)
    print(f"\nReal logos: {len(have)} companies have one; jobs covered {covered}/{len(jobs)}.")
    print("Companies without a real logo, most jobs first:")
    print("  " + "; ".join(f"{c} ({n})" for c, n in missing[:60]))
    for path in ("/jobs/", "/"):
        h = requests.get(f"{WP}{path}?v={int(time.time())}", headers=UA, timeout=90).text
        i = h.find("company_logo")
        print(f"\nCard markup on {path} (first company_logo at {i}):")
        print(re.sub(r"\s+", " ", h[max(i - 700, 0):i + 500]) if i > 0 else "(none)")
    os.makedirs("stats", exist_ok=True)
    json.dump({"off_topic": off, "wrong_category": wrong, "missing_logos": missing[:300]},
              open("stats/job_quality.json", "w"), indent=1)


def page(path):
    try:
        r = requests.get(f"{WP}{path}{'&' if '?' in path else '?'}v={int(time.time())}", headers=UA, timeout=90)
        return r.status_code, r.text
    except Exception as e:
        return 0, type(e).__name__


def healthy(label):
    ok = True
    for path in ("/", "/jobs/"):
        code, h = page(path)
        good = code == 200 and len(h) > 20000 and "<footer" in h
        cards = re.findall(r'<img[^>]+class="[^"]*company_logo[^"]*"[^>]*>', h)
        dark = sum("discover-hero" in c for c in cards)
        print(f"[{label}] {path}: HTTP {code}{'' if good else ' PROBLEM'}  job-card logos: {len(cards)}, dark Discover crops: {dark}")
        ok = ok and good
    return ok


def put_snippet(name, code, desc):
    snips = api("GET", "/code-snippets/v1/snippets").json()
    ex = next((x for x in snips if x.get("name") == name), None)
    body = {"name": name, "code": code, "scope": "global", "active": True, "desc": desc}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body).json()
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True}).json()
    print(f"snippet #{s.get('id')} '{name}' active={s.get('active')} error={str(s.get('code_error') or '')[:200]}")
    return s


def purge():
    from article_quality import with_temp_route, PURGE_CODE, FSP_ROUTE
    try:
        with_temp_route(PURGE_CODE, FSP_ROUTE, "/tj360/v1/art-purge")
    except Exception as e:
        print("cache purge failed:", str(e)[:120])


def install(name, code, desc):
    if not healthy("before"):
        sys.exit("Site not healthy before the change; nothing installed.")
    s = put_snippet(name, code, desc)
    purge()
    time.sleep(5)
    if not s.get("active") or not healthy("after"):
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
        purge()
        sys.exit("PROBLEM after install: snippet switched off again.")
    print("Installed and checked.")


def generic_tile():
    if api("GET", "/wp/v2/media", params={"slug": "tj360-tile-generic", "_fields": "id"}).json():
        return
    import io
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (256, 256), "#f1f5f9")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((100, 62, 156, 98), radius=10, outline="#94a3b8", width=10)    # handle
    d.rounded_rectangle((52, 86, 204, 196), radius=18, fill="#94a3b8")                 # case
    d.rectangle((52, 128, 204, 136), fill="#f1f5f9")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    r = requests.post(f"{WP}/wp-json/wp/v2/media", auth=AUTH, data=buf.getvalue(), timeout=90,
                      headers=dict(UA, **{"Content-Type": "image/png", "Content-Disposition": 'attachment; filename="tj360-tile-generic.png"'}))
    print("fallback tile uploaded:", r.status_code)


def install_logos():
    generic_tile()
    install("TJ360 - real logos on job cards", open("snippets/job_card_logos.php").read(),
            "Job lists show the company's real square logo instead of the dark Discover card; light tile when none. Switch off to undo.")


def install_gate():
    code = open("snippets/job_gate.php").read().replace("__TJ360G_RULES__", json.dumps(RULES))
    install("TJ360 - job quality gate", code,
            "Every new job checked once against job_rules.json: off-topic roles to Drafts, core roles to their discipline. Switch off to undo.")


def shots():
    """Read-only: pictures of the job cards on the home page and /jobs/ (branch article-shots)."""
    from playwright.sync_api import sync_playwright
    os.makedirs("stats/shots", exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for kind, vp in (("desktop", {"width": 1366, "height": 900}), ("mobile", {"width": 390, "height": 844})):
            ctx = b.new_context(viewport=vp, device_scale_factor=1 if kind == "desktop" else 2, user_agent=UA["User-Agent"])
            pg = ctx.new_page()
            for name, path, sel in (("home", "/", "#job-posting-section, .job_listings"), ("jobs", "/jobs/", ".tj360c, .job_listings, main")):
                pg.goto(f"{WP}{path}?v={int(time.time())}", wait_until="domcontentloaded", timeout=90000)
                pg.wait_for_timeout(4000)
                el = pg.query_selector(sel)
                if el:
                    el.scroll_into_view_if_needed()
                    pg.mouse.wheel(0, 200)
                    pg.wait_for_timeout(2500)
                info = pg.evaluate("""(sel) => { const root = document.querySelector(sel) || document.body;
                  return [...root.querySelectorAll('img')].filter(i => i.getBoundingClientRect().width > 20 && i.getBoundingClientRect().width < 140).slice(0, 10)
                    .map(i => (i.currentSrc || i.src).split('/').pop().slice(0, 60) + ' ' + Math.round(i.getBoundingClientRect().width) + 'px'); }""", sel)
                print(kind, name, json.dumps(info))
                pg.screenshot(path=f"stats/shots/{name}-cards-{kind}.png")
            ctx.close()
        b.close()


APPLY_CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/job-fix', array('methods' => 'POST', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function ($req) {
    $out = array();
    foreach ((array) $req->get_param('ops') as $op) {
      $id = (int) $op['id']; $p = get_post($id);
      if (!$p || 'job_listing' !== $p->post_type || 'publish' !== $p->post_status) { $out[] = array($id, 'skipped'); continue; }
      if ('draft' === $op['do']) {
        update_post_meta($id, '_tj360_gate', 'off:' . sanitize_text_field($op['why']));
        $r = wp_update_post(array('ID' => $id, 'post_status' => 'draft'), true);
        $out[] = array($id, is_wp_error($r) ? $r->get_error_message() : 'draft');
      } elseif ('cat' === $op['do'] && term_exists((int) $op['cat'], 'job_listing_category')) {
        $r = wp_set_object_terms($id, array((int) $op['cat']), 'job_listing_category');
        update_post_meta($id, '_tj360_gate', 'moved:' . (int) $op['cat']);
        $out[] = array($id, is_wp_error($r) ? $r->get_error_message() : 'moved');
      }
    }
    if (function_exists('do_action')) { do_action('litespeed_purge_all'); }
    return $out;
  }));
});
"""


def fix(apply=False):
    cats = all_pages("/wp/v2/job-categories", {"_fields": "id,slug"})
    slug = {c["id"]: c["slug"] for c in cats}
    soft = set(RULES["software_categories"])
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish", "_fields": "id,title,job-categories,meta"})
    ops = []
    for j in jobs:
        title = html.unescape(j["title"]["rendered"])
        co = (j.get("meta") or {}).get("_company_name") or ""
        co = co[0] if isinstance(co, list) and co else (co if isinstance(co, str) else "")
        v, why, core = verdict(title, co)
        cs = {slug.get(i, str(i)) for i in j.get("job-categories", [])}
        if v == "off":
            ops.append({"id": j["id"], "do": "draft", "why": why})
            print(f"  to Drafts: {j['id']} | {title[:70]} | {co[:25]} | {why}")
        elif core and core in slug and slug[core] not in cs and "worldwide-remote-jobs" not in cs and cs <= soft:
            ops.append({"id": j["id"], "do": "cat", "cat": core})
            print(f"  category: {j['id']} | {title[:70]} | {sorted(cs)} -> {slug[core]}")
    n_off = sum(o["do"] == "draft" for o in ops)
    print(f"{len(ops)} changes: {n_off} off-topic jobs to Drafts, {len(ops) - n_off} core roles re-filed, out of {len(jobs)}.")
    if not apply or not ops:
        print("Dry run: nothing changed.")
        return
    run_ops(ops)


def company_jobs(name, apply=False):
    """List one employer's published jobs with their categories and what the rulebook says.
    Arun, 16 Dec 2026: Dover's jobs were all filed under Software Engineering, even
    hardware and simulation roles. With --apply, re-file the core roles of that employer."""
    cats = all_pages("/wp/v2/job-categories", {"_fields": "id,slug"})
    slug = {c["id"]: c["slug"] for c in cats}
    soft = set(RULES["software_categories"])
    key = norm(name)
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish", "search": name, "_fields": "id,title,job-categories,meta,content"})
    ops = []
    for j in jobs:
        title = html.unescape(j["title"]["rendered"])
        co = (j.get("meta") or {}).get("_company_name") or ""
        co = co[0] if isinstance(co, list) and co else (co if isinstance(co, str) else "")
        if key.strip() not in norm(co):
            continue
        v, why, core = verdict(title, co)
        cs = {slug.get(i, str(i)) for i in j.get("job-categories", [])}
        to = slug.get(core, "") if core else ""
        mark = ""
        if v == "keep" and core and core in slug and slug[core] not in cs and cs <= soft:
            ops.append({"id": j["id"], "do": "cat", "cat": core})
            mark = f" -> {to}"
        print(f"  {j['id']} | {title[:80]} | {co[:30]} | {sorted(cs)}{mark}")
        if os.getenv("TJ360_SHOW") and cs == {"software-engineering"}:
            body = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", (j.get("content") or {}).get("rendered", ""))))
            i = max(body.lower().find("responsib"), 0)
            print("      " + body[i:i + 600])
    # One-off moves the rulebook can't infer, as "id:category-slug" pairs (TJ360_MOVES).
    by_slug = {v: k for k, v in slug.items()}
    listed = {j["id"] for j in jobs}
    for pair in filter(None, (os.getenv("TJ360_MOVES") or "").split(",")):
        jid, to = pair.split(":")
        if int(jid) in listed and to in by_slug:
            ops.append({"id": int(jid), "do": "cat", "cat": by_slug[to]})
            print(f"  move {jid} -> {to}")
    print(f"{len(ops)} of the listed {name} jobs to re-file.")
    if not apply or not ops:
        print("Dry run: nothing changed.")
        return
    run_ops(ops)


def run_ops(ops):
    # One request on the server instead of one per job: the host blocks bursts of REST writes.
    if not healthy("before"):
        sys.exit("Site not healthy; nothing changed.")
    from article_quality import FSP_ROUTE
    ex = next((x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == FSP_ROUTE), None)
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets",
            {"name": FSP_ROUTE, "code": APPLY_CODE, "scope": "global", "active": True}).json()
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True}).json()
    try:
        time.sleep(8)
        res = api("POST", "/tj360/v1/job-fix", {"ops": ops}).json()
        print("Done:", json.dumps(Counter(r[1] for r in res)))
    finally:
        api("DELETE", f"/code-snippets/v1/snippets/{s['id']}")
        print(f"(temporary snippet #{s['id']} removed)")
    healthy("after")


if __name__ == "__main__":
    task = sys.argv[1] if len(sys.argv) > 1 else "report"
    if task == "fix":
        fix("--apply" in sys.argv)
    elif task == "company":
        company_jobs(os.getenv("TJ360_COMPANY") or "Dover", "--apply" in sys.argv)
    else:
        {"report": report, "install-logos": install_logos, "install-gate": install_gate, "shots": shots}[task]()
