function tj360_catjobs_rules( $slug ) {
    $city = array(
        'bangalore-tech-jobs' => 'bengaluru|bangalore', 'hyderabad-tech-jobs' => 'hyderabad|secunderabad',
        'pune-tech-jobs' => 'pune', 'mumbai-tech-jobs' => 'mumbai|navi mumbai|thane',
        'delhi-ncr-tech-jobs' => 'delhi|gurgaon|gurugram|noida|ghaziabad|faridabad',
    );
    $company = array(
        'accenture-jobs' => 'accenture', 'amazon-jobs' => 'amazon', 'capgemini-jobs' => 'capgemini',
        'google-jobs' => 'google', 'harman-jobs' => 'harman', 'infosys-jobs' => 'infosys',
        'oracle-jobs' => 'oracle', 'tcs-jobs' => 'tata consultancy|tcs', 'wipro-jobs' => 'wipro',
    );
    return array(
        'loc' => isset( $city[ $slug ] ) ? $city[ $slug ] : '',
        'co'  => isset( $company[ $slug ] ) ? $company[ $slug ] : '',
        'remote' => ( 'remote-tech-jobs' === $slug ),
    );
}
add_action( 'pre_get_posts', function ( $q ) {
    if ( is_admin() || ! $q->is_main_query() || ! $q->is_category() ) { return; }
    $term = get_queried_object();
    if ( ! $term || empty( $term->term_taxonomy_id ) ) { return; }
    // Take over the category condition (done in the SQL below) so job listings can match too.
    $q->set( 'tj360_catjobs', $term->slug );
    $q->set( 'tj360_cat_tt', (int) $term->term_taxonomy_id );
    $q->set( 'category_name', '' );
    $q->set( 'cat', '' );
    $q->set( 'post_type', array( 'post', 'job_listing' ) );
} );
add_filter( 'posts_where', function ( $where, $q ) {
    global $wpdb;
    $slug = $q->get( 'tj360_catjobs' );
    if ( ! $slug || ! $q->is_main_query() ) { return $where; }
    $r   = tj360_catjobs_rules( $slug );
    $or  = array();
    $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id JOIN {$wpdb->terms} t ON t.term_id = tt.term_id WHERE tr.object_id = {$wpdb->posts}.ID AND tt.taxonomy = 'job_listing_category' AND t.slug = %s )", $slug );
    if ( $r['loc'] ) { $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_job_location' AND pm.meta_value REGEXP %s )", '(^|[^a-z])(' . $r['loc'] . ')([^a-z]|$)' ); }
    if ( $r['co'] )  { $or[] = $wpdb->prepare( "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_company_name' AND pm.meta_value REGEXP %s )", '(^|[^a-z])(' . $r['co'] . ')([^a-z]|$)' ); }
    if ( $r['remote'] ) { $or[] = "EXISTS ( SELECT 1 FROM {$wpdb->postmeta} pm WHERE pm.post_id = {$wpdb->posts}.ID AND pm.meta_key = '_remote_position' AND pm.meta_value = '1' )"; }
    $old  = $wpdb->prepare( "{$wpdb->posts}.post_type = 'post' AND EXISTS ( SELECT 1 FROM {$wpdb->term_relationships} tr WHERE tr.object_id = {$wpdb->posts}.ID AND tr.term_taxonomy_id = %d )", (int) $q->get( 'tj360_cat_tt' ) );
    $jobs = "{$wpdb->posts}.post_type = 'job_listing' AND ( " . implode( ' OR ', $or ) . ' )';
    return $where . " AND ( ( {$old} ) OR ( {$jobs} ) )";
}, 20, 2 );
