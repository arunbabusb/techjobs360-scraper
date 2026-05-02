add_action('rest_api_init', function() {
    // Permanent hook: auto-generate meta desc on new job save
    register_rest_route('tj360fix/v1', '/gen-meta-desc', [
        'methods'  => 'POST',
        'callback' => function($req) {
            global $wpdb;
            $batch  = (int)($req->get_param('batch') ?: 200);
            $offset = (int)($req->get_param('offset') ?: 0);

            // Jobs with empty or missing rank_math_description
            $ids = $wpdb->get_col($wpdb->prepare("
                SELECT p.ID FROM {$wpdb->posts} p
                LEFT JOIN {$wpdb->postmeta} pm
                    ON pm.post_id = p.ID AND pm.meta_key = 'rank_math_description'
                WHERE p.post_type   = 'job_listing'
                AND   p.post_status = 'publish'
                AND   (pm.meta_value IS NULL OR pm.meta_value = '')
                ORDER BY p.ID DESC
                LIMIT %d OFFSET %d
            ", $batch, $offset));

            $done = 0;
            foreach ($ids as $id) {
                $title    = get_the_title($id);
                $company  = get_post_meta($id, '_company_name',  true);
                $location = get_post_meta($id, '_job_location',  true);
                $salary   = get_post_meta($id, '_tj360pro_salary_display', true);
                $type_terms = wp_get_post_terms($id, 'job_listing_type', ['fields'=>'names']);
                $type     = !is_wp_error($type_terms) && $type_terms ? $type_terms[0] : '';

                // Build natural-language description
                $parts = [];
                if ($company)  $parts[] = $company;
                if ($location) $parts[] = $location;
                if ($type)     $parts[] = strtolower($type);
                if ($salary)   $parts[] = $salary;

                if ($parts) {
                    $desc = $title . ' at ' . implode(', ', $parts) . '. Apply now on TechJobs360.';
                } else {
                    $desc = $title . ' — Find and apply for this tech job on TechJobs360. Browse hundreds of open roles updated daily.';
                }

                // Keep under 160 chars
                if (strlen($desc) > 160) {
                    $desc = substr($desc, 0, 157) . '...';
                }

                update_post_meta($id, 'rank_math_description', $desc);
                $done++;
            }

            return ['processed' => $done, 'offset' => $offset, 'batch' => $batch];
        },
        'permission_callback' => function() { return current_user_can('manage_options'); }
    ]);
});

// Permanent: auto-set meta desc on every new/updated job listing
add_action('save_post_job_listing', 'tj360_auto_meta_desc', 25, 1);
function tj360_auto_meta_desc($post_id) {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) return;
    $existing = get_post_meta($post_id, 'rank_math_description', true);
    if ($existing) return;

    $title    = get_the_title($post_id);
    $company  = get_post_meta($post_id, '_company_name',  true);
    $location = get_post_meta($post_id, '_job_location',  true);
    $salary   = get_post_meta($post_id, '_tj360pro_salary_display', true);
    $type_terms = wp_get_post_terms($post_id, 'job_listing_type', ['fields'=>'names']);
    $type     = !is_wp_error($type_terms) && $type_terms ? $type_terms[0] : '';

    $parts = [];
    if ($company)  $parts[] = $company;
    if ($location) $parts[] = $location;
    if ($type)     $parts[] = strtolower($type);
    if ($salary)   $parts[] = $salary;

    $desc = $parts
        ? $title . ' at ' . implode(', ', $parts) . '. Apply now on TechJobs360.'
        : $title . ' — Find and apply for this tech job on TechJobs360.';

    if (strlen($desc) > 160) $desc = substr($desc, 0, 157) . '...';
    update_post_meta($post_id, 'rank_math_description', $desc);
}
