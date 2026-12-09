#!/usr/bin/env python3
"""Read-only: why do category pages not list the jobs filed under them?"""
import json
from article_quality import with_temp_route

CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/cat-debug', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function () {
    $out = array();
    foreach (array('mnc-tech-jobs', 'tcs-jobs', 'off-campus-drives-2026', 'bangalore-tech-jobs') as $slug) {
      $c = get_category_by_slug($slug);
      if (!$c) { $out[$slug] = 'no such category'; continue; }
      $jobs = new WP_Query(array('post_type' => 'job_listing', 'post_status' => 'publish', 'cat' => $c->term_id, 'posts_per_page' => 3, 'fields' => 'ids'));
      $both = new WP_Query(array('post_type' => array('post', 'job_listing'), 'post_status' => 'publish', 'cat' => $c->term_id, 'posts_per_page' => 3));
      $out[$slug] = array('term_id' => $c->term_id, 'term_count' => $c->count, 'jobs_in_cat' => $jobs->found_posts, 'sample' => $jobs->posts,
        'both_found' => $both->found_posts, 'both_types' => wp_list_pluck($both->posts, 'post_type'));
    }
    $out['taxonomy_objects'] = get_taxonomy('category')->object_type;
    $out['hook_priority'] = has_action('pre_get_posts');
    $out['hook_prios'] = isset($GLOBALS['wp_filter']['pre_get_posts']) ? array_keys($GLOBALS['wp_filter']['pre_get_posts']->callbacks) : array();
    return $out;
  }));
});"""
print(json.dumps(with_temp_route(CODE, "TJ360 temp article check (delete)", "/tj360/v1/cat-debug"), indent=1))
