#!/usr/bin/env python3
"""Article quality on TechJobs360: find what publishes blog articles, how they
look to readers, and how they are shared to LinkedIn.

Arun, 2 Dec 2026: a green-hydrogen "PIB Backgrounder" article went out on
TechJobs360 and LinkedIn as a wall of text, with an ad above the headline and
job-post labels. This script reports (read-only) and, task by task, repairs.

    python article_quality.py report     # read-only: posts by source, ad/label counts on live pages, FS Poster setup
    python article_quality.py diag       # read-only: FS Poster share queue for recent articles
    python article_quality.py draft-hydrogen  # hydrogen news bot posts -> draft + tag moved-to-avoltium (old links redirect)
    python article_quality.py install    # snippet "TJ360 - article layout and apply box" (checks before/after, switches itself off on trouble)
Env: TECHJOBS_WP_URL, TECHJOBS_WP_USERNAME, TECHJOBS_WP_APP_PASSWORD.
"""
import json
import os
import re
import sys
import time

import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) TechJobs360-check/1.0"}
CAREER_GUIDE = 245
# The hydrogen news bot (daily_news_bot.py) always writes these three headings.
BOT_SIGNATURE = ("Technical Breakdown", "Market &amp; Economic Impact", "Future Outlook")


def api(method, path, body=None, params=None):
    for attempt in range(3):   # the host answers 520 now and then; try again before giving up
        try:
            r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, params=params,
                                 headers=UA, timeout=90)
        except requests.RequestException as e:
            if attempt == 2:
                raise
            print(f"  {method} {path}: {type(e).__name__}, retrying")
            time.sleep(15)
            continue
        if r.status_code < 500 or attempt == 2:
            break
        print(f"  {method} {path}: HTTP {r.status_code}, retrying")
        time.sleep(15)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:300]}")
    return r


def recent_posts(pages=4):
    out = []
    for page in range(1, pages + 1):
        r = api("GET", "/wp/v2/posts", params={"per_page": 100, "page": page, "status": "publish",
                                                "_fields": "id,date,slug,title,categories,featured_media,content,link"})
        rows = r.json()
        out += rows
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            break
    return out


def is_bot_post(p):
    c = p["content"]["rendered"]
    return all(s in c for s in BOT_SIGNATURE)


def paragraph_stats(html):
    paras = re.findall(r"<(p|li)\b[^>]*>(.*?)</\1>", html, re.S | re.I)
    words = [len(re.sub(r"<[^>]+>", " ", body).split()) for _, body in paras]
    return len(words), (max(words) if words else 0)


def page_check(url):
    try:
        h = requests.get(url + ("&" if "?" in url else "?") + f"nocache={int(time.time())}",
                         headers=UA, timeout=90).text
    except Exception as e:
        return {"error": type(e).__name__}
    body = h.split("<body", 1)[-1]
    first_h = re.search(r"<h[12]\b", body)
    first_ad = body.find("tj360-ad-slot")
    return {
        "ad_slots": body.count('class="tj360-ad-slot'),
        "ad_before_first_heading_in_body": bool(first_h and 0 <= first_ad < first_h.start()),
        "verified_opening_label": "Verified Opening" in body,
        "sticky_apply_bar": "tj360-sticky-apply" in body,
        "jobposting_schema": '"@type":"JobPosting"' in h.replace(" ", ""),
        "hiring_alert_share_text": "Hiring%20Alert" in body,
        "salary_teaser": "tj360-salary-teaser" in body,
    }


