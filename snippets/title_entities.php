/* TJ360 - clean job titles. Background imports run with no logged-in user, so WordPress
   stores "&" as "&amp;" in titles. Decode on every job save; admin route cleans old ones. */
if (!function_exists('tj360te_clean')) {
  function tj360te_clean($t) {
    for ($i = 0; $i < 3; $i++) { $n = html_entity_decode($t, ENT_QUOTES | ENT_HTML5, 'UTF-8'); if ($n === $t) break; $t = $n; }
    return trim(str_replace(array('<', '>', "\xc2\xa0"), array('', '', ' '), $t));
  }
}
add_filter('wp_insert_post_data', function ($data) {
  if ('job_listing' === $data['post_type'] && false !== strpos($data['post_title'], '&')) {
    $data['post_title'] = wp_slash(tj360te_clean(wp_unslash($data['post_title'])));
  }
  return $data;
}, 99);
add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/title-clean', array('methods' => 'POST',
    'permission_callback' => function () { return current_user_can('manage_options'); },
    'callback' => function () {
      global $wpdb; $n = 0;
      $rows = $wpdb->get_results("SELECT ID, post_title FROM {$wpdb->posts} WHERE post_type='job_listing' AND post_status='publish' AND post_title REGEXP '&(#[0-9]+|#x[0-9a-fA-F]+|[a-zA-Z]+);'");
      foreach ($rows as $r) {
        $new = tj360te_clean($r->post_title);
        if ('' === $new || $new === $r->post_title) continue;
        add_post_meta($r->ID, '_tj360_title_before', wp_slash($r->post_title), true);
        $wpdb->update($wpdb->posts, array('post_title' => $new), array('ID' => $r->ID));
        clean_post_cache($r->ID); $n++;
      }
      do_action('litespeed_purge_all');
      return array('found' => count($rows), 'cleaned' => $n);
    }));
});
