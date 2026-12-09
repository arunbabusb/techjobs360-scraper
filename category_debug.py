#!/usr/bin/env python3
"""Read-only: why do category pages not list the jobs filed under them?"""
import json
from article_quality import with_temp_route

CODE = r"""add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/cat-debug', array('methods' => 'GET', 'permission_callback' => function () { return current_user_can('manage_options'); },
  'callback' => function () {
    $out = array();
    foreach ($GLOBALS['wp_filter']['pre_get_posts']->callbacks as $prio => $cbs) {
      foreach ($cbs as $cb) {
        $f = $cb['function']; $r = null;
        try { $r = is_array($f) ? new ReflectionMethod($f[0], $f[1]) : new ReflectionFunction($f); } catch (Throwable $e) {}
        $out['pre_get_posts'][] = $prio . ' ' . ($r ? basename($r->getFileName()) . ':' . $r->getStartLine() : 'unknown');
      }
    }
    foreach (array('posts_pre_query', 'the_posts', 'posts_request', 'posts_where', 'request') as $h) {
      if (isset($GLOBALS['wp_filter'][$h])) {
        foreach ($GLOBALS['wp_filter'][$h]->callbacks as $prio => $cbs) foreach ($cbs as $cb) {
          $f = $cb['function']; $r = null;
          try { $r = is_array($f) ? new ReflectionMethod($f[0], $f[1]) : new ReflectionFunction($f); } catch (Throwable $e) {}
          $out[$h][] = $prio . ' ' . ($r ? basename($r->getFileName()) . ':' . $r->getStartLine() : 'unknown');
        }
      }
    }
    return $out;
  }));
});"""
print(json.dumps(with_temp_route(CODE, "TJ360 temp article check (delete)", "/tj360/v1/cat-debug"), indent=1))