FSP_ROUTE = "TJ360 temp article check (delete)"
FSP_CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/art-check', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function ($req) {
    global $wpdb; $P = $wpdb->prefix; $o = array();
    $cols = $wpdb->get_col("SHOW COLUMNS FROM {$P}fsp_channels"); $o['channel_cols'] = $cols;
    $safe = array_values(array_filter($cols, function ($c) { return !preg_match('/token|secret|pass|cookie|access|proxy|key/i', $c); }));
    $o['channels'] = $wpdb->get_results("SELECT `" . implode('`,`', $safe) . "` FROM {$P}fsp_channels WHERE is_deleted=0", ARRAY_A);
    foreach ($o['channels'] as &$c) { foreach ($c as $k => $v) { if (is_string($v) && strlen($v) > 1500) { $c[$k] = substr($v, 0, 1500); } } }
    $o['schedule_cols'] = $wpdb->get_col("SHOW COLUMNS FROM {$P}fsp_schedules");
    $ids = array_filter(array_map('intval', explode(',', (string) $req->get_param('ids'))));
    if ($ids) { $o['schedules'] = $wpdb->get_results("SELECT id,post_id,channel_id,status,LEFT(error_msg,160) err,send_time FROM {$P}fsp_schedules WHERE post_id IN (" . implode(',', $ids) . ") ORDER BY id DESC LIMIT 60", ARRAY_A); }
    $names = $wpdb->get_results("SELECT option_name, LEFT(option_value, 400) v FROM {$wpdb->options} WHERE option_name LIKE 'fsp\_%' LIMIT 200", ARRAY_A);
    foreach ($names as &$n) { if (preg_match('/token|secret|pass|cookie|key|license|code/i', $n['option_name'])) { $n['v'] = '[masked]'; } }
    $o['options'] = $names;
    $o['blog_page'] = array('page_for_posts' => get_option('page_for_posts'), 'title' => get_the_title((int) get_option('page_for_posts')));
    return $o;
  }));
});
"""


DIAG_CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/art-diag', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function ($req) {
    global $wpdb; $P = $wpdb->prefix; $o = array();
    $ids = array_filter(array_map('intval', explode(',', (string) $req->get_param('ids'))));
    if ($ids) { $o['schedules'] = $wpdb->get_results("SELECT id,wp_post_id,channel_id,status,LEFT(error_msg,160) err,send_time,LEFT(customization_data,600) cd,LEFT(data,300) d FROM {$P}fsp_schedules WHERE wp_post_id IN (" . implode(',', $ids) . ") ORDER BY id DESC LIMIT 40", ARRAY_A); }
    $o['status_counts'] = $wpdb->get_results("SELECT channel_id, status, COUNT(*) c FROM {$P}fsp_schedules WHERE created_at > DATE_SUB(NOW(), INTERVAL 3 DAY) GROUP BY channel_id, status", ARRAY_A);
    $o['latest_any'] = $wpdb->get_results("SELECT id,wp_post_id,channel_id,status,LEFT(customization_data,400) cd,created_at FROM {$P}fsp_schedules ORDER BY id DESC LIMIT 4", ARRAY_A);
    $dir = WP_PLUGIN_DIR . '/fs-poster'; $hits = array();
    if (is_dir($dir)) {
      $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS));
      foreach ($it as $f) { if (substr($f, -4) !== '.php') { continue; } $lines = @file($f); if (!$lines) { continue; }
        foreach ($lines as $n => $l) { if (preg_match('/custom_field_|get_post_meta\s*\(|apply_filters\s*\(\s*[\'"]fsp/i', $l)) { $hits[] = str_replace($dir, '', $f) . ':' . ($n + 1) . ': ' . trim(substr($l, 0, 220)); } }
        if (count($hits) > 120) { break; } }
    }
    $o['fsp_code'] = $hits;
    return $o;
  }));
});
"""


def with_temp_route(code, name, path, params=None):
    ex = next((x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == name), None)
    body = {"name": name, "code": code, "scope": "global", "active": True}
    snip = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body).json()
    if not snip.get("active"):
        snip = api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"active": True}).json()
    print("temporary snippet", snip.get("id"), "active", snip.get("active"), str(snip.get("code_error") or "")[:200])
    try:
        time.sleep(8)
        return api("GET", path, params=params).json()
    finally:
        api("DELETE", f"/code-snippets/v1/snippets/{snip['id']}")
        print(f"(temporary snippet #{snip['id']} removed)")


