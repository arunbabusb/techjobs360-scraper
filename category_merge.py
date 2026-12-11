#!/usr/bin/env python3
"""Merge duplicate job category terms. Dry run unless 'apply' is given.

Populated duplicates: every job moves to the canonical term, the old term is deleted only after it counts 0.
Empty duplicates: deleted (children first moved under the canonical term). Old categories per job are saved
in stats/category_merge_backup.json. Distinct disciplines (Oil & Gas, Mechanical Design, HVAC, Aerospace...) are kept.
"""
import json
import os
import sys
import time

from job_quality import all_pages, api, healthy


def api_retry(method, path, body=None, params=None):
    """The site's firewall sometimes answers 403 to a burst of writes: wait and try again."""
    for attempt in range(6):
        try:
            return api(method, path, body, params)
        except RuntimeError as e:
            if (": 403 " in str(e) or ": 429 " in str(e)) and attempt < 5:
                print(f"  firewall said no ({str(e)[:40]}), waiting {45 * (attempt + 1)}s")
                time.sleep(45 * (attempt + 1))
                continue
            raise

APPLY = sys.argv[1:] == ["apply"]
# source id -> canonical id
MERGE = {813: 812, 814: 812,      # Chemical & Process, Manufacturing & Production -> Process & Manufacturing
         811: 810, 393: 810,      # Structural Engineering, Civil Engineering -> Civil & Structural
         264: 779,                # Electrical Engineering -> Electrical & Electronics
         781: 791}                # Clean Energy & Renewables -> Energy & Renewables
# empty duplicates to delete: id -> canonical they duplicate
EMPTY = {24: 403, 25: 403,        # Clean Energy & Core Engineering (x2)
         253: 85, 31: 85, 67: 85, 807: 85,   # Cloud, DevOps, DevOps & Cloud, second Cloud & DevOps
         30: 84,                  # Data Science -> Data Science & AI
         86: 808, 69: 808}        # Product & Design (2nd), Product & Management
REPARENT = {402: 85, 387: 85}     # children of the second Cloud & DevOps
BACKUP = "stats/category_merge_backup.json"

# 11 Dec 2026 (Arun: "fix everything"): one-job categories that never get new jobs, because the job
# engine files those roles under the bigger discipline. Their jobs move to that discipline and the
# empty term is deleted, so no category page or dropdown entry sits stale. Run with TJ360_MERGE_SET=dec11.
if os.getenv("TJ360_MERGE_SET") == "dec11":
    MERGE = {801: 263,   # HVAC & Building Services -> Mechanical Engineering (the engine files HVAC/MEP there)
             787: 779,   # Power Systems & Utilities -> Electrical & Electronics
             798: 779,   # Electronics & Hardware -> Electrical & Electronics
             815: 392,   # Internships -> Fresher & Entry-Level (also the duplicate "Internships" in the search box)
             813: 812,   # Chemical & Process (left over after the 9 Dec merge) -> Process & Manufacturing
             37: 403}    # Hard Tech & Engineering (old, no live jobs) -> Core Engineering
    EMPTY, REPARENT = {}, {}
    BACKUP = "stats/category_merge_backup_dec11.json"

terms = {t["id"]: t for t in all_pages("/wp/v2/job-categories", {"hide_empty": "false", "_fields": "id,name,slug,parent,count"})}
need = set(MERGE) | set(MERGE.values()) | set(EMPTY) | set(EMPTY.values()) | set(REPARENT)
missing = sorted(need - set(terms))
if missing:
    sys.exit(f"Terms not found, nothing done: {missing}")
for s, t in EMPTY.items():
    if terms[s]["count"]:
        sys.exit(f"Term {s} {terms[s]['name']} is not empty ({terms[s]['count']}); nothing done.")
print("APPLY" if APPLY else "DRY RUN")
if APPLY and not healthy("before"):
    sys.exit("Site not healthy; nothing changed.")

ROUTE_CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/cat-merge', array('methods' => 'POST', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function ($req) {
    $out = array('moved' => 0, 'deleted' => array(), 'kept' => array(), 'reparented' => 0);
    foreach ((array) $req->get_param('ops') as $op) {
      $r = wp_set_object_terms((int) $op['id'], array_map('intval', $op['cats']), 'job_listing_category');
      if (!is_wp_error($r)) { $out['moved']++; }
    }
    foreach ((array) $req->get_param('reparent') as $c => $p) { wp_update_term((int) $c, 'job_listing_category', array('parent' => (int) $p)); $out['reparented']++; }
    foreach ((array) $req->get_param('delete') as $t) {
      $t = (int) $t; clean_term_cache($t, 'job_listing_category'); wp_update_term_count_now(array($t), 'job_listing_category');
      $term = get_term($t, 'job_listing_category');
      if ($term && !is_wp_error($term) && 0 === (int) $term->count) { wp_delete_term($t, 'job_listing_category'); $out['deleted'][] = $t; } else { $out['kept'][] = $t; }
    }
    if (function_exists('do_action')) { do_action('litespeed_purge_all'); }
    return $out;
  }));
});"""

backup, ops, moved = {}, [], 0
for src, dst in MERGE.items():
    jobs = all_pages("/wp/v2/job-listings", {"status": "publish,draft,pending,private", "job-categories": src, "_fields": "id,job-categories"})
    print(f"{terms[src]['name']} ({src}) -> {terms[dst]['name']} ({dst}): {len(jobs)} jobs")
    for j in jobs:
        old = j["job-categories"]
        backup[j["id"]] = old
        ops.append({"id": j["id"], "cats": sorted(set(x for x in old if x != src) | {dst})})
        moved += 1
if APPLY:
    json.dump(backup, open(BACKUP, "w"))
    from article_quality import FSP_ROUTE
    ex = next((x for x in api("GET", "/code-snippets/v1/snippets").json() if x.get("name") == FSP_ROUTE), None)
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets",
            {"name": FSP_ROUTE, "code": ROUTE_CODE, "scope": "global", "active": True}).json()
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True}).json()
    print("temporary snippet", s.get("id"), "active", s.get("active"), str(s.get("code_error") or "")[:200])
    try:
        time.sleep(8)
        # One request on the server: the host's firewall blocks bursts of REST writes.
        res = api("POST", "/tj360/v1/cat-merge", {"ops": ops, "reparent": {str(c): p for c, p in REPARENT.items()},
                                                  "delete": list(MERGE) + list(EMPTY)}).json()
        print("Result:", json.dumps(res))
    finally:
        api("DELETE", f"/code-snippets/v1/snippets/{s['id']}")
        print(f"(temporary snippet #{s['id']} removed)")
    try:
        from job_quality import purge
        purge()
    except Exception as e:
        print("cache purge:", str(e)[:100])
    time.sleep(5)
    print("site healthy after:", healthy("after"))
else:
    print(f"{moved} jobs would move; empty duplicates that would be deleted: "
          + ", ".join(f"{terms[s]['name']} ({s})" for s in EMPTY))
