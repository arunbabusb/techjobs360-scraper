#!/usr/bin/env python3
"""TechJobs360 home: "From Avoltium" strip with the 3 latest published Avoltium articles.
Links only (title + small picture); cached 6 hours; shows nothing if Avoltium cannot be reached.
Undo: deactivate snippet "TJ360 From Avoltium strip". Dry run by default; --execute installs,
checks the site still loads and switches the snippet off if it does not."""
import argparse, os, sys, time
import requests

WP = (os.getenv("TECHJOBS_WP_URL") or "https://www.techjobs360.com").rstrip("/")
AUTH = (os.getenv("TECHJOBS_WP_USERNAME") or "admin", os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "TechJobs360-deploy/1.0"}
NAME = "TJ360 From Avoltium strip"
CODE = r"""add_action('init', function () {
    if (get_option('tj_fa_purged_v4')) { return; }
    update_option('tj_fa_purged_v4', 1, false);
    do_action('litespeed_purge_url', home_url('/'));
}, 99);
function tj_from_avoltium_items() {
    $c = get_transient('tj_from_av_v3');
    if (is_array($c)) { return $c; }
    $items = array();
    $r = wp_remote_get('https://www.avoltium.in/wp-json/wp/v2/posts?per_page=3&_fields=link,title,featured_media', array('timeout' => 8));
    if (!is_wp_error($r) && 200 === wp_remote_retrieve_response_code($r)) {
        $d = json_decode(wp_remote_retrieve_body($r), true);
        if (is_array($d)) {
            foreach ($d as $p) {
                if (empty($p['link']) || empty($p['title']['rendered'])) { continue; }
                $img = ''; $full = '';
                if (!empty($p['featured_media'])) {
                    $m = wp_remote_get('https://www.avoltium.in/wp-json/wp/v2/media/' . (int) $p['featured_media'] . '?_fields=source_url,media_details', array('timeout' => 8));
                    if (!is_wp_error($m) && 200 === wp_remote_retrieve_response_code($m)) {
                        $md = json_decode(wp_remote_retrieve_body($m), true);
                        if (!empty($md['source_url'])) { $full = $md['source_url']; }
                        if (!empty($md['media_details']['sizes']['medium_large']['source_url'])) { $img = $md['media_details']['sizes']['medium_large']['source_url']; }
                        elseif (!empty($md['media_details']['sizes']['medium']['source_url'])) { $img = $md['media_details']['sizes']['medium']['source_url']; }
                        elseif (!empty($md['source_url'])) { $img = $md['source_url']; }
                    }
                }
                $items[] = array('t' => wp_strip_all_tags(html_entity_decode($p['title']['rendered'])), 'u' => $p['link'], 'i' => $img, 'f' => $full);
            }
        }
    }
    set_transient('tj_from_av_v3', $items, $items ? 6 * HOUR_IN_SECONDS : 15 * MINUTE_IN_SECONDS);
    return $items;
}
add_action('wp_footer', function () {
    if (!is_front_page()) { return; }
    $items = tj_from_avoltium_items();
    if (!$items) { return; }
    $h = '<section id="tj-from-avoltium" class="tj-from-avoltium" style="display:none;margin:32px auto;max-width:1100px;padding:0 16px;box-sizing:border-box">'
       . '<div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:6px;margin-bottom:12px">'
       . '<h2 style="margin:0;font-size:22px">From Avoltium: learn engineering &amp; AI</h2>'
       . '<a href="https://www.avoltium.in/" target="_blank" rel="noopener" style="font-size:15px">All articles &rarr;</a></div>'
       . '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px">';
    foreach ($items as $it) {
        $h .= '<a href="' . esc_url($it['u']) . '" target="_blank" rel="noopener" style="display:block;border:1px solid #d9e2ec;border-radius:10px;overflow:hidden;background:#fff;text-decoration:none;color:inherit">';
        if ($it['i']) {
            // If the resized picture is missing on Avoltium, fall back to the full-size one; hide it if that fails too.
            $fb = !empty($it['f']) ? $it['f'] : '';
            $h .= '<img src="' . esc_url($it['i']) . '" data-full="' . esc_url($fb) . '" alt="" loading="lazy" onerror="var f=this.getAttribute(\'data-full\');if(f&&this.src!==f){this.src=f;}else{this.onerror=null;this.style.display=\'none\';}" style="display:block;width:100%;height:150px;object-fit:cover;background:#eef2f6">';
        }
        $h .= '<span style="display:block;padding:12px 14px;font-weight:600;line-height:1.35">' . esc_html($it['t']) . '</span></a>';
    }
    echo $h . '</div></section>';
    echo '<script>(function(){try{var s=document.getElementById("tj-from-avoltium");if(!s)return;var f=document.querySelector(".tj360-foot, footer, #colophon, .site-footer");if(f&&f.parentNode){f.parentNode.insertBefore(s,f);}s.style.display="block";}catch(e){}})();</script>';
}, 5);
"""


