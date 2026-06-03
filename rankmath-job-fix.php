<?php
/**
 * Plugin Name: TechJobs360 Rank Math Job Listings Fix
 * Description: Fixes critical issues with job listings for Rank Math SEO and Google Search
 * Version: 1.1.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

/**
 * CRITICAL FIX #1: Add JobPosting Schema to Rank Math
 *
 * Schema rules enforced here (corrected vs. v1.0.0):
 *   • addressCountry uses a real ISO-3166 code (not "Worldwide" — which Google rejects)
 *   • employmentType is a SINGLE value, not the kitchen-sink array
 *   • jobLocationType: TELECOMMUTE only when the role is actually remote
 *   • directApply: false (we redirect to the external employer, not host the form)
 *   • Salary currency derived from the location, not hardcoded USD
 *   • Description sent at full length so Google can rank on content
 */
add_filter('rank_math/json_ld', 'techjobs360_add_job_posting_schema', 99, 2);
function techjobs360_add_job_posting_schema($data, $jsonld) {
    if (!is_singular('job_listing')) {
        return $data;
    }

    global $post;

    // Helpers are defined in techjobs360-seo-enhancer.php; if that plugin is
    // not active we inline the bare minimum so this plugin still runs alone.
    if (!function_exists('tj360_decode_entities')) {
        require_once __DIR__ . '/techjobs360-seo-enhancer-helpers.php';
    }

    $title       = function_exists('tj360_decode_entities')
        ? tj360_decode_entities(get_the_title($post))
        : get_the_title($post);
    $company     = function_exists('tj360_decode_entities')
        ? tj360_decode_entities(get_post_meta($post->ID, '_company_name', true) ?: 'Company')
        : (get_post_meta($post->ID, '_company_name', true) ?: 'Company');
    $location    = function_exists('tj360_decode_entities')
        ? tj360_decode_entities(get_post_meta($post->ID, '_job_location', true) ?: 'Remote')
        : (get_post_meta($post->ID, '_job_location', true) ?: 'Remote');
    $apply_url   = get_post_meta($post->ID, '_application', true) ?: get_permalink($post);
    $date_posted = get_the_date('c', $post);
    $valid_through = get_post_meta($post->ID, '_job_expires', true);
    $salary_meta = get_post_meta($post->ID, '_job_salary', true);
    $job_type    = get_post_meta($post->ID, '_job_type', true);

    // Full description (Google ranks on content quality — don't truncate to 200)
    $description = wp_strip_all_tags(get_the_content());
    if (strlen($description) > 5000) {
        $description = substr($description, 0, 4997) . '...';
    }

    if (empty($valid_through)) {
        $valid_through = date('c', strtotime($date_posted . ' +90 days'));
    } else {
        $valid_through = date('c', strtotime($valid_through));
    }

    $company_logo = get_the_post_thumbnail_url($post, 'large');
    if (!$company_logo) {
        $company_logo = get_site_url() . '/wp-content/uploads/default-company-logo.png';
    }

    $emp_type  = function_exists('tj360_detect_employment_type')
        ? tj360_detect_employment_type($title, $description, (string) $job_type)
        : 'FULL_TIME';
    $is_remote = function_exists('tj360_is_remote_job')
        ? tj360_is_remote_job($title, $description, $location)
        : (stripos($location, 'remote') !== false);
    [$city, $iso] = function_exists('tj360_parse_location')
        ? tj360_parse_location($location)
        : [$location, ''];
    $currency = function_exists('tj360_detect_currency')
        ? tj360_detect_currency($description, $iso)
        : 'USD';

    $job_posting = [
        '@type'          => 'JobPosting',
        '@id'            => get_permalink($post) . '#jobposting',
        'title'          => $title,
        'description'    => $description,
        'datePosted'     => $date_posted,
        'validThrough'   => $valid_through,
        'employmentType' => $emp_type,
        'hiringOrganization' => [
            '@type'  => 'Organization',
            'name'   => $company,
            'sameAs' => get_site_url(),
            'logo'   => $company_logo,
        ],
        'url'         => get_permalink($post),
        'directApply' => false,
    ];

    if ($iso !== '') {
        $address = [
            '@type'           => 'PostalAddress',
            'addressCountry'  => $iso,
        ];
        if ($city !== '') {
            $address['addressLocality'] = $city;
        }
        $job_posting['jobLocation'] = [
            '@type'   => 'Place',
            'address' => $address,
        ];
    }

    if ($is_remote) {
        $job_posting['jobLocationType'] = 'TELECOMMUTE';
        $job_posting['applicantLocationRequirements'] = [
            '@type' => 'Country',
            'name'  => $iso ?: 'Anywhere',
        ];
    }

    // Salary
    if ($salary_meta) {
        if (preg_match('/(\d[\d,]*)\s*[-–]\s*(\d[\d,]*)/', $salary_meta, $m)) {
            $job_posting['baseSalary'] = [
                '@type'    => 'MonetaryAmount',
                'currency' => $currency,
                'value'    => [
                    '@type'    => 'QuantitativeValue',
                    'minValue' => (int) str_replace(',', '', $m[1]),
                    'maxValue' => (int) str_replace(',', '', $m[2]),
                    'unitText' => 'YEAR',
                ],
            ];
        }
    } elseif (preg_match('/[\$£€](\d[\d,]+)\s*[-–]\s*[\$£€]?(\d[\d,]+)/', $description, $m)) {
        $job_posting['baseSalary'] = [
            '@type'    => 'MonetaryAmount',
            'currency' => $currency,
            'value'    => [
                '@type'    => 'QuantitativeValue',
                'minValue' => (int) str_replace(',', '', $m[1]),
                'maxValue' => (int) str_replace(',', '', $m[2]),
                'unitText' => 'YEAR',
            ],
        ];
    }

    $data['JobPosting'] = $job_posting;

    return $data;
}


