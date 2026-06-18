<?php
/**
 * Plugin Name: TechJobs360 SEO Enhancer
 * Description: Fixes all Google Search Console issues: noindex expired/search pages (single Rank Math robots tag), expired jobs dropped from sitemap, 410 Gone for deleted job URLs, full JobPosting schema with salary+employment type, WebSite/Organisation schema, FAQPage, BreadcrumbList, canonical tags, OG tags
 * Version: 2.3.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ── Noindex: expired jobs & search/taxonomy pages ───────────────────────────
// A job is "expired" once _job_expires (set by the scraper to posted + N days,
// or backfilled on old jobs) is in the past. Expired jobs and on-site search
// results are thin/soft-404 content that should drop out of Google.

function tj360_should_noindex(): bool {
    if (is_search()) {
        return true; // on-site search results are thin content
    }
    if (is_singular('job_listing')) {
        $expires = get_post_meta(get_queried_object_id(), '_job_expires', true);
        if ($expires && strtotime($expires) < time()) {
            return true; // expired listing
        }
    }
    return false;
}

// Preferred path: when Rank Math is active, drive ITS robots meta so the page
// has a single, clean robots tag (no conflict with Rank Math's own output) and
// Rank Math automatically drops the URL from its sitemap.
add_filter('rank_math/frontend/robots', 'tj360_rank_math_robots');
function tj360_rank_math_robots($robots) {
    if (tj360_should_noindex()) {
        $robots['index']  = 'noindex';
        $robots['follow'] = 'follow';
    }
    return $robots;
}

// Fallback for non-Rank Math setups: print the robots meta ourselves.
add_action('wp_head', 'tj360_noindex_thin_pages', 1);
function tj360_noindex_thin_pages(): void {
    if (defined('RANK_MATH_VERSION')) {
        return; // handled by the rank_math/frontend/robots filter above
    }
    if (tj360_should_noindex()) {
        echo '<meta name="robots" content="noindex, follow">' . "\n";
    }
}

// ── Drop expired jobs from the Rank Math sitemap ─────────────────────────────
// Belt-and-suspenders: noindexed URLs are normally excluded automatically, but
// make expired job_listings explicit so the sitemap never advertises a dead
// page. Runs at priority 20 so it sees the entry after rankmath-job-fix.php's
// priority-10 customiser; if that already excluded it, leave the decision be.
add_filter('rank_math/sitemap/entry', 'tj360_exclude_expired_from_sitemap', 20, 3);
function tj360_exclude_expired_from_sitemap($url, $type, $object) {
    if (!$url) {
        return $url;
    }
    if ($type === 'post' && isset($object->post_type) && $object->post_type === 'job_listing') {
        $expires = get_post_meta($object->ID, '_job_expires', true);
        if ($expires && strtotime($expires) < time()) {
            return false; // exclude expired job from the sitemap
        }
    }
    return $url;
}

// ── 410 Gone for deleted job URLs (faster de-indexing than a soft 404) ───────

add_action('template_redirect', 'tj360_gone_for_deleted_jobs');
function tj360_gone_for_deleted_jobs(): void {
    // Only act on real 404s. When the cleanup workflow deletes a stale job,
    // WordPress would otherwise serve a generic 404; a 410 tells Google the
    // listing is permanently gone so it drops from the index quickly.
    if (!is_404()) {
        return;
    }
    // Match the job_listing permalink base (e.g. /job/...). Filterable in case
    // the rewrite slug differs.
    $base = apply_filters('tj360_job_url_base', '/job/');
    $path = (string) parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
    if ($base !== '' && strpos($path, $base) === 0) {
        status_header(410);
        nocache_headers();
    }
}

// ── Location schema helper (shared with rankmath-job-fix.php) ────────────────
// Builds the jobLocation / jobLocationType / applicantLocationRequirements part
// of JobPosting from the workplace + country the scraper stored. Falls back to
// inferring them from the free-text location for jobs posted before that meta
// existed. Never emits the invalid "Worldwide" country or marks an on-site job
// TELECOMMUTE. Guarded so whichever plugin loads first owns the definition.

if (!function_exists('tj360_detect_country_iso')) {
    function tj360_detect_country_iso(string $location): string {
        $loc = strtolower($location);
        $map = [
            'IN' => ['india','bengaluru','bangalore','hyderabad','mumbai','pune','chennai','new delhi','delhi','gurugram','gurgaon','noida','kolkata','ahmedabad','kochi'],
            'US' => ['united states','u.s.a','usa','new york','san francisco','seattle','austin','boston','chicago','los angeles','atlanta'],
            'GB' => ['united kingdom','england','scotland','wales','london','manchester'],
            'CA' => ['canada','toronto','vancouver','montreal','ontario'],
            'AU' => ['australia','sydney','melbourne','brisbane'],
            'DE' => ['germany','berlin','munich','frankfurt'],
            'SG' => ['singapore'],
            'AE' => ['united arab emirates','dubai','abu dhabi'],
            'IE' => ['ireland','dublin'],
            'NL' => ['netherlands','amsterdam'],
            'FR' => ['france','paris'],
            'ES' => ['spain','madrid','barcelona'],
            'PL' => ['poland','warsaw'],
            'PH' => ['philippines','manila'],
            'BR' => ['brazil','sao paulo'],
            'JP' => ['japan','tokyo'],
            'NZ' => ['new zealand','auckland'],
        ];
        foreach ($map as $iso => $tokens) {
            foreach ($tokens as $t) {
                if ($t !== '' && strpos($loc, $t) !== false) return $iso;
            }
        }
        return '';
    }
}

if (!function_exists('tj360_build_job_location_schema')) {
    function tj360_build_job_location_schema(int $post_id): array {
        $location = trim((string) get_post_meta($post_id, '_job_location', true));
        $wt       = strtolower(trim((string) get_post_meta($post_id, '_tj_workplace_type', true)));
        $country  = strtoupper(trim((string) get_post_meta($post_id, '_tj_job_country', true)));
        $remote   = (string) get_post_meta($post_id, '_remote_position', true);

        // Infer workplace type for jobs posted before the scraper stored it.
        if ($wt === '') {
            $ll = strtolower($location);
            $remoteish = ($remote === '1')
                || strpos($ll, 'remote') !== false
                || strpos($ll, 'anywhere') !== false
                || strpos($ll, 'work from home') !== false
                || strpos($ll, 'work-from-home') !== false
                || strpos($ll, 'wfh') !== false;
            $wt = $remoteish ? 'remote' : 'onsite';
        }
        if ($country === '') {
            $country = tj360_detect_country_iso($location);
        }

        // Drop bare "remote/anywhere/global" so the locality isn't meaningless.
        $locality = $location;
        if (preg_match('/^\s*(remote|anywhere|global|worldwide|remote\s*\/\s*global)\s*$/i', $location)) {
            $locality = '';
        }

        $out     = [];
        $address = ['@type' => 'PostalAddress'];
        if ($locality !== '') $address['addressLocality'] = $locality;
        if ($country !== '')  $address['addressCountry']  = $country;
        if (count($address) > 1) {
            $out['jobLocation'] = ['@type' => 'Place', 'address' => $address];
        }
        if ($wt === 'remote') {
            $out['jobLocationType'] = 'TELECOMMUTE';
            if ($country !== '') {
                $out['applicantLocationRequirements'] = ['@type' => 'Country', 'name' => $country];
            }
        }
        return $out;
    }
}

// ── JobPosting Schema ────────────────────────────────────────────────────────

add_action('wp_head', 'tj360_job_schema');
function tj360_job_schema(): void {
    if (defined('RANK_MATH_VERSION')) return;
    if (!is_singular('job_listing')) return;
    // Don't advertise expired listings in structured data (Google can issue a
    // manual action for JobPosting markup on jobs that are no longer open).
    if (tj360_should_noindex()) return;

    global $post;

    $title       = get_the_title($post);
    $company     = get_post_meta($post->ID, '_company_name', true) ?: 'Company';
    $location    = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
    $apply_url   = get_post_meta($post->ID, '_application', true) ?: get_permalink($post);
    $date_posted   = get_the_date('c', $post);
    $date_modified = get_the_modified_date('c', $post) ?: $date_posted;
    $expires     = get_post_meta($post->ID, '_job_expires', true);
    $salary_meta = get_post_meta($post->ID, '_job_salary', true);
    $job_type    = get_post_meta($post->ID, '_job_type', true);

    // Full description — not truncated so Google can assess content quality
    $description = wp_strip_all_tags(get_the_content(null, false, $post));
    if (strlen($description) > 5000) {
        $description = substr($description, 0, 4997) . '...';
    }

    // Employment type mapping
    $employment_type_map = [
        'full-time'  => 'FULL_TIME',
        'full_time'  => 'FULL_TIME',
        'fulltime'   => 'FULL_TIME',
        'part-time'  => 'PART_TIME',
        'part_time'  => 'PART_TIME',
        'parttime'   => 'PART_TIME',
        'contract'   => 'CONTRACTOR',
        'contractor' => 'CONTRACTOR',
        'freelance'  => 'CONTRACTOR',
        'internship' => 'INTERN',
        'intern'     => 'INTERN',
        'temporary'  => 'TEMPORARY',
        'temp'       => 'TEMPORARY',
        'volunteer'  => 'VOLUNTEER',
    ];
    $emp_type = 'FULL_TIME';
    if ($job_type) {
        $emp_type = $employment_type_map[strtolower(trim($job_type))] ?? 'FULL_TIME';
    }
    // Also detect from title / description
    $lower_title = strtolower($title);
    if (strpos($lower_title, 'contract') !== false || strpos($lower_title, 'freelance') !== false) {
        $emp_type = 'CONTRACTOR';
    } elseif (strpos($lower_title, 'intern') !== false) {
        $emp_type = 'INTERN';
    } elseif (strpos($lower_title, 'part-time') !== false || strpos($lower_title, 'part time') !== false) {
        $emp_type = 'PART_TIME';
    }

    // Valid through: use stored expiry or 90 days from posted
    $valid_through = $expires
        ? date('c', strtotime($expires))
        : date('c', strtotime($date_posted . ' +90 days'));

    $company_logo = get_the_post_thumbnail_url($post, 'large')
        ?: get_site_url() . '/wp-content/uploads/techjobs360-logo.png';

    $schema = [
        '@context'       => 'https://schema.org/',
        '@type'          => 'JobPosting',
        'title'          => $title,
        'description'    => $description,
        'datePosted'     => $date_posted,
        'dateModified'   => $date_modified,
        'validThrough'   => $valid_through,
        'employmentType' => $emp_type,
        'identifier'     => [
            '@type' => 'PropertyValue',
            'name'  => $company,
            'value' => 'tj360-' . $post->ID,
        ],
        'hiringOrganization' => [
            '@type'  => 'Organization',
            'name'   => $company,
            'sameAs' => get_site_url(),
            'logo'   => $company_logo,
        ],
        'url'             => get_permalink($post),
        'directApply'     => true,
        'applicationContact' => [
            '@type' => 'ContactPoint',
            'url'   => $apply_url,
        ],
    ];

    // Accurate location / remote semantics — replaces the old hardcoded
    // TELECOMMUTE + "Worldwide" that mislabeled every on-site job.
    $schema = array_merge($schema, tj360_build_job_location_schema($post->ID));

    // Salary — add only when we have data (avoids rich-result warnings)
    if ($salary_meta) {
        $schema['baseSalary'] = [
            '@type'  => 'MonetaryAmount',
            'currency' => 'USD',
            'value'    => [
                '@type'    => 'QuantitativeValue',
                'value'    => $salary_meta,
                'unitText' => 'YEAR',
            ],
        ];
    } else {
        // Try to extract salary range from description
        if (preg_match('/\$(\d[\d,]+)\s*[-–]\s*\$(\d[\d,]+)/i', $description, $m)) {
            $schema['baseSalary'] = [
                '@type'    => 'MonetaryAmount',
                'currency' => 'USD',
                'value'    => [
                    '@type'    => 'QuantitativeValue',
                    'minValue' => (int) str_replace(',', '', $m[1]),
                    'maxValue' => (int) str_replace(',', '', $m[2]),
                    'unitText' => 'YEAR',
                ],
            ];
        }
    }

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
    echo '</script>' . "\n";
}

// ── WebSite Schema (Sitelinks Search Box) ───────────────────────────────────

add_action('wp_head', 'tj360_website_schema');
function tj360_website_schema(): void {
    if (!(is_home() || is_front_page() || is_post_type_archive('job_listing'))) return;

    $site_url  = get_site_url();
    $site_name = get_bloginfo('name');

    $schema = [
        '@context'        => 'https://schema.org',
        '@type'           => 'WebSite',
        'name'            => $site_name,
        'url'             => $site_url,
        'description'     => 'Remote tech jobs updated daily — software engineering, data science, DevOps, and QA roles worldwide.',
        'potentialAction' => [
            '@type'       => 'SearchAction',
            'target'      => [
                '@type'       => 'EntryPoint',
                'urlTemplate' => $site_url . '/?s={search_term_string}',
            ],
            'query-input' => 'required name=search_term_string',
        ],
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}

// ── Organisation Schema ──────────────────────────────────────────────────────

add_action('wp_head', 'tj360_organisation_schema');
function tj360_organisation_schema(): void {
    if (!(is_home() || is_front_page() || is_post_type_archive('job_listing'))) return;

    $site_url = get_site_url();
    $schema   = [
        '@context' => 'https://schema.org',
        '@type'    => 'Organization',
        'name'     => 'TechJobs360',
        'url'      => $site_url,
        'logo'     => $site_url . '/wp-content/uploads/techjobs360-logo.png',
        'sameAs'   => [],
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}

// ── BreadcrumbList Schema ────────────────────────────────────────────────────

add_action('wp_head', 'tj360_breadcrumb_schema', 5);
function tj360_breadcrumb_schema(): void {
    if (defined('RANK_MATH_VERSION')) return;
    if (!is_singular('job_listing')) return;

    global $post;

    $schema = [
        '@context'        => 'https://schema.org',
        '@type'           => 'BreadcrumbList',
        'itemListElement' => [
            [
                '@type'    => 'ListItem',
                'position' => 1,
                'name'     => 'Home',
                'item'     => get_site_url(),
            ],
            [
                '@type'    => 'ListItem',
                'position' => 2,
                'name'     => 'Jobs',
                'item'     => get_post_type_archive_link('job_listing') ?: get_site_url() . '/jobs',
            ],
            [
                '@type'    => 'ListItem',
                'position' => 3,
                'name'     => get_the_title($post),
                'item'     => get_permalink($post),
            ],
        ],
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}

// ── FAQPage Schema ───────────────────────────────────────────────────────────

add_action('wp_head', 'tj360_faq_schema', 6);
function tj360_faq_schema(): void {
    if (!(is_home() || is_front_page() || is_post_type_archive('job_listing'))) return;

    $schema = [
        '@context'   => 'https://schema.org',
        '@type'      => 'FAQPage',
        'mainEntity' => [
            [
                '@type'          => 'Question',
                'name'           => 'How often are jobs updated?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text'  => 'Jobs are updated automatically 4 times daily (every 6 hours) from multiple global sources including Remotive, RemoteOK, Jobicy, and more.',
                ],
            ],
            [
                '@type'          => 'Question',
                'name'           => 'Are these jobs truly remote?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text'  => 'Yes! All jobs on TechJobs360 are remote positions allowing you to work from anywhere in the world.',
                ],
            ],
            [
                '@type'          => 'Question',
                'name'           => 'How do I apply for jobs?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text'  => 'Click on any job listing to view full details and click the Apply button to be redirected to the company\'s application page.',
                ],
            ],
            [
                '@type'          => 'Question',
                'name'           => 'Is TechJobs360 free to use?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text'  => 'Yes! TechJobs360 is completely free for job seekers. Browse and apply to unlimited jobs at no cost.',
                ],
            ],
            [
                '@type'          => 'Question',
                'name'           => 'What types of tech jobs are available?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text'  => 'TechJobs360 lists software engineering, data science, DevOps, QA, product management, design, and many other tech roles from companies worldwide.',
                ],
            ],
        ],
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}

// ── Meta Description ─────────────────────────────────────────────────────────

add_action('wp_head', 'tj360_meta_description', 1);
function tj360_meta_description(): void {
    if (defined('RANK_MATH_VERSION')) return;
    global $post;

    if (is_singular('job_listing')) {
        $title    = get_the_title($post);
        $company  = get_post_meta($post->ID, '_company_name', true) ?: 'a leading company';
        $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
        $description = sprintf(
            'Apply for %s at %s. %s position. Work remotely from anywhere. Find more tech jobs at TechJobs360.',
            esc_attr($title),
            esc_attr($company),
            esc_attr($location)
        );
        echo '<meta name="description" content="' . esc_attr($description) . '">' . "\n";

    } elseif (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        $job_count   = wp_count_posts('job_listing')->publish;
        $description = sprintf(
            'Find %d+ remote tech jobs updated daily. Software engineering, data science, DevOps, and QA roles from global companies. Work from anywhere, apply today.',
            $job_count
        );
        echo '<meta name="description" content="' . esc_attr($description) . '">' . "\n";

    } elseif (is_search()) {
        // Search pages get noindex — no need for a quality description
        echo '<meta name="description" content="Search results for remote tech jobs on TechJobs360.">' . "\n";
    }
}

// ── Canonical URLs ───────────────────────────────────────────────────────────

add_action('wp_head', 'tj360_canonical', 3);
function tj360_canonical(): void {
    if (defined('RANK_MATH_VERSION')) return;

    if (is_singular('job_listing')) {
        echo '<link rel="canonical" href="' . esc_url(get_permalink()) . '">' . "\n";
    } elseif (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        $page = max(1, get_query_var('paged'));
        $url  = $page > 1
            ? get_pagenum_link($page)
            : get_site_url() . '/';
        echo '<link rel="canonical" href="' . esc_url($url) . '">' . "\n";

        if ($page > 1) {
            echo '<link rel="prev" href="' . esc_url(get_pagenum_link($page - 1)) . '">' . "\n";
        }
        $next = get_pagenum_link($page + 1);
        // Only output rel=next if the next page has content
        global $wp_query;
        if ($page < $wp_query->max_num_pages) {
            echo '<link rel="next" href="' . esc_url($next) . '">' . "\n";
        }
    }
}

// ── Page Titles ──────────────────────────────────────────────────────────────

add_filter('document_title_parts', 'tj360_title_parts');
function tj360_title_parts(array $parts): array {
    if (defined('RANK_MATH_VERSION')) return $parts;
    if (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        $job_count      = wp_count_posts('job_listing')->publish;
        $parts['title'] = sprintf('Remote Tech Jobs (%d+)', $job_count);
    }
    return $parts;
}

// ── Open Graph + Twitter Card ────────────────────────────────────────────────

add_action('wp_head', 'tj360_og_tags', 2);
function tj360_og_tags(): void {
    if (defined('RANK_MATH_VERSION')) return;
    global $post;

    $site_name = get_bloginfo('name');
    $site_url  = get_site_url();

    if (is_singular('job_listing')) {
        $title    = get_the_title($post);
        $company  = get_post_meta($post->ID, '_company_name', true) ?: 'Company';
        $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
        $og_title = sprintf('%s at %s - %s', $title, $company, $location);
        $desc     = wp_strip_all_tags(wp_trim_words(get_the_excerpt() ?: get_the_content(), 25));
        $url      = get_permalink($post);
        $image    = tj360_og_image_url($post->ID);
    } else {
        $job_count = wp_count_posts('job_listing')->publish;
        $og_title  = sprintf('%s - %d+ Remote Tech Jobs Worldwide', $site_name, $job_count);
        $desc      = sprintf('Discover %d+ remote tech jobs updated daily. Software engineering, data science, DevOps roles from global companies.', $job_count);
        $url       = $site_url;
        $image     = $site_url . '/wp-content/uploads/techjobs360-og-default.jpg';
    }

    echo '<meta property="og:title" content="' . esc_attr($og_title) . '">' . "\n";
    echo '<meta property="og:description" content="' . esc_attr($desc) . '">' . "\n";
    echo '<meta property="og:url" content="' . esc_url($url) . '">' . "\n";
    echo '<meta property="og:type" content="website">' . "\n";
    echo '<meta property="og:image" content="' . esc_url($image) . '">' . "\n";
    echo '<meta property="og:site_name" content="' . esc_attr($site_name) . '">' . "\n";
    echo '<meta name="twitter:card" content="summary_large_image">' . "\n";
    echo '<meta name="twitter:title" content="' . esc_attr($og_title) . '">' . "\n";
    echo '<meta name="twitter:description" content="' . esc_attr($desc) . '">' . "\n";
    echo '<meta name="twitter:image" content="' . esc_url($image) . '">' . "\n";
}

// ── Dynamic OG Image ─────────────────────────────────────────────────────────

add_action('init', 'tj360_register_og_rewrite');
function tj360_register_og_rewrite(): void {
    add_rewrite_rule('^tj360-og/([0-9]+)\.png$', 'index.php?tj360_og_post=$matches[1]', 'top');
}

add_filter('query_vars', function (array $vars): array {
    $vars[] = 'tj360_og_post';
    return $vars;
});

register_activation_hook(__FILE__, function (): void {
    tj360_register_og_rewrite();
    flush_rewrite_rules();
});

add_action('init', function (): void {
    if (get_option('tj360_og_rewrite_flushed') !== '2') {
        flush_rewrite_rules(false);
        update_option('tj360_og_rewrite_flushed', '2');
    }
}, 99);

add_action('template_redirect', 'tj360_serve_og_image');
function tj360_serve_og_image(): void {
    $post_id = absint(get_query_var('tj360_og_post'));
    if (!$post_id || !extension_loaded('gd')) return;

    $post     = get_post($post_id);
    $title    = $post ? get_the_title($post) : 'Tech Job';
    $company  = $post ? (get_post_meta($post_id, '_company_name', true) ?: '') : '';
    $location = $post ? (get_post_meta($post_id, '_job_location', true) ?: 'Remote') : 'Remote';

    $W = 1200; $H = 630;
    $img = imagecreatetruecolor($W, $H);

    $c_navy  = imagecolorallocate($img,  15,  23,  42);
    $c_blue  = imagecolorallocate($img,  10, 102, 194);
    $c_card  = imagecolorallocate($img,  30,  41,  59);
    $c_white = imagecolorallocate($img, 255, 255, 255);
    $c_muted = imagecolorallocate($img, 148, 163, 184);
    $c_green = imagecolorallocate($img,  34, 197,  94);

    imagefilledrectangle($img, 0,  0,  $W,      $H,      $c_navy);
    imagefilledrectangle($img, 48, 48, $W - 48, $H - 48, $c_card);
    imagefilledrectangle($img, 48, 48, $W - 48, 60, $c_blue);

    imagestring($img, 5, 80, 82,  'TECHJOBS360',                          $c_blue);
    imagestring($img, 3, 80, 112, 'Global Remote & International Tech Jobs', $c_muted);
    imagefilledrectangle($img, 80, 146, $W - 80, 148, $c_blue);

    $words = explode(' ', $title);
    $lines = []; $cur = '';
    foreach ($words as $w) {
        $test = $cur === '' ? $w : "$cur $w";
        if (strlen($test) > 44 && $cur !== '') { $lines[] = $cur; $cur = $w; }
        else { $cur = $test; }
    }
    if ($cur !== '') $lines[] = $cur;

    $y = 178;
    foreach (array_slice($lines, 0, 3) as $line) {
        imagestring($img, 5, 80, $y, $line, $c_white);
        $y += 32;
    }

    $meta = trim(($company ? "$company  ·  " : '') . $location);
    imagestring($img, 4, 80, $y + 18, $meta, $c_muted);

    imagefilledrectangle($img, 80, $H - 128, 236, $H - 98, $c_green);
    imagestring($img, 4, 92,  $H - 120, 'NOW HIRING',              $c_navy);
    imagestring($img, 3, 250, $H - 120, 'Apply at techjobs360.com', $c_muted);

    for ($i = 0; $i < 5; $i++) {
        imagefilledellipse($img, $W - 90 - ($i * 28), $H - 110, 14, 14, $c_blue);
    }

    header('Content-Type: image/png');
    header('Cache-Control: public, max-age=604800');
    imagepng($img, null, 6);
    imagedestroy($img);
    exit;
}

function tj360_og_image_url(int $post_id): string {
    $thumb = get_the_post_thumbnail_url($post_id, 'large');
    if ($thumb) return $thumb;
    if (extension_loaded('gd')) return get_site_url() . '/tj360-og/' . $post_id . '.png';
    return get_site_url() . '/wp-content/uploads/techjobs360-og-default.jpg';
}

// ── Misc ─────────────────────────────────────────────────────────────────────

remove_action('wp_head', 'wp_generator');

add_action('wp_head', 'tj360_preconnect', 1);
function tj360_preconnect(): void {
    echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
}

// ── Speed Fix: Override WP Job Manager nocache for guests ─────────────────────
// WP Job Manager calls nocache_headers() on pages with [jobs] shortcode,
// preventing LiteSpeed Cache from caching the homepage. This fix tells
// LiteSpeed to cache these pages for non-logged-in visitors anyway.

add_action('template_redirect', 'tj360_force_cache_for_guests', 999);
function tj360_force_cache_for_guests(): void {
    if (is_user_logged_in() || is_admin() || (defined('DOING_AJAX') && DOING_AJAX)) {
        return;
    }

    // LiteSpeed Cache v5+ PHP API — force public cache, override nocache_headers()
    if (class_exists('\LiteSpeed\Core')) {
        do_action('litespeed_control_set_cache', true);
        do_action('litespeed_control_set_ttl', 3600);
        return;
    }

    // Fallback: override the no-cache headers WP Job Manager injected
    // so the browser/CDN can cache the page for 1 hour
    if (!headers_sent()) {
        header_remove('Pragma');
        header('Cache-Control: public, max-age=3600, s-maxage=3600', true);
        header('Expires: ' . gmdate('D, d M Y H:i:s', time() + 3600) . ' GMT', true);
    }
}