def report():
    posts = recent_posts()
    print(f"Newest {len(posts)} published posts, from {posts[-1]['date'][:10]} to {posts[0]['date'][:10]}.")
    bot = [p for p in posts if is_bot_post(p)]
    guides = [p for p in posts if CAREER_GUIDE in p["categories"]]
    print(f"  hydrogen news bot posts: {len(bot)}   career guides: {len(guides)}   others: {len(posts) - len(bot) - len(guides)}")
    print("\nHydrogen news bot posts (id | date | categories | image | paragraphs, longest in words | title):")
    for p in bot:
        n, longest = paragraph_stats(p["content"]["rendered"])
        print(f"  {p['id']} | {p['date'][:10]} | {p['categories']} | {'yes' if p['featured_media'] else 'NO'} | {n}, {longest} | {p['title']['rendered'][:70]}  /{p['slug']}/")
    print("\nCareer guides (id | date | paragraphs, longest | title):")
    for p in guides[:12]:
        n, longest = paragraph_stats(p["content"]["rendered"])
        print(f"  {p['id']} | {p['date'][:10]} | {n}, {longest} | {p['title']['rendered'][:80]}")
    other = [p for p in posts if p not in bot and p not in guides][:10]
    print("\nOther recent posts:")
    for p in other:
        print(f"  {p['id']} | {p['date'][:10]} | {p['categories']} | {p['title']['rendered'][:80]}")

    print("\nHow the live pages look to a phone visitor:")
    for label, p in (("hydrogen post", bot[0] if bot else None), ("career guide", guides[0] if guides else None)):
        if p:
            print(f"  {label}: {p['link']}\n    {json.dumps(page_check(p['link']))}")

    print("\nAd snippets:")
    for x in api("GET", "/code-snippets/v1/snippets").json():
        if x.get("active") and x["id"] in (344, 363):
            print(f"--- #{x['id']} {x['name']}\n{x['code']}\n")

    ids = ",".join(str(p["id"]) for p in bot[:20])
    data = with_temp_route(FSP_CODE, FSP_ROUTE, "/tj360/v1/art-check", {"ids": ids})
    print("\nFS Poster:")
    print(json.dumps(data, indent=1, ensure_ascii=False)[:20000])
    os.makedirs("stats", exist_ok=True)
    with open("stats/article_quality.json", "w") as f:
        json.dump({"bot_posts": [{"id": p["id"], "slug": p["slug"], "date": p["date"]} for p in bot],
                   "fsp": data}, f, indent=1)


def diag():
    """Read-only: FS Poster schedules for recent articles and how it reads custom fields;
    the job-page markup around the in-description apply box."""
    posts = recent_posts(pages=1)
    ids = [p["id"] for p in posts[:40] if not re.search(r" at ", p["title"]["rendered"])][:25]
    data = with_temp_route(DIAG_CODE, FSP_ROUTE, "/tj360/v1/art-diag", {"ids": ",".join(map(str, ids))})
    print(json.dumps(data, indent=1, ensure_ascii=False)[:25000])
    r = api("GET", "/wp/v2/job-listings", params={"search": "Associate AI/ML Engineer Generative AI", "per_page": 1, "_fields": "id,link"}).json()
    if r:
        url = r[0]["link"]
        h = requests.get(url, headers=UA, timeout=90).text
        i = h.find('class="tj-apply')
        print("\nJOB PAGE", url, "tj-apply at", i)
        if i > 0:
            print(h[i - 300:i + 1800])
        j = h.find('class="job_application')
        print("\n--- job_application at", j)
        if j > 0:
            print(h[j - 600:j + 1500])