/**
 * CRITICAL FIX #2: Server-Side Rendering for Google Bot
 */
add_action('wp_footer', 'techjobs360_render_jobs_for_crawlers');
function techjobs360_render_jobs_for_crawlers() {
    // Only on job listing pages
    if (!is_post_type_archive('job_listing') && !is_home()) {
        return;
    }

    // Check if request is from a bot
    $user_agent = isset($_SERVER['HTTP_USER_AGENT']) ? $_SERVER['HTTP_USER_AGENT'] : '';
    $is_bot = (
        strpos($user_agent, 'Googlebot') !== false ||
        strpos($user_agent, 'Google') !== false ||
        strpos($user_agent, 'bingbot') !== false ||
        strpos($user_agent, 'Yahoo') !== false ||
        strpos($user_agent, 'Baiduspider') !== false
    );

    if (!$is_bot) {
        return; // Not a bot, let JavaScript handle it
    }

    // Get published jobs
    $jobs = get_posts([
        'post_type' => 'job_listing',
        'post_status' => 'publish',
        'posts_per_page' => 100,
        'orderby' => 'date',
        'order' => 'DESC'
    ]);

    if (empty($jobs)) {
        return;
    }

    // Output jobs as plain HTML for crawlers
    echo '<noscript id="jobs-for-crawlers">';
    echo '<div class="job-listings-crawler" style="display:none;">';

    foreach ($jobs as $job) {
        $company = get_post_meta($job->ID, '_company_name', true);
        $location = get_post_meta($job->ID, '_job_location', true);
        $apply_url = get_post_meta($job->ID, '_application', true);
        $logo = get_the_post_thumbnail_url($job->ID, 'thumbnail');

        echo '<article class="job_listing" itemscope itemtype="https://schema.org/JobPosting">';

        if ($logo) {
            echo '<div class="company_logo">';
            echo '<img src="' . esc_url($logo) . '" alt="' . esc_attr($company) . '" itemprop="image">';
            echo '</div>';
        }

        echo '<div class="job_listing_content">';
        echo '<h3 itemprop="title"><a href="' . get_permalink($job) . '">' . get_the_title($job) . '</a></h3>';

        if ($company) {
            echo '<div class="company" itemprop="hiringOrganization" itemscope itemtype="https://schema.org/Organization">';
            echo '<span itemprop="name">' . esc_html($company) . '</span>';
            echo '</div>';
        }

        if ($location) {
            echo '<div class="location" itemprop="jobLocation" itemscope itemtype="https://schema.org/Place">';
            echo '<span itemprop="address">' . esc_html($location) . '</span>';
            echo '</div>';
        }

        echo '<meta itemprop="datePosted" content="' . get_the_date('c', $job) . '">';

        if ($apply_url) {
            echo '<div class="job_apply">';
            echo '<a href="' . esc_url($apply_url) . '" class="application_button" target="_blank" rel="nofollow">Apply Now</a>';
            echo '</div>';
        }

        echo '</div>'; // job_listing_content
        echo '</article>';
    }

    echo '</div>';
    echo '</noscript>';
}


