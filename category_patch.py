#!/usr/bin/env python3
"""Make the category pages find current jobs whose job category is spelled differently from the page
(10 Dec 2026: /category/backend-developer/ looked for 'backend-developer', jobs are filed under
'backend-development'). Edits the live snippet in place. Dry run unless --apply. The old code is saved in
stats/ and put back if the site or any page gets worse."""
import re
import subprocess
import sys
import tempfile
import time

import requests

from job_quality import UA, WP, api, healthy, purge

NAME = "TJ360 - category pages include new jobs"
PAGES = ["software-engineering", "backend-developer", "frontend-developer", "full-stack-developer",
         "qa-automation-testing", "data-science-ai", "cloud-devops", "android-mobile-developer",
         "product-tech-operations", "mnc-tech-jobs", "bangalore-tech-jobs", "hyderabad-tech-jobs",
         "pune-tech-jobs", "delhi-ncr-tech-jobs", "mumbai-tech-jobs", "remote-tech-jobs",
         "off-campus-drives-2026", "tcs-jobs", "infosys-jobs", "cognizant-jobs", "cisco-jobs"]

# (text in the live snippet, what replaces it)
EDITS = [
    ("""    return array(
        'loc' => isset( $city[ $slug ] ) ? $city[ $slug ] : '',""",
     """    // Page name => job category name, where the two are spelled differently.
    $alias = array(
        'backend-developer' => 'backend-development', 'frontend-developer' => 'frontend-development',
        'full-stack-developer' => 'full-stack-development', 'qa-automation-testing' => 'qa-testing',
        'off-campus-drives-2026' => 'fresher',
    );
    // Pages with no job category of their own: match the job title.
    $title = array(
        'android-mobile-developer' => 'android|ios|flutter|react native|mobile developer|mobile engineer',
        'product-tech-operations' => 'product manager|program manager|business analyst|operations manager|technical writer',
    );
    return array(
        'job_cat' => isset( $alias[ $slug ] ) ? $alias[ $slug ] : $slug,
        'title' => isset( $title[ $slug ] ) ? $title[ $slug ] : '',
        'loc' => isset( $city[ $slug ] ) ? $city[ $slug ] : '',"""),
    ("""t.slug = %s )", $slug );""", """t.slug IN ( %s, %s ) )", $slug, $r['job_cat'] );"""),
    ("""    $old  = $wpdb->prepare(""",
     """    if ( $r['title'] ) { $or[] = $wpdb->prepare( "{$wpdb->posts}.post_title REGEXP %s", '(^|[^a-z])(' . $r['title'] . ')([^a-z]|$)' ); }
    $old  = $wpdb->prepare("""),
    ("""'tcs-jobs' => 'tata consultancy|tcs', 'wipro-jobs' => 'wipro',""",
     """'tcs-jobs' => 'tata consultancy|tcs', 'wipro-jobs' => 'wipro',
        'cognizant-jobs' => 'cognizant', 'cisco-jobs' => 'cisco',"""),
]


# Jobs filed under the page's own category (MNC, Off-Campus). This line was added to the live snippet
# earlier, then lost when site-fixes wrote the older copy over it, so put it back when it is missing.
ANCHOR = "    if ( $r['loc'] ) {"
OWN_CATEGORY = ("    $or[] = $wpdb->prepare( \"EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr2 WHERE tr2.object_id = {$wpdb->posts}.ID "
                "AND tr2.term_taxonomy_id = %d )\", (int) $q->get( 'tj360_cat_tt' ) );   // jobs filed under this very category\n")


def patch(code):
    code = code.replace("\r\n", "\n")
    if "tr2.term_taxonomy_id" not in code:
        if code.count(ANCHOR) != 1:
            sys.exit("Expected the location line once; nothing changed.")
        code = code.replace(ANCHOR, OWN_CATEGORY + ANCHOR)
    for old, new in EDITS:
        if code.count(old) != 1:
            sys.exit(f"Expected text found {code.count(old)} times; nothing changed: {old[:60]!r}")
        code = code.replace(old, new)
    return code


def show(label):
    out = {}
    for s in PAGES:
        for attempt in range(3):
            r = requests.get(f"{WP}/category/{s}/?v={int(time.time())}", headers=UA, timeout=90)
            if r.status_code < 500:
                break
            time.sleep(15)
        m = re.search(r'tj360c-count">([\d,]+) listing', r.text)
        n = int(m.group(1).replace(",", "")) if m else -1
        ages = re.findall(r'(\d+ (?:d|h|m|w) ago)', r.text)[:3]
        print(f"[{label}] {s}: HTTP {r.status_code}, {n} listings, newest: {ages}")
        out[s] = (r.status_code, n)
        time.sleep(1)
    return out


def main():
    snip = next((x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == NAME), None)
    if not snip:
        sys.exit(f"Snippet '{NAME}' not found; nothing changed.")
    old = snip["code"]
    print(f"snippet #{snip['id']} active={snip.get('active')}, {len(old)} bytes")
    if "'job_cat'" in old:
        sys.exit("Already patched; nothing to do.")
    new = patch(old)
    with tempfile.NamedTemporaryFile("w", suffix=".php", delete=False) as f:
        f.write("<?php\n" + new)
    subprocess.run(["php", "-l", f.name], check=True)
    before = show("before")
    if "--apply" not in sys.argv:
        print("DRY RUN: the live code accepts the change; nothing was written.")
        return
    open("stats/category_snippet_backup.php", "w").write(old)
    if not healthy("before"):
        sys.exit("Site not healthy; nothing changed.")
    api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"code": new})
    purge()
    time.sleep(6)
    after = show("after")
    ok = healthy("after") and all(after[s][0] == before[s][0] and after[s][1] >= before[s][1] for s in PAGES)
    if not ok:
        api("POST", f"/code-snippets/v1/snippets/{snip['id']}", {"code": old})
        purge()
        sys.exit("PROBLEM: a page got worse or the site was unhealthy; the old code was put back.")
    print("Patched and checked: every page kept or gained listings.")


if __name__ == "__main__":
    main()
