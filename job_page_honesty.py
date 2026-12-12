"""Make job pages say where the apply button really goes (11 Dec 2026).

Arun approved this on 11 Dec 2026 after the growth audit found job pages that
said "It opens Tata Electronics's own application page" while the button went
to LinkedIn, and a skills table listing STAAD.Pro and ETAP for a semiconductor
wet-etch role.

New pages get the honest wording from deep_job_masterclass_engine.py. This
script moves the pages that already exist onto it, and fixes the badge at the
top of every job page (snippet 206), which said "Verified Opening · Sourced
from official employer portal" for every job.

    python job_page_honesty.py badge [--dry-run]       # snippet 206 badge, backed up first
    python job_page_honesty.py relabel [--apply] [--limit N]
        (12 Dec 2026: also swaps in the computed take-home pay table)
        Existing job pages: honest apply labels and a skills / interview section
        for the role's own family. Dry run by default. Only pages on the current
        template (they carry id="section-stack") are touched, and only the apply
        wording and the skills and interview sections change; the employer's
        description, title and everything else stay as they are.
        stats/job_page_honesty.json lists what changed. Undo per page: WordPress
        revisions.
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone

from deep_job_masterclass_engine import _domain, apply_target, generate_3000_word_job_guide
from techjobs360_pipeline import WP_URL, log, wp_headers

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, "stats", "job_page_honesty.json")

OLD_BADGE = ('<span style="color:#059669;font-weight:600;">Verified Opening</span> &middot; '
             'Sourced from official employer portal')
NEW_BADGE = ('<span style="color:#059669;font-weight:600;">Job opening</span> &middot; \' . '
             '( preg_match( \'~linkedin\\.com~i\', (string) $apply_url ) ? \'Apply link opens the posting on LinkedIn\' '
             ': \'Apply link opens the original posting\' ) . \'')

APOS = r"(?:'|&#039;|&#x27;|&#8217;|’)"
ARROW = r"(?:\s*(?:&rarr;|→|&#8594;))?"


def _req(method, path, body=None, timeout=90):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{WP_URL}/wp-json{path}", data=data, headers=wp_headers(), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"null")


def _purge():
    try:
        urllib.request.urlopen(urllib.request.Request(f"{WP_URL}/wp-json/litespeed/v1/purge_all",
                                                      headers=wp_headers(), method="POST"), timeout=30)
        log("Page cache purged.")
    except Exception as e:  # noqa: BLE001
        log(f"Cache purge not available ({type(e).__name__}); pages refresh as the cache expires.")


def badge(args):
    sn = _req("GET", "/code-snippets/v1/snippets/206")
    code = sn.get("code") or ""
    if "Apply link opens the original posting" in code:
        log("Snippet 206 badge already honest; nothing to do.")
        return
    n = code.count(OLD_BADGE)
    log(f"Snippet 206: {len(code)} bytes, active={sn.get('active')}, old badge found {n} time(s).")
    if n != 1:
        raise SystemExit("Expected the old badge exactly once; not changing anything.")
    if "$apply_url" not in code.split(OLD_BADGE)[0]:
        raise SystemExit("$apply_url is not set before the badge; not changing anything.")
    new = code.replace(OLD_BADGE, NEW_BADGE)
    if args.dry_run:
        log("[DRY RUN] would change the badge to 'Job opening · Apply link opens ...'.")
        return
    os.makedirs(os.path.join(HERE, "backups"), exist_ok=True)
    with open(os.path.join(HERE, "backups", "snippet_206_before_honest_badge.php"), "w", encoding="utf-8") as f:
        f.write(code)
    saved = _req("POST", "/code-snippets/v1/snippets/206", {"code": new, "active": True})
    if not saved.get("active"):
        saved["active"] = _req("POST", "/code-snippets/v1/snippets/206", {"active": True}).get("active")
    ok = (saved.get("code") or "") == new and saved.get("active")
    log(f"Snippet 206 saved: code matches={(saved.get('code') or '') == new}, active={saved.get('active')}")
    if not ok:
        # Put the old code straight back rather than leave job pages broken.
        _req("POST", "/code-snippets/v1/snippets/206", {"code": code, "active": True})
        print("::error::Snippet 206 did not save as expected; the old code was restored.")
        raise SystemExit(1)
    _purge()


def _pages():
    page = 1
    while True:
        try:
            items = _req("GET", f"/wp/v2/job-listings?status=publish&per_page=50&page={page}&context=edit"
                                "&orderby=id&order=desc&_fields=id,title,content,meta,link")
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return
            raise
        if not items:
            return
        yield from items
        if len(items) < 50:
            return
        page += 1


def _section(body):
    m = re.search(r'<h2 id="section-stack".*?(?=<h2 id="section-salary")', body, re.S)
    return m.group(0) if m else None


def _salary_section(body):
    m = re.search(r'<h2 id="section-salary".*?(?=<div class="tj360-tools-box)', body, re.S)
    return m.group(0) if m else None


def fix_content(raw, title, company, apply_url):
    """Return the page content with honest apply wording and a role-matched skills section."""
    role = title.split(" at ")[0].strip() if " at " in title else title
    t = apply_target(apply_url, company)
    e = html.escape
    out = raw
    out = re.sub(rf"You apply on the employer{APOS}s own site, and TechJobs360 never charges candidates\.",
                 e(t["sentence"]), out)
    out = re.sub(rf"(<strong[^>]*>)On the employer{APOS}s site(</strong>)", lambda m: m.group(1) + e(t["cell"]) + m.group(2), out)
    out = re.sub(rf"Use the apply button below\. It opens [^<]*?{APOS}s own application page\.", e(t["faq"]), out)
    out = re.sub(rf"We check listings against the employer{APOS}s page every day and take down jobs that have closed\.",
                 "We re-check the apply link every day and take down jobs whose posting has closed.", out)
    out = re.sub(rf"Apply on the employer{APOS}s site{ARROW}(\s*</a>)", lambda m: e(t["button"]) + " &rarr;" + m.group(1), out)
    out = re.sub(rf"Read the full description on the employer{APOS}s site{ARROW}", e(t["full"]) + " &rarr;", out)

    old = _section(out)
    if old:
        ref = generate_3000_word_job_guide(title, company or "the employer", "-", "-", "<p>-</p>", apply_url or "")
        new = _section(ref)
        if new and new != old:
            out = out.replace(old, new, 1)
    # Take-home pay example (12 Dec 2026): computed table replaces the old hard-coded one.
    old_pay = _salary_section(out)
    if old_pay:
        ref = generate_3000_word_job_guide(title, company or "the employer", "-", "-", "<p>-</p>", apply_url or "")
        new_pay = _salary_section(ref)
        if new_pay and new_pay != old_pay:
            out = out.replace(old_pay, new_pay, 1)
    return out, t["kind"], _domain(role.lower())["name"]


def relabel(args):
    report = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "applied": args.apply,
              "limit": args.limit, "pages_seen": 0, "current_template": 0, "changed": 0, "errors": 0,
              "by_apply_target": {}, "by_family": {}, "sample": []}
    kinds, families = Counter(), Counter()
    for item in _pages():
        report["pages_seen"] += 1
        raw = (item.get("content") or {}).get("raw") or ""
        if 'id="section-stack"' not in raw:
            continue
        report["current_template"] += 1
        if report["changed"] >= args.limit:
            continue
        meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
        title = html.unescape((item.get("title") or {}).get("raw") or "").strip()
        company = str(meta.get("_company_name") or "").strip() or (title.rsplit(" at ", 1)[1].strip() if " at " in title else "")
        apply_url = str(meta.get("_application") or "").strip()
        if not apply_url.startswith("http"):
            m = re.search(r'<div class="tj-apply[^"]*"[^>]*>.*?<a href="(https?://[^"]+)"', raw, re.S)
            apply_url = html.unescape(m.group(1)) if m else ""
        new, kind, family = fix_content(raw, title, company, apply_url)
        if new == raw:
            continue
        kinds[kind] += 1
        families[family] += 1
        if args.apply:
            try:
                _req("POST", f"/wp/v2/job-listings/{item['id']}", {"content": new})
                time.sleep(0.4)
            except Exception as ex:  # noqa: BLE001
                report["errors"] += 1
                log(f"  ! {item['id']}: {type(ex).__name__} {ex}")
                if report["errors"] >= 10:
                    log("Too many errors; stopping this run.")
                    break
                continue
        report["changed"] += 1
        if len(report["sample"]) < 40:
            report["sample"].append({"id": item["id"], "link": item.get("link"), "title": title,
                                     "apply": kind, "family": family})
    report["by_apply_target"], report["by_family"] = dict(kinds), dict(families)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    log(f"Job pages seen {report['pages_seen']}, on current template {report['current_template']}, "
        f"{'changed' if args.apply else 'would change'} {report['changed']}, errors {report['errors']}.")
    log(f"Apply targets: {dict(kinds)}")
    log(f"Role families: {dict(families)}")
    if args.apply and report["changed"]:
        _purge()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["badge", "relabel"])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=25)
    args = ap.parse_args()
    {"badge": badge, "relabel": relabel}[args.task](args)


if __name__ == "__main__":
    sys.exit(main())