LAYOUT_NAME = "TJ360 - article layout and apply box"
PURGE_CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/art-purge', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function () { do_action('litespeed_purge_all'); return array('purged' => true); }));
});
"""


def get(url):
    try:
        r = requests.get(url + ("&" if "?" in url else "?") + f"nocache={int(time.time())}", headers=UA, timeout=90)
        return r.status_code, r.text
    except Exception as e:
        return 0, type(e).__name__


def sample_urls():
    guide = api("GET", "/wp/v2/posts", params={"categories": CAREER_GUIDE, "per_page": 1, "_fields": "link"}).json()[0]["link"]
    jobs = []
    try:
        jobs = [x["link"] for x in api("GET", "/wp/v2/job-listings", params={"per_page": 30, "_fields": "link,content"}).json()
                if 'class="tj-apply google-anno-skip' in x.get("content", {}).get("rendered", "")][:5]
    except Exception as e:
        print("job list via REST failed:", str(e)[:80])
    return guide, jobs


def health(guide, jobs, label):
    code, h = get(WP + "/")
    ok = code == 200 and len(h) > 20000 and "<footer" in h
    print(f"[{label}] home: HTTP {code}{'' if ok else '  PROBLEM'}")
    code, h = get(guide)
    gok = code == 200 and len(h) > 20000 and "<footer" in h
    if not gok:
        print(f"  guide page: {len(h)} bytes, ends with: {h[-300:]!r}")
    print(f"[{label}] career guide: HTTP {code} {json.dumps(page_check(guide)) if gok else 'PROBLEM'}")
    job = None
    for u in jobs:
        c, jh = get(u)
        if c == 200 and 'class="tj-apply google-anno-skip' in jh:
            job = (u, jh)
            break
    if job:
        u, jh = job
        body = jh.split("<body", 1)[-1]
        print(f"[{label}] job page {u}: JobPosting={'JobPosting' in jh} apply-box css={'tj360a-css' in jh} "
              f"wpjm button={'application_button' in body}")
    return ok and gok


def install():
    guide, jobs = sample_urls()
    if not health(guide, jobs, "before"):
        sys.exit("Site not healthy before the change; nothing installed.")
    code = open("snippets/article_layout.php").read()
    ex = next((x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == LAYOUT_NAME), None)
    body = {"name": LAYOUT_NAME, "code": code, "scope": "global", "active": True,
            "desc": "Articles read as articles (no job labels, ads between sections, short paragraphs); "
                    "visible apply button in job apply boxes; article text for FS Poster shares. Switch off to undo."}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body).json()
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True}).json()
    print(f"snippet #{s.get('id')} active={s.get('active')} error={str(s.get('code_error') or '')[:200]}")
    try:
        with_temp_route(PURGE_CODE, FSP_ROUTE, "/tj360/v1/art-purge")
    except Exception as e:
        print("cache purge failed:", str(e)[:120])
    time.sleep(5)
    if not s.get("active") or not health(guide, jobs, "after"):
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
        print("PROBLEM after install: snippet switched off again.")
        sys.exit(1)
    print("Installed and checked.")


def dom():
    """Read-only: the markup around the apply box on a job page, and the article layout on a guide."""
    guide, jobs = sample_urls()
    for u in jobs:
        c, h = get(u)
        if c != 200 or 'class="tj-apply google-anno-skip' not in h:
            continue
        print("JOB", u, "| tj360a mentions:", h.count("tj360a"), "| style tags:", h.count("<style"))
        i = h.find('class="tj-apply')
        print(h[i - 200:i + 1500])
        j = h.find('class="job_application')
        print("--- job_application at", j, "| tj-apply at", i)
        print(h[max(j - 400, 0):j + 900] if j > 0 else "(none)")
        k = h.find("tj360a-css")
        print("--- css block:", h[k - 20:k + 400] if k > 0 else "(not inline)")
        for href in re.findall(r'<link[^>]+href=["\']([^"\']+\.css[^"\']*)', h):
            if "litespeed" in href or "cache" in href:
                css = requests.get(href if href.startswith("http") else WP + href, headers=UA, timeout=60).text
                if ".tj-apply a[href]" in css or "tj360a" in css:
                    print("--- apply-box rule found in", href[:120])
        break
    c, h = get(guide)
    print("\nGUIDE", guide, "| tj360a mentions:", h.count("tj360a"))
    b = h.split("<body", 1)[-1]
    i = b.find("tj360a-share")
    print(re.sub(r"\s+", " ", b[i - 300:i + 2500]) if i > 0 else "(no share row)")


def shots():
    """Read-only: phone and desktop pictures of the job apply box and of a career guide (stats/shots/)."""
    from playwright.sync_api import sync_playwright
    guide, jobs = sample_urls()
    os.makedirs("stats/shots", exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for kind, vp in (("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1280, "height": 900})):
            ctx = b.new_context(viewport=vp, device_scale_factor=2 if kind == "mobile" else 1, user_agent=UA["User-Agent"])
            pg = ctx.new_page()
            if jobs:
                pg.goto(jobs[0] + f"?v={int(time.time())}", wait_until="domcontentloaded", timeout=90000)
                pg.wait_for_timeout(5000)
                info = pg.evaluate("""() => { const a = document.querySelector('.job_description .tj-apply a[href]');
                  const j = document.querySelector('.job_application'); const cs = a && getComputedStyle(a);
                  return {link: a ? [cs.backgroundColor, cs.color, cs.textDecorationLine, Math.round(a.getBoundingClientRect().height)] : null,
                          wpjm_button_display: j ? getComputedStyle(j).display : 'none'}; }""")
                print(kind, "JOB", jobs[0], json.dumps(info))
                box = pg.query_selector(".job_description .tj-apply")
                if box:
                    box.scroll_into_view_if_needed()
                    pg.wait_for_timeout(800)
                    r = box.bounding_box()
                    pg.screenshot(path=f"stats/shots/job-{kind}.png", clip={"x": 0, "y": max(r["y"] - 120, 0), "width": vp["width"], "height": min(r["height"] + 380, 1400)})
            pg.goto(guide + f"?v={int(time.time())}", wait_until="domcontentloaded", timeout=90000)
            pg.wait_for_timeout(6000)
            info = pg.evaluate("""() => { const c = document.querySelector('.entry-content'); if (!c) return null;
              const ps = [...c.querySelectorAll('p')].map(p => p.innerText.split(/\\s+/).length);
              const h2 = c.querySelector('h2');
              const ads = [...c.querySelectorAll('.tj360-ad-slot')].map(a => { const pr = a.previousElementSibling;
                const before = h2 ? !!(a.compareDocumentPosition(h2) & Node.DOCUMENT_POSITION_FOLLOWING) : false;
                return (a.className.match(/tj360a-ad-[a-z0-9]+/) || ['?'])[0] + ' parent=' + a.parentElement.className.slice(0, 30) + ' prev=' + (pr ? pr.tagName + ':' + (pr.innerText || '').slice(0, 30) : 'none') + (before ? ' BEFORE-FIRST-H2' : ''); });
              return {paragraphs: ps.length, longest_words: Math.max(...ps), ads_after_sections: ads,
                      verified: document.body.innerText.includes('Verified Opening'), sticky: !!document.querySelector('#tj360-sticky-apply')}; }""")
            print(kind, "GUIDE", guide, json.dumps(info))
            pg.screenshot(path=f"stats/shots/guide-{kind}.png", full_page=False)
            pg.evaluate("window.scrollTo(0, 1400)")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=f"stats/shots/guide-{kind}-2.png")
            ctx.close()
        b.close()


def find_bot_posts():
    import html as _h
    seen, out = set(), []
    for term in ("hydrogen", "PIB Backgrounder", "electrolyser", "electrolyzer"):
        for page in range(1, 6):
            try:
                rows = api("GET", "/wp/v2/posts", params={"search": term, "per_page": 50, "page": page, "status": "publish",
                                                          "_fields": "id,date,slug,title,categories,content"}).json()
            except RuntimeError:
                break
            for p in rows:
                if p["id"] in seen or CAREER_GUIDE in p["categories"]:
                    continue
                seen.add(p["id"])
                c = _h.unescape(p["content"]["rendered"])
                if sum(x in c for x in ("Technical Breakdown", "Market & Economic Impact", "Future Outlook")) >= 2:
                    out.append(p)
            if len(rows) < 50:
                break
    return out


def draft_hydrogen():
    """Take the green-hydrogen news bot's posts off TechJobs360 (draft, reversible) and tag them
    moved-to-avoltium so their old links redirect to avoltium.in."""
    bot = find_bot_posts()
    print(f"{len(bot)} hydrogen news bot posts published on TechJobs360.")
    if not bot:
        return
    tag = api("GET", "/wp/v2/tags", params={"slug": "moved-to-avoltium", "_fields": "id"}).json()
    tag_id = tag[0]["id"] if tag else api("POST", "/wp/v2/tags", {"name": "moved-to-avoltium", "slug": "moved-to-avoltium"}).json()["id"]
    os.makedirs("stats", exist_ok=True)
    done = []
    for p in bot:
        r = api("POST", f"/wp/v2/posts/{p['id']}", {"status": "draft", "tags": [tag_id]}).json()
        done.append({"id": p["id"], "date": p["date"], "slug": p["slug"], "title": p["title"]["rendered"], "status": r.get("status")})
        print(f"  {p['id']} {p['date'][:10]} -> {r.get('status')}  {p['title']['rendered'][:80]}")
    with open("stats/article_quality.json", "w") as f:
        json.dump({"drafted": done, "undo": "set each id back to publish in Posts > Drafts"}, f, indent=1)
    time.sleep(3)
    r = requests.get(f"{WP}/{bot[0]['slug']}/", headers=UA, timeout=60, allow_redirects=False)
    print(f"old link /{bot[0]['slug']}/ now answers HTTP {r.status_code} -> {r.headers.get('location')}")


def health_only():
    """Read-only: home page and one REST call, 8 times 15 s apart."""
    for i in range(8):
        t = time.time()
        try:
            r = requests.get(WP + f"/?nocache={int(t)}", headers=UA, timeout=60)
            h = r.headers
            print(f"home: HTTP {r.status_code} in {time.time()-t:.1f}s  server={h.get('server')} cf-cache={h.get('cf-cache-status')} ls-cache={h.get('x-litespeed-cache')}")
        except Exception as e:
            print(f"home: {type(e).__name__} in {time.time()-t:.1f}s")
        t = time.time()
        try:
            r = requests.get(WP + "/wp-json/wp/v2/posts?per_page=1&_fields=id", headers=UA, timeout=60)
            print(f"  rest: HTTP {r.status_code} in {time.time()-t:.1f}s")
        except Exception as e:
            print(f"  rest: {type(e).__name__}")
        time.sleep(15)


if __name__ == "__main__":
    task = sys.argv[1] if len(sys.argv) > 1 else "report"
    {"report": report, "diag": diag, "install": install, "health": health_only, "dom": dom, "shots": shots, "draft-hydrogen": draft_hydrogen}[task]()