/**
 * CRITICAL FIX #3: Force Sitemap Regeneration on Job Publish
 */
add_action('publish_job_listing', 'techjobs360_regenerate_sitemap', 10, 1);
add_action('trash_job_listing', 'techjobs360_regenerate_sitemap', 10, 1);
function techjobs360_regenerate_sitemap($post_id) {
    // Rank Math sitemap regeneration
    if (function_exists('rank_math_regenerate_sitemap')) {
        rank_math_regenerate_sitemap();
    }

    // Alternative: Clear Rank Math sitemap cache (method differs by RM version)
    if (class_exists('RankMath\Sitemap\Cache')) {
        if (method_exists('RankMath\Sitemap\Cache', 'invalidate')) {
            \RankMath\Sitemap\Cache::invalidate();
        } elseif (method_exists('RankMath\Sitemap\Cache', 'clear')) {
            \RankMath\Sitemap\Cache::clear();
        }
    }
}


/**
 * CRITICAL FIX #4: Ensure Jobs Show in Rank Math Sitemap
 */
add_filter('rank_math/sitemap/entry', 'techjobs360_customize_sitemap_entry', 10, 3);
function techjobs360_customize_sitemap_entry($url, $type, $object) {
    if ($type === 'post' && isset($object->post_type) && $object->post_type === 'job_listing') {
        // Force high priority for jobs
        $url['priority'] = 0.8;
        $url['changefreq'] = 'daily';

        // Add featured image if available
        if (has_post_thumbnail($object->ID)) {
            $url['images'] = [[
                'src' => get_the_post_thumbnail_url($object->ID, 'large'),
                'title' => get_the_title($object->ID),
                'alt' => get_post_meta($object->ID, '_company_name', true)
            ]];
        }
    }

    return $url;
}


/**
 * CRITICAL FIX #5: Custom Meta Description for Job Listings
 */
add_filter('rank_math/frontend/description', 'techjobs360_job_meta_description', 10, 1);
function techjobs360_job_meta_description($description) {
    if (!is_singular('job_listing')) {
        return $description;
    }

    global $post;

    $decode = function ($s) {
        return function_exists('tj360_decode_entities') ? tj360_decode_entities($s) : $s;
    };

    $title    = $decode(get_the_title($post));
    $company  = $decode(get_post_meta($post->ID, '_company_name', true) ?: 'a leading company');
    $location = $decode(get_post_meta($post->ID, '_job_location', true) ?: 'Remote');

    return sprintf(
        'Apply for %s at %s. %s. Find more tech jobs at TechJobs360.',
        $title,
        $company,
        $location
    );
}


/**
 * CRITICAL FIX #6: Custom Title for Job Listings
 */