def api(method, path, body=None):
    r = requests.request(method, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def site_ok():
    for p in ("/", "/jobs/", "/job-category/worldwide-remote-jobs/"):
        ok = False
        for _ in range(2):
            try:
                r = requests.get(WP + p, headers=UA, timeout=90)
                ok = r.status_code == 200 and "</html>" in r.text.lower() and "critical error" not in r.text.lower()
                print(f"  {p}: HTTP {r.status_code} {r.elapsed.total_seconds():.1f}s {'OK' if ok else 'PROBLEM'}")
            except requests.RequestException as e:
                print(f"  {p}: no answer {type(e).__name__}")
            if ok:
                break
            time.sleep(15)
        if not ok:
            return False
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--execute", action="store_true"); a = ap.parse_args()
    if not a.execute:
        print(CODE); print("Dry run: nothing changed."); return 0
    if not site_ok():
        print("Site has a problem already; not installing."); return 1
    ex = next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)
    body = {"name": NAME, "code": CODE, "scope": "front-end", "active": True,
            "desc": "Home page strip: 3 latest Avoltium articles."}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:200]}")
    time.sleep(6)
    if not site_ok():
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False})
        print("Site problem after install: snippet switched OFF again."); return 1
    h = requests.get(WP + "/", headers=UA, timeout=90).text
    print("strip on home:", "tj-from-avoltium" in h, "| pictures in strip:", h.count("avoltium.in/wp-content"))
    try:
        d = requests.get("https://www.avoltium.in/wp-json/wp/v2/posts?per_page=3&_fields=link,title", headers=UA, timeout=30)
        print("avoltium REST:", d.status_code, len(d.json()) if d.ok else d.text[:100])
        d2 = requests.get("https://www.avoltium.in/wp-json/wp/v2/posts?per_page=8&_fields=id,date,title,featured_media", headers=UA, timeout=30).json()
        for x in d2: print("  post", x["id"], x["date"][:10], "image id:", x["featured_media"], "|", x["title"]["rendered"][:60])
    except Exception as e:
        print("avoltium REST error", type(e).__name__)
    time.sleep(8)
    pl = requests.get(WP + "/", headers=UA, timeout=90)
    print("plain home has strip:", "tj-from-avoltium" in pl.text, "| cache:", pl.headers.get("x-litespeed-cache"), pl.headers.get("cf-cache-status"), pl.headers.get("age"))
    hr = requests.get(WP + "/?tjfa=" + str(int(time.time())), headers=UA, timeout=90)
    print("fresh home has strip:", "tj-from-avoltium" in hr.text, "| cache:", hr.headers.get("x-litespeed-cache"), hr.headers.get("cf-cache-status"))
    fp = requests.get(WP + "/wp-json/wp/v2/settings", auth=AUTH, headers=UA, timeout=60)
    print("front page setting:", fp.json().get("show_on_front") if fp.ok else fp.status_code, fp.json().get("page_on_front") if fp.ok else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
