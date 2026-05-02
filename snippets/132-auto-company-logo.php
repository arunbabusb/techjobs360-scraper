// Store Clearbit logo URLs (client-side fetch) + SVG initials fallback for all jobs
add_action('rest_api_init', function() {
    register_rest_route('tj360fix/v1', '/set-logos', [
        'methods'  => 'POST',
        'callback' => function($req) {
            global $wpdb;
            $batch  = (int)($req->get_param('batch') ?: 300);
            $offset = (int)($req->get_param('offset') ?: 0);

            $known_domains = [
                'meesho'=>'meesho.com','postman'=>'postman.com','speechify'=>'speechify.com',
                'phonepe'=>'phonepe.com','druva'=>'druva.com','cred'=>'cred.club',
                'doordash'=>'doordash.com','meta'=>'meta.com','lemonio'=>'lemon.io',
                'lemon'=>'lemon.io','inmobi'=>'inmobi.com','groww'=>'groww.in',
                'twilio'=>'twilio.com','deel'=>'deel.com','binance'=>'binance.com',
                'chime'=>'chime.com','amgen'=>'amgen.com','google'=>'google.com',
                'amazon'=>'amazon.com','microsoft'=>'microsoft.com','apple'=>'apple.com',
                'netflix'=>'netflix.com','stripe'=>'stripe.com','airbnb'=>'airbnb.com',
                'uber'=>'uber.com','lyft'=>'lyft.com','github'=>'github.com',
                'gitlab'=>'gitlab.com','atlassian'=>'atlassian.com','slack'=>'slack.com',
                'salesforce'=>'salesforce.com','shopify'=>'shopify.com','figma'=>'figma.com',
                'notion'=>'notion.so','databricks'=>'databricks.com','mongodb'=>'mongodb.com',
                'cloudflare'=>'cloudflare.com','vercel'=>'vercel.com','reddit'=>'reddit.com',
                'samsara'=>'samsara.com','okta'=>'okta.com','datadog'=>'datadoghq.com',
                'mindrift'=>'mindrift.ai','paytm'=>'paytm.com','zomato'=>'zomato.com',
                'swiggy'=>'swiggy.com','razorpay'=>'razorpay.com','zerodha'=>'zerodha.com',
                'freshworks'=>'freshworks.com','zoho'=>'zoho.com','infosys'=>'infosys.com',
                'wipro'=>'wipro.com','hcl'=>'hcltech.com','twitter'=>'twitter.com',
                'linkedin'=>'linkedin.com','adobe'=>'adobe.com','nvidia'=>'nvidia.com',
                'intel'=>'intel.com','ibm'=>'ibm.com','oracle'=>'oracle.com',
                'sap'=>'sap.com','vmware'=>'vmware.com','cisco'=>'cisco.com',
                'qualcomm'=>'qualcomm.com','arm'=>'arm.com','snowflake'=>'snowflake.com',
                'palantir'=>'palantir.com','confluent'=>'confluent.io',
                'hashicorp'=>'hashicorp.com','grafana'=>'grafana.com',
                'postmanlabs'=>'postman.com',
            ];

            $jobs = $wpdb->get_results($wpdb->prepare("
                SELECT p.ID,
                    MAX(CASE WHEN pm.meta_key='_company_name' THEN pm.meta_value END) AS company
                FROM {$wpdb->posts} p
                JOIN {$wpdb->postmeta} pm ON pm.post_id = p.ID
                LEFT JOIN {$wpdb->postmeta} logo
                    ON logo.post_id = p.ID AND logo.meta_key = '_company_logo'
                WHERE p.post_type='job_listing' AND p.post_status='publish'
                AND (logo.meta_value IS NULL OR logo.meta_value = '')
                AND pm.meta_key = '_company_name'
                GROUP BY p.ID
                HAVING company IS NOT NULL AND company != '' AND company != 'name'
                ORDER BY p.ID DESC
                LIMIT %d OFFSET %d
            ", $batch, $offset));

            $clearbit = 0; $initials = 0;
            foreach ($jobs as $job) {
                $name = trim($job->company);
                $slug = strtolower(preg_replace('/[^a-z0-9]/', '', $name));

                if (isset($known_domains[$slug])) {
                    $logo_url = 'https://logo.clearbit.com/' . $known_domains[$slug];
                    $clearbit++;
                } else {
                    // SVG initials avatar (fetched inline, no external request)
                    $initials = strtoupper(implode('', array_map(function($w){ return $w[0]; },
                        array_filter(explode(' ', preg_replace('/[^\w\s]/', '', $name)), function($w){ return strlen($w) > 0; })
                    )));
                    $initials = substr($initials, 0, 2);
                    if (!$initials) $initials = strtoupper(substr($name, 0, 2));
                    $colors = ['0073aa','2e7d32','c62828','6a1a6a','1565c0','00695c','e65100','4a148c'];
                    $color  = $colors[abs(crc32($name)) % count($colors)];
                    $svg    = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="8" fill="#'.$color.'"/><text x="32" y="42" font-family="Arial,sans-serif" font-size="24" font-weight="bold" fill="white" text-anchor="middle">'.$initials.'</text></svg>';
                    $logo_url = 'data:image/svg+xml;base64,' . base64_encode($svg);
                    $initials++;
                }

                update_post_meta($job->ID, '_company_logo', $logo_url);
            }

            return ['processed' => count($jobs), 'clearbit' => $clearbit, 'initials' => $initials, 'offset' => $offset];
        },
        'permission_callback' => function() { return current_user_can('manage_options'); }
    ]);
});

// Hook for new jobs
add_action('save_post_job_listing', 'tj360_set_company_logo', 30, 1);
function tj360_set_company_logo($post_id) {
    if (wp_is_post_revision($post_id) || wp_is_post_autosave($post_id)) return;
    if (get_post_meta($post_id, '_company_logo', true)) return;

    $name = trim(get_post_meta($post_id, '_company_name', true));
    if (!$name || $name === 'name') return;

    $slug = strtolower(preg_replace('/[^a-z0-9]/', '', $name));
    $known = ['meesho'=>'meesho.com','postman'=>'postman.com','cred'=>'cred.club',
              'google'=>'google.com','meta'=>'meta.com','stripe'=>'stripe.com',
              'github'=>'github.com','mongodb'=>'mongodb.com','twilio'=>'twilio.com',
              'databricks'=>'databricks.com','figma'=>'figma.com','gitlab'=>'gitlab.com',
              'vercel'=>'vercel.com','cloudflare'=>'cloudflare.com'];

    if (isset($known[$slug])) {
        update_post_meta($post_id, '_company_logo', 'https://logo.clearbit.com/' . $known[$slug]);
    } else {
        $init = strtoupper(implode('', array_map(function($w){ return $w[0]; },
            array_filter(explode(' ', preg_replace('/[^\w\s]/', '', $name)), 'strlen'))));
        $init = substr($init ?: strtoupper($name), 0, 2);
        $col  = ['0073aa','2e7d32','c62828','6a1a6a','1565c0'][abs(crc32($name)) % 5];
        $svg  = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="8" fill="#'.$col.'"/><text x="32" y="42" font-family="Arial,sans-serif" font-size="24" font-weight="bold" fill="white" text-anchor="middle">'.$init.'</text></svg>';
        update_post_meta($post_id, '_company_logo', 'data:image/svg+xml;base64,' . base64_encode($svg));
    }
}