add_filter('rank_math/frontend/title', 'techjobs360_job_title', 10, 1);
function techjobs360_job_title($title) {
    if (!is_singular('job_listing')) {
        return $title;
    }

    global $post;

    $decode = function ($s) {
        return function_exists('tj360_decode_entities') ? tj360_decode_entities($s) : $s;
    };

    $job_title = $decode(get_the_title($post));
    $company   = $decode(get_post_meta($post->ID, '_company_name', true));
    $location  = $decode(get_post_meta($post->ID, '_job_location', true));

    if ($company && $location) {
        return sprintf('%s at %s | %s | TechJobs360', $job_title, $company, $location);
    } elseif ($company) {
        return sprintf('%s at %s | TechJobs360', $job_title, $company);
    }

    return sprintf('%s | TechJobs360', $job_title);
}


/**
 * CRITICAL FIX #7: Open Graph Tags for Job Listings
 */
add_filter('rank_math/opengraph/facebook/og_title', 'techjobs360_og_title', 10, 1);
function techjobs360_og_title($title) {
    if (!is_singular('job_listing')) {
        return $title;
    }

    global $post;

    $job_title = get_the_title($post);
    $company = get_post_meta($post->ID, '_company_name', true);

    if ($company) {
        return sprintf('%s at %s - Remote Work', $job_title, $company);
    }

    return $job_title;
}

add_filter('rank_math/opengraph/facebook/og_image', 'techjobs360_og_image', 10, 1);
function techjobs360_og_image($image) {
    if (!is_singular('job_listing')) {
        return $image;
    }

    $post_id = get_the_ID();

    // 1. Use company logo thumbnail if the scraper set one
    $logo = get_the_post_thumbnail_url($post_id, 'large');
    if ($logo) return $logo;

    // 2. Use the dynamic branded OG image generated by the SEO enhancer
    if (extension_loaded('gd')) {
        return get_site_url() . '/tj360-og/' . $post_id . '.png';
    }

    // 3. Fall back to whatever Rank Math had
    return $image;
}


/**
 * CRITICAL FIX #8: Add Breadcrumbs for Job Listings
 */
add_filter('rank_math/frontend/breadcrumb/items', 'techjobs360_breadcrumb_items', 10, 1);
function techjobs360_breadcrumb_items($crumbs) {
    if (!is_singular('job_listing')) {
        return $crumbs;
    }

    global $post;

    // Add "Jobs" before current job
    $jobs_page = [
        [
            'url' => home_url('/jobs/'),
            'text' => 'Jobs'
        ]
    ];

    // Insert before last item (current job)
    array_splice($crumbs, -1, 0, $jobs_page);

    return $crumbs;
}


/**
 * FIX #9: Canonical URL for Job Listings
 */
add_filter('rank_math/frontend/canonical', 'techjobs360_canonical_url', 10, 1);
function techjobs360_canonical_url($canonical) {
    if (is_singular('job_listing')) {
        return get_permalink();
    }
    return $canonical;
}


/**
 * FIX #10: Disable Auto-Paragraphs in Job Content (Better for Schema)
 */
add_filter('the_content', 'techjobs360_clean_job_content', 9);
function techjobs360_clean_job_content($content) {
    if (!is_singular('job_listing')) {
        return $content;
    }

    // Remove excess whitespace
    $content = trim($content);

    return $content;
}


/**
 * PERFORMANCE FIX: Lazy Load Job Images
 */
add_filter('wp_get_attachment_image_attributes', 'techjobs360_lazy_load_images', 10, 3);
function techjobs360_lazy_load_images($attr, $attachment, $size) {
    // Only for job listing thumbnails
    if (is_post_type_archive('job_listing') || is_singular('job_listing')) {
        $attr['loading'] = 'lazy';
    }

    return $attr;
}


/**
 * DIAGNOSTIC: Log Schema Output (For Debugging)
 */
if (defined('WP_DEBUG') && WP_DEBUG) {
    add_action('wp_footer', 'techjobs360_debug_schema');
    function techjobs360_debug_schema() {
        if (!is_singular('job_listing')) {
            return;
        }

        echo '<!-- TechJobs360 Debug: JobPosting Schema Active -->';
    }
}
