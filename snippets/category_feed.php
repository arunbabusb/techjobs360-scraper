/* TJ360 - city / MNC / fresher / company category pages show current job listings.
   These /category/<slug>/ pages were built from the old job-copy blog posts, so they stopped
   getting new jobs. Here the page's main query is switched to job_listing for these slugs.
   Undo: deactivate this snippet. */
add_action('pre_get_posts', function ($q) {
  if (is_admin() || !$q->is_main_query() || !$q->is_category()) return;
  $slug = (string) $q->get('category_name');
  if ('' === $slug) { $o = get_queried_object(); $slug = $o && isset($o->slug) ? $o->slug : ''; }
  $slug = basename($slug);
  $region = array('bangalore-tech-jobs' => 'Bangalore', 'hyderabad-tech-jobs' => 'Hyderabad', 'pune-tech-jobs' => 'Pune',
                  'mumbai-tech-jobs' => 'Mumbai', 'delhi-ncr-tech-jobs' => 'Delhi NCR');
  $company = array('tcs-jobs' => 'Tata Consultancy', 'infosys-jobs' => 'Infosys', 'cognizant-jobs' => 'Cognizant',
                   'harman-jobs' => 'Harman', 'google-jobs' => 'Google', 'amazon-jobs' => 'Amazon', 'accenture-jobs' => 'Accenture',
                   'wipro-jobs' => 'Wipro', 'capgemini-jobs' => 'Capgemini', 'cisco-jobs' => 'Cisco', 'oracle-jobs' => 'Oracle');
  $tax = array(); $meta = array();
  if (isset($region[$slug])) {
    $tax[] = array('taxonomy' => 'job_listing_region', 'field' => 'name', 'terms' => $region[$slug]);
  } elseif ('remote-tech-jobs' === $slug) {
    $meta[] = array('key' => '_remote_position', 'value' => '1');
  } elseif ('mnc-tech-jobs' === $slug) {
    $meta[] = array('key' => '_remote_position', 'value' => '0');
    $tax[] = array('taxonomy' => 'job_listing_region', 'field' => 'name', 'terms' => 'India');
  } elseif ('off-campus-drives-2026' === $slug) {
    $tax[] = array('taxonomy' => 'job_listing_category', 'field' => 'name', 'terms' => 'Fresher & Entry-Level');
  } elseif (isset($company[$slug])) {
    $meta[] = array('key' => '_company_name', 'value' => $company[$slug], 'compare' => 'LIKE');
  } else { return; }
  $q->set('category_name', ''); $q->set('cat', ''); $q->set('category__in', array());
  $q->set('post_type', 'job_listing'); $q->set('post_status', 'publish');
  $q->set('orderby', 'date'); $q->set('order', 'DESC');
  if ($tax) $q->set('tax_query', $tax);
  if ($meta) $q->set('meta_query', $meta);
}, 20);
