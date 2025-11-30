<?php
/**
 * Plugin Name: TechJobs360 SEO Enhancer
 * Description: Adds JobPosting schema, meta descriptions, Open Graph tags, and SEO optimizations for job listings
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

/**
 * Add JobPosting Schema to individual job listings
 */
function techjobs360_add_job_schema() {
    if (!is_singular('job_listing')) {
        return;
    }

    global $post;

    $title = get_the_title($post);
    $company = get_post_meta($post->ID, '_company_name', true) ?: 'Company';
    $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
    $apply_url = get_post_meta($post->ID, '_application', true) ?: get_permalink($post);
    $description = wp_strip_all_tags(get_the_content());
    $date_posted = get_the_date('c', $post);
    $valid_through = get_post_meta($post->ID, '_job_expires', true);

    // Truncate description to 200 characters for schema
    if (strlen($description) > 200) {
        $description = substr($description, 0, 197) . '...';
    }

    // Default valid through to 90 days from post date if not set
    if (empty($valid_through)) {
        $valid_through = date('c', strtotime($date_posted . ' +90 days'));
    } else {
        $valid_through = date('c', strtotime($valid_through));
    }

    // Get company logo (featured image) for hiringOrganization
    $company_logo = get_the_post_thumbnail_url($post, 'large');
    if (!$company_logo) {
        $company_logo = get_site_url() . '/wp-content/uploads/default-company-logo.png';
    }

    $schema = [
        '@context' => 'https://schema.org/',
        '@type' => 'JobPosting',
        'title' => $title,
        'description' => $description,
        'datePosted' => $date_posted,
        'validThrough' => $valid_through,
        'employmentType' => ['FULL_TIME', 'CONTRACTOR', 'PART_TIME'],
        'hiringOrganization' => [
            '@type' => 'Organization',
            'name' => $company,
            'sameAs' => get_site_url(),
            'logo' => $company_logo
        ],
        'jobLocation' => [
            '@type' => 'Place',
            'address' => [
                '@type' => 'PostalAddress',
                'addressLocality' => $location,
                'addressRegion' => $location,
                'addressCountry' => 'Worldwide'
            ]
        ],
        'applicantLocationRequirements' => [
            '@type' => 'Country',
            'name' => 'Worldwide'
        ],
        'jobLocationType' => 'TELECOMMUTE',
        'url' => get_permalink($post),
        'directApply' => true,
        'applicationContact' => [
            '@type' => 'ContactPoint',
            'url' => $apply_url
        ]
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}
add_action('wp_head', 'techjobs360_add_job_schema');


/**
 * Add custom meta descriptions for job listings and homepage
 */
function techjobs360_add_meta_description() {
    global $post;

    if (is_singular('job_listing')) {
        // Individual job listing
        $title = get_the_title($post);
        $company = get_post_meta($post->ID, '_company_name', true) ?: 'a leading company';
        $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';

        $description = sprintf(
            'Apply for %s at %s. %s. Remote work opportunity. Find tech jobs at TechJobs360.',
            esc_attr($title),
            esc_attr($company),
            esc_attr($location)
        );

        echo '<meta name="description" content="' . esc_attr($description) . '">' . "\n";

    } elseif (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        // Homepage or job listings archive
        $job_count = wp_count_posts('job_listing')->publish;

        $description = sprintf(
            'Find %d+ remote tech jobs updated daily. Software engineering, data science, DevOps, and QA roles from global companies. Work from anywhere, apply today.',
            $job_count
        );

        echo '<meta name="description" content="' . esc_attr($description) . '">' . "\n";
    }
}
add_action('wp_head', 'techjobs360_add_meta_description', 1);


/**
 * Add Open Graph tags for social sharing
 */
function techjobs360_add_open_graph_tags() {
    global $post;

    $site_name = get_bloginfo('name');
    $site_url = get_site_url();

    if (is_singular('job_listing')) {
        // Individual job listing
        $title = get_the_title($post);
        $company = get_post_meta($post->ID, '_company_name', true) ?: 'Company';
        $location = get_post_meta($post->ID, '_job_location', true) ?: 'Remote';
        $description = wp_strip_all_tags(get_the_excerpt());
        $url = get_permalink($post);

        // Try to get featured image, fallback to default
        $image = get_the_post_thumbnail_url($post, 'large');
        if (!$image) {
            $image = $site_url . '/wp-content/uploads/techjobs360-og-default.jpg';
        }

        $og_title = sprintf('%s at %s - %s', $title, $company, $location);

    } else {
        // Homepage
        $job_count = wp_count_posts('job_listing')->publish;
        $og_title = sprintf('%s - %d+ Remote Tech Jobs Worldwide', $site_name, $job_count);
        $description = sprintf('Discover %d+ remote tech jobs updated daily. Software engineering, data science, DevOps roles from global companies.', $job_count);
        $url = $site_url;
        $image = $site_url . '/wp-content/uploads/techjobs360-og-default.jpg';
    }

    echo '<meta property="og:title" content="' . esc_attr($og_title) . '">' . "\n";
    echo '<meta property="og:description" content="' . esc_attr($description) . '">' . "\n";
    echo '<meta property="og:url" content="' . esc_url($url) . '">' . "\n";
    echo '<meta property="og:type" content="website">' . "\n";
    echo '<meta property="og:image" content="' . esc_url($image) . '">' . "\n";
    echo '<meta property="og:site_name" content="' . esc_attr($site_name) . '">' . "\n";

    // Twitter Card tags
    echo '<meta name="twitter:card" content="summary_large_image">' . "\n";
    echo '<meta name="twitter:title" content="' . esc_attr($og_title) . '">' . "\n";
    echo '<meta name="twitter:description" content="' . esc_attr($description) . '">' . "\n";
    echo '<meta name="twitter:image" content="' . esc_url($image) . '">' . "\n";
}
add_action('wp_head', 'techjobs360_add_open_graph_tags', 2);


/**
 * Optimize page titles for SEO
 */
function techjobs360_optimize_title($title) {
    if (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        $job_count = wp_count_posts('job_listing')->publish;
        return sprintf('Remote Tech Jobs (%d+) | Software Engineer Careers | %s', $job_count, get_bloginfo('name'));
    }

    if (is_singular('job_listing')) {
        global $post;
        $job_title = get_the_title($post);
        $company = get_post_meta($post->ID, '_company_name', true);
        $location = get_post_meta($post->ID, '_job_location', true);

        if ($company && $location) {
            return sprintf('%s at %s | %s | Remote Work | %s', $job_title, $company, $location, get_bloginfo('name'));
        } elseif ($company) {
            return sprintf('%s at %s | Remote Work | %s', $job_title, $company, get_bloginfo('name'));
        }
    }

    return $title;
}
add_filter('wp_title', 'techjobs360_optimize_title', 10, 1);
add_filter('document_title_parts', function($parts) {
    if (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        $job_count = wp_count_posts('job_listing')->publish;
        $parts['title'] = sprintf('Remote Tech Jobs (%d+)', $job_count);
    }
    return $parts;
});


/**
 * Add canonical URLs
 */
function techjobs360_add_canonical() {
    if (is_singular('job_listing')) {
        echo '<link rel="canonical" href="' . esc_url(get_permalink()) . '">' . "\n";
    } elseif (is_post_type_archive('job_listing') || is_home() || is_front_page()) {
        echo '<link rel="canonical" href="' . esc_url(get_site_url()) . '">' . "\n";
    }
}
add_action('wp_head', 'techjobs360_add_canonical', 3);


/**
 * Add BreadcrumbList schema for better navigation
 */
function techjobs360_add_breadcrumb_schema() {
    if (!is_singular('job_listing')) {
        return;
    }

    global $post;

    $schema = [
        '@context' => 'https://schema.org',
        '@type' => 'BreadcrumbList',
        'itemListElement' => [
            [
                '@type' => 'ListItem',
                'position' => 1,
                'name' => 'Home',
                'item' => get_site_url()
            ],
            [
                '@type' => 'ListItem',
                'position' => 2,
                'name' => 'Jobs',
                'item' => get_post_type_archive_link('job_listing')
            ],
            [
                '@type' => 'ListItem',
                'position' => 3,
                'name' => get_the_title($post),
                'item' => get_permalink($post)
            ]
        ]
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}
add_action('wp_head', 'techjobs360_add_breadcrumb_schema', 5);


/**
 * Add FAQ schema for homepage
 */
function techjobs360_add_faq_schema() {
    if (!(is_home() || is_front_page() || is_post_type_archive('job_listing'))) {
        return;
    }

    $schema = [
        '@context' => 'https://schema.org',
        '@type' => 'FAQPage',
        'mainEntity' => [
            [
                '@type' => 'Question',
                'name' => 'How often are jobs updated?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text' => 'Jobs are updated automatically 4 times daily (every 6 hours) from multiple global sources including Remotive, RemoteOK, Jobicy, and more.'
                ]
            ],
            [
                '@type' => 'Question',
                'name' => 'Are these jobs truly remote?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text' => 'Yes! All jobs on TechJobs360 are remote positions allowing you to work from anywhere in the world.'
                ]
            ],
            [
                '@type' => 'Question',
                'name' => 'How do I apply for jobs?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text' => 'Click on any job listing to view full details and click the Apply button to be redirected to the company\'s application page.'
                ]
            ],
            [
                '@type' => 'Question',
                'name' => 'Is TechJobs360 free to use?',
                'acceptedAnswer' => [
                    '@type' => 'Answer',
                    'text' => 'Yes! TechJobs360 is completely free for job seekers. Browse and apply to unlimited jobs at no cost.'
                ]
            ]
        ]
    ];

    echo '<script type="application/ld+json">';
    echo json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    echo '</script>' . "\n";
}
add_action('wp_head', 'techjobs360_add_faq_schema', 6);


/**
 * Remove generator meta tag for security
 */
remove_action('wp_head', 'wp_generator');

/**
 * Add preconnect for performance
 */
function techjobs360_add_preconnect() {
    echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
}
add_action('wp_head', 'techjobs360_add_preconnect', 1);
