/* TJ360 - category pages add current jobs. The MNC, city, remote, off-campus and company pages
   (/category/<slug>/) list old job-copy posts; new jobs never joined them. Here job listings can
   carry these categories too, the pages list posts AND job listings together, and every new job is
   filed automatically (hourly + on publish). Nothing is removed. Undo: deactivate this snippet. */
if (!function_exists('tj360cf_slugs')) {
  function tj360cf_slugs() {
    return array('mnc-tech-jobs', 'bangalore-tech-jobs', 'hyderabad-tech-jobs', 'pune-tech-jobs', 'delhi-ncr-tech-jobs',
      'mumbai-tech-jobs', 'remote-tech-jobs', 'off-campus-drives-2026', 'tcs-jobs', 'infosys-jobs', 'cognizant-jobs',
      'harman-jobs', 'google-jobs', 'amazon-jobs', 'accenture-jobs', 'wipro-jobs', 'capgemini-jobs', 'cisco-jobs', 'oracle-jobs');
  }
  function tj360cf_slugs_for($id) {
    $co = strtolower((string) get_post_meta($id, '_company_name', true));
    $remote = '1' === (string) get_post_meta($id, '_remote_position', true);
    $out = array();
    $companies = array('tata consultancy' => 'tcs-jobs', 'infosys' => 'infosys-jobs', 'cognizant' => 'cognizant-jobs', 'harman' => 'harman-jobs',
      'google' => 'google-jobs', 'amazon' => 'amazon-jobs', 'accenture' => 'accenture-jobs', 'wipro' => 'wipro-jobs',
      'capgemini' => 'capgemini-jobs', 'cisco' => 'cisco-jobs', 'oracle' => 'oracle-jobs');
    foreach ($companies as $needle => $slug) { if ('' !== $co && false !== strpos($co, $needle)) $out[] = $slug; }
    if ($remote) { $out[] = 'remote-tech-jobs'; }
    $cities = array('Bangalore' => 'bangalore-tech-jobs', 'Hyderabad' => 'hyderabad-tech-jobs', 'Pune' => 'pune-tech-jobs',
      'Mumbai' => 'mumbai-tech-jobs', 'Delhi NCR' => 'delhi-ncr-tech-jobs');
    $city = false;
    foreach ($cities as $name => $slug) { if (has_term($name, 'job_listing_region', $id)) { $out[] = $slug; $city = true; } }
    if (!$remote && has_term('India', 'job_listing_region', $id)) { $out[] = 'mnc-tech-jobs'; }
    if (has_term('Fresher & Entry-Level', 'job_listing_category', $id)) { $out[] = 'off-campus-drives-2026'; }
    return array_values(array_unique($out));
  }
  function tj360cf_assign($id) {
    $id = (int) $id;
    if ('job_listing' !== get_post_type($id) || 'publish' !== get_post_status($id)) return 0;
    $ids = array();
    foreach (tj360cf_slugs_for($id) as $slug) { $c = get_category_by_slug($slug); if ($c) $ids[] = (int) $c->term_id; }
    if ($ids) { wp_set_object_terms($id, $ids, 'category', true); }
    update_post_meta($id, '_tj360_cat_done', '1');
    return count($ids);
  }
}
add_action('init', function () {
  register_taxonomy_for_object_type('category', 'job_listing');
  if (!wp_next_scheduled('tj360cf_hourly')) wp_schedule_event(time() + 300, 'hourly', 'tj360cf_hourly');
}, 20);
add_action('rest_after_insert_job_listing', function ($post) { tj360cf_assign($post->ID); }, 20);
add_action('tj360cf_hourly', function () {
  $ids = get_posts(array('post_type' => 'job_listing', 'post_status' => 'publish', 'numberposts' => 300, 'fields' => 'ids',
    'orderby' => 'date', 'order' => 'DESC', 'date_query' => array(array('after' => '3 days ago')),
    'meta_query' => array(array('key' => '_tj360_cat_done', 'compare' => 'NOT EXISTS'))));
  foreach ($ids as $id) tj360cf_assign($id);
});
add_action('pre_get_posts', function ($q) {
  if (is_admin() || !$q->is_main_query() || !$q->is_category()) return;
  $slug = basename((string) $q->get('category_name'));
  if ('' === $slug) { $o = get_queried_object(); $slug = $o && isset($o->slug) ? $o->slug : ''; }
  if (in_array($slug, tj360cf_slugs(), true)) { $q->set('post_type', array('post', 'job_listing')); }
}, 9999);
add_action('rest_api_init', function () {
  register_rest_route('tj360/v1', '/cat-backfill', array('methods' => 'POST',
    'permission_callback' => function () { return current_user_can('manage_options'); },
    'callback' => function () {
      $ids = get_posts(array('post_type' => 'job_listing', 'post_status' => 'publish', 'numberposts' => -1, 'fields' => 'ids'));
      $n = 0; foreach ($ids as $id) { $n += tj360cf_assign($id) ? 1 : 0; }
      do_action('litespeed_purge_all');
      return array('jobs' => count($ids), 'filed' => $n);
    }));
});
