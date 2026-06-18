<?php
/**
 * Plugin Name: TechJobs360 Rank Math Job Listings Fix
 * Description: Fixes critical issues with job listings for Rank Math SEO and Google Search
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ── Location schema helper (shared with techjobs360-seo-enhancer.php) ────────
// Guarded so whichever of the two plugins loads first owns the definition.
// Builds jobLocation / jobLocationType / applicantLocationRequirements from the
// workplace + country the scraper stored, inferring them from the free-text
// location for older jobs. Never emits "Worldwide" as a country or marks an
// on-site job TELECOMMUTE.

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

/**
 * CRITICAL FIX #1: Add JobPosting Schema to Rank Math
 */
add_filter('rank_math/json_ld', 'techjobs360_add_job_posting_schema', 99, 2);
function techjobs360_add_job_posting_schema($data, $jsonld) {
    if (!is_singular('job_listing')) {
        return $data;
    }

    global $post;

    $title = get_the_title($post);
    $company = get_post_meta($post->ID, '_company_name', true) ?: 'Company';
    $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
    $apply_url = get_post_meta($post->ID, '_application', true) ?: get_permalink($post);
    $description = wp_strip_all_tags(get_the_content());
    $date_posted = get_the_date('c', $post);
    $valid_through = get_post_meta($post->ID, '_job_expires', true);

    // Don't emit JobPosting structured data for expired listings — markup on
    // jobs that are no longer open is a Google manual-action risk.
    if ($valid_through && strtotime($valid_through) < time()) {
        return $data;
    }

    // Single best-fit employment type from the stored job type (Google expects
    // one value, not an array of every possibility).
    $job_type = get_post_meta($post->ID, '_job_type', true);
    $emp_map = [
        'full-time' => 'FULL_TIME', 'full_time' => 'FULL_TIME', 'fulltime' => 'FULL_TIME',
        'part-time' => 'PART_TIME', 'part_time' => 'PART_TIME', 'parttime' => 'PART_TIME',
        'contract'  => 'CONTRACTOR', 'contractor' => 'CONTRACTOR', 'freelance' => 'CONTRACTOR',
        'internship' => 'INTERN', 'intern' => 'INTERN',
        'temporary' => 'TEMPORARY', 'temp' => 'TEMPORARY',
    ];
    $emp_type = 'FULL_TIME';
    if ($job_type) {
        $emp_type = $emp_map[strtolower(trim($job_type))] ?? 'FULL_TIME';
    }

    // Truncate description
    if (strlen($description) > 200) {
        $description = substr($description, 0, 197) . '...';
    }

    // Default valid through to 90 days
    if (empty($valid_through)) {
        $valid_through = date('c', strtotime($date_posted . ' +90 days'));
    } else {
        $valid_through = date('c', strtotime($valid_through));
    }

    // Get company logo
    $company_logo = get_the_post_thumbnail_url($post, 'large');
    if (!$company_logo) {
        $company_logo = get_site_url() . '/wp-content/uploads/default-company-logo.png';
    }

    // Add JobPosting schema
    $data['JobPosting'] = [
        '@type' => 'JobPosting',
        '@id' => get_permalink($post) . '#jobposting',
        'title' => $title,
        'description' => $description,
        'datePosted' => $date_posted,
        'validThrough' => $valid_through,
        'employmentType' => $emp_type,
        'hiringOrganization' => [
            '@type' => 'Organization',
            'name' => $company,
            'sameAs' => get_site_url(),
            'logo' => $company_logo
        ],
        'url' => get_permalink($post),
        'directApply' => true,
        'applicationContact' => [
            '@type' => 'ContactPoint',
            'url' => $apply_url
        ]
    ];

    // Accurate location / remote semantics — replaces the old hardcoded
    // TELECOMMUTE + "Worldwide" that mislabeled every on-site job (Google
    // structured-data manual-action risk).
    $data['JobPosting'] = array_merge($data['JobPosting'], tj360_build_job_location_schema($post->ID));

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

    // Alternative: Clear Rank Math sitemap cache
    if (class_exists('RankMath\Sitemap\Cache')) {
        \RankMath\Sitemap\Cache::invalidate();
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

    $title = get_the_title($post);
    $company = get_post_meta($post->ID, '_company_name', true) ?: 'a leading company';
    $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';

    return sprintf(
        'Apply for %s at %s. %s. Remote work opportunity. Find tech jobs at TechJobs360.',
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

    $job_title = get_the_title($post);
    $company = get_post_meta($post->ID, '_company_name', true);
    $location = get_post_meta($post->ID, '_job_location', true);

    if ($company && $location) {
        return sprintf('%s at %s | %s | Remote Work | TechJobs360', $job_title, $company, $location);
    } elseif ($company) {
        return sprintf('%s at %s | Remote Work | TechJobs360', $job_title, $company);
    }

    return sprintf('%s | Remote Tech Jobs | TechJobs360', $job_title);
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
