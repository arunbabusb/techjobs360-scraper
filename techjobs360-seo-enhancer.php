<?php
/**
 * Plugin Name: TechJobs360 SEO Enhancer
 * Description: Fixes all Google Search Console issues: noindex expired/search pages, full JobPosting schema with salary+employment type, WebSite/Organisation schema, FAQPage, BreadcrumbList, canonical tags, OG tags
 * Version: 2.2.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

// ── Shared helpers (location, currency, employment type, entity decode) ─────

/**
 * Decode double-encoded HTML entities ("&amp;#8211;" → "–").
 * Job titles from APIs are often double-encoded; this normalises them
 * before they appear in schema, OG tags, or on-page rendering.
 */
function tj360_decode_entities($text): string {
    if ($text === null || $text === '') return '';
    if (is_array($text)) $text = implode(', ', $text);
    $s = (string) $text;
    $prev = '';
    $rounds = 0;
    while ($prev !== $s && $rounds < 3) {
        $prev = $s;
        $s = html_entity_decode($s, ENT_QUOTES | ENT_HTML5, 'UTF-8');
        $rounds++;
    }
    return trim(preg_replace('/\s+/u', ' ', $s));
}

/**
 * Map common country names / abbreviations to ISO 3166-1 alpha-2 codes.
 * Google's JobPosting schema requires a valid ISO code in addressCountry;
 * strings like "Worldwide" cause rich-result errors.
 */
function tj360_country_to_iso(string $country): string {
    $c = strtolower(trim($country));
    if ($c === '') return '';
    $map = [
        'united states' => 'US', 'usa' => 'US', 'us' => 'US', 'america' => 'US',
        'united kingdom' => 'GB', 'uk' => 'GB', 'gb' => 'GB', 'britain' => 'GB', 'england' => 'GB',
        'canada' => 'CA', 'ca' => 'CA',
        'australia' => 'AU', 'au' => 'AU',
        'india' => 'IN', 'in' => 'IN',
        'germany' => 'DE', 'de' => 'DE', 'deutschland' => 'DE',
        'france' => 'FR', 'fr' => 'FR',
        'spain' => 'ES', 'es' => 'ES', 'espana' => 'ES',
        'italy' => 'IT', 'it' => 'IT',
        'netherlands' => 'NL', 'nl' => 'NL', 'holland' => 'NL',
        'ireland' => 'IE', 'ie' => 'IE',
        'poland' => 'PL', 'pl' => 'PL',
        'portugal' => 'PT', 'pt' => 'PT',
        'sweden' => 'SE', 'se' => 'SE',
        'norway' => 'NO', 'no' => 'NO',
        'finland' => 'FI', 'fi' => 'FI',
        'denmark' => 'DK', 'dk' => 'DK',
        'mexico' => 'MX', 'mx' => 'MX',
        'brazil' => 'BR', 'br' => 'BR', 'brasil' => 'BR',
        'argentina' => 'AR', 'ar' => 'AR',
        'colombia' => 'CO', 'co' => 'CO',
        'singapore' => 'SG', 'sg' => 'SG',
        'japan' => 'JP', 'jp' => 'JP',
        'china' => 'CN', 'cn' => 'CN',
        'south korea' => 'KR', 'korea' => 'KR', 'kr' => 'KR',
        'uae' => 'AE', 'united arab emirates' => 'AE', 'ae' => 'AE',
        'south africa' => 'ZA', 'za' => 'ZA',
        'nigeria' => 'NG', 'ng' => 'NG',
        'kenya' => 'KE', 'ke' => 'KE',
        'egypt' => 'EG', 'eg' => 'EG',
        'morocco' => 'MA', 'ma' => 'MA',
    ];
    return $map[$c] ?? '';
}

/**
 * Parse a free-form location string into structured city + ISO country.
 * Examples:
 *   "London, UK"          → ['London',     'GB']
 *   "Bengaluru, India"    → ['Bengaluru',  'IN']
 *   "Remote"              → ['',           '']
 *   "San Francisco, CA"   → ['San Francisco', 'US']  (CA → state, falls back)
 *   "Berlin"              → ['Berlin',     '']
 */
function tj360_parse_location(string $location): array {
    $location = tj360_decode_entities($location);
    if ($location === '' || stripos($location, 'remote') !== false
        || stripos($location, 'worldwide') !== false
        || stripos($location, 'anywhere') !== false) {
        return ['', ''];
    }
    $parts = array_map('trim', explode(',', $location));
    if (count($parts) >= 2) {
        $city = $parts[0];
        $tail = end($parts);
        $iso = tj360_country_to_iso($tail);
        return [$city, $iso];
    }
    // Single token — try as country first, else treat as city
    $iso = tj360_country_to_iso($location);
    if ($iso) return ['', $iso];
    return [$location, ''];
}

/**
 * Detect whether a job is genuinely remote (TELECOMMUTE).
 * Used to gate `jobLocationType` so we don't claim TELECOMMUTE on onsite roles.
 */
function tj360_is_remote_job(string $title, string $description, string $location): bool {
    $haystack = strtolower("$title $description $location");
    $signals = ['remote', 'work from home', 'wfh', 'telecommute', 'anywhere', 'work from anywhere'];
    foreach ($signals as $s) {
        if (strpos($haystack, $s) !== false) return true;
    }
    return false;
}

/**
 * Detect salary currency from description ($ → USD, £ → GBP, € → EUR, ₹ → INR).
 */
function tj360_detect_currency(string $description, string $location_iso): string {
    if (strpos($description, '£') !== false) return 'GBP';
    if (strpos($description, '€') !== false) return 'EUR';
    if (strpos($description, '₹') !== false) return 'INR';
    if (strpos($description, '$') !== false) {
        // Disambiguate AUD/CAD/USD by ISO if available
        if ($location_iso === 'AU') return 'AUD';
        if ($location_iso === 'CA') return 'CAD';
        return 'USD';
    }
    // Fall back to country default
    $by_iso = [
        'GB' => 'GBP', 'IN' => 'INR', 'AU' => 'AUD', 'CA' => 'CAD',
        'US' => 'USD', 'DE' => 'EUR', 'FR' => 'EUR', 'NL' => 'EUR',
        'IE' => 'EUR', 'ES' => 'EUR', 'IT' => 'EUR', 'PT' => 'EUR',
        'PL' => 'PLN', 'SE' => 'SEK', 'NO' => 'NOK', 'DK' => 'DKK',
        'JP' => 'JPY', 'SG' => 'SGD', 'AE' => 'AED', 'ZA' => 'ZAR',
        'MX' => 'MXN', 'BR' => 'BRL',
    ];
    return $by_iso[$location_iso] ?? 'USD';
}

/**
 * Detect a SINGLE employment type from title, description, or stored meta.
 * Google's JobPosting expects ONE value (or an array of types the job
 * actually qualifies as), not a kitchen-sink list.
 */
function tj360_detect_employment_type(string $title, string $description, string $job_type_meta): string {
    $haystack = strtolower("$title $description $job_type_meta");
    if (strpos($haystack, 'intern') !== false) return 'INTERN';
    if (strpos($haystack, 'part-time') !== false || strpos($haystack, 'part time') !== false) return 'PART_TIME';
    if (strpos($haystack, 'contract') !== false || strpos($haystack, 'freelance') !== false
        || strpos($haystack, 'contractor') !== false) return 'CONTRACTOR';
    if (strpos($haystack, 'temporary') !== false || strpos($haystack, 'temp') !== false) return 'TEMPORARY';
    if (strpos($haystack, 'volunteer') !== false) return 'VOLUNTEER';
    return 'FULL_TIME';
}

/**
 * Filter: decode HTML entities in job titles before they render on the page,
 * in feeds, and in <title> tags. Catches double-encoded scraper output like
 * "Senior Developer &amp;#8211; Remote" → "Senior Developer – Remote".
 */
add_filter('the_title', 'tj360_clean_title_entities', 9, 2);
function tj360_clean_title_entities($title, $post_id = null) {
    if (!is_string($title) || $title === '') return $title;
    // Only touch job listings to avoid surprising other CPTs
    if ($post_id) {
        $pt = get_post_type($post_id);
        if ($pt !== 'job_listing' && $pt !== 'post') return $title;
    }
    return tj360_decode_entities($title);
}

// ── Noindex: expired jobs & search/taxonomy pages ───────────────────────────

add_action('wp_head', 'tj360_noindex_thin_pages', 1);
function tj360_noindex_thin_pages(): void {
    // Noindex site search results (thin content)
    if (is_search()) {
        echo '<meta name="robots" content="noindex, follow">' . "\n";
        return;
    }

    // Noindex expired job listings (soft-404 fix)
    if (is_singular('job_listing')) {
        global $post;
        $expires = get_post_meta($post->ID, '_job_expires', true);
        if ($expires && strtotime($expires) < time()) {
            echo '<meta name="robots" content="noindex, follow">' . "\n";
        }
    }
}

// ── JobPosting Schema ────────────────────────────────────────────────────────

add_action('wp_head', 'tj360_job_schema');
function tj360_job_schema(): void {
    if (defined('RANK_MATH_VERSION')) return;
    if (!is_singular('job_listing')) return;

    global $post;

    $title       = tj360_decode_entities(get_the_title($post));
    $company     = tj360_decode_entities(get_post_meta($post->ID, '_company_name', true) ?: 'Company');
    $location    = tj360_decode_entities(get_post_meta($post->ID, '_job_location', true) ?: 'Remote');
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

    $emp_type      = tj360_detect_employment_type($title, $description, (string) $job_type);
    $is_remote     = tj360_is_remote_job($title, $description, $location);
    [$city, $iso]  = tj360_parse_location($location);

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
        'url'         => get_permalink($post),
        // Apply happens on the external employer site — not on TechJobs360.
        'directApply' => false,
    ];

    // jobLocation — only set with valid ISO country, otherwise omit.
    // For remote roles, jobLocationType: TELECOMMUTE is the canonical signal.
    if ($iso !== '') {
        $address = [
            '@type'           => 'PostalAddress',
            'addressCountry'  => $iso,
        ];
        if ($city !== '') {
            $address['addressLocality'] = $city;
        }
        $schema['jobLocation'] = [
            '@type'   => 'Place',
            'address' => $address,
        ];
    }

    if ($is_remote) {
        $schema['jobLocationType'] = 'TELECOMMUTE';
        // applicantLocationRequirements is REQUIRED by Google when
        // jobLocationType is TELECOMMUTE.
        $schema['applicantLocationRequirements'] = [
            '@type' => 'Country',
            'name'  => $iso ?: 'Anywhere',
        ];
    }

    // Salary — add only when we have data (avoids rich-result warnings)
    $currency = tj360_detect_currency($description, $iso);
    if ($salary_meta) {
        // Try to parse a range like "70000-90000" or "$70k-$90k"
        if (preg_match('/(\d[\d,]*)\s*[-–]\s*(\d[\d,]*)/', $salary_meta, $m)) {
            $schema['baseSalary'] = [
                '@type'    => 'MonetaryAmount',
                'currency' => $currency,
                'value'    => [
                    '@type'    => 'QuantitativeValue',
                    'minValue' => (int) str_replace(',', '', $m[1]),
                    'maxValue' => (int) str_replace(',', '', $m[2]),
                    'unitText' => 'YEAR',
                ],
            ];
        } else {
            $schema['baseSalary'] = [
                '@type'    => 'MonetaryAmount',
                'currency' => $currency,
                'value'    => [
                    '@type'    => 'QuantitativeValue',
                    'value'    => $salary_meta,
                    'unitText' => 'YEAR',
                ],
            ];
        }
    } else {
        // Extract salary range from description — match $/£/€ ranges
        if (preg_match('/[\$£€](\d[\d,]+)\s*[-–]\s*[\$£€]?(\d[\d,]+)/', $description, $m)) {
            $schema['baseSalary'] = [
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

// ── Inline CSS for scraped-job rendering (replaces the per-post <style> tags
// the Python scraper used to embed in every post_content). Loads ONCE per
// page when viewing a job listing, archive, or anywhere a job card appears.
add_action('wp_head', 'tj360_job_card_css', 5);
function tj360_job_card_css(): void {
    if (!is_singular('job_listing')
        && !is_post_type_archive('job_listing')
        && !is_home()
        && !is_front_page()
        && !is_tax(['job_listing_category', 'job_listing_region', 'job_listing_type'])) {
        return;
    }
    // Output once per request. id="tj360-job-css" lets us catch duplicates
    // injected by the Python scraper in legacy posts when we strip them.
    echo '<style id="tj360-job-css">'
        . '.tjobs-header-card{padding:1.1rem 1.25rem;background:#f8faff;border-left:4px solid #1a73e8;border-radius:0 6px 6px 0;margin:0 0 1.5rem}'
        . '.tjobs-company-name{font-size:1.1rem;font-weight:700;color:#0f172a;margin:0 0 .6rem}'
        . '.tjobs-badges{display:flex;flex-wrap:wrap;gap:.4rem}'
        . '.tjobs-badge{display:inline-flex;align-items:center;padding:3px 11px;border-radius:20px;font-size:.78rem;font-weight:600;letter-spacing:.03em;line-height:1.6}'
        . '.tjobs-loc{background:#f0f4ff;color:#374151}'
        . '.tjobs-remote{background:#d1fae5;color:#065f46}'
        . '.tjobs-hybrid{background:#fef9c3;color:#713f12}'
        . '.tjobs-level{background:#ede9fe;color:#5b21b6}'
        . '.tjobs-region{background:#e8f0fe;color:#1a73e8}'
        . '.tjobs-skills{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 1.75rem}'
        . '.tjobs-skill{background:#ecfdf5;color:#065f46;padding:4px 12px;border-radius:20px;font-size:.78rem;font-weight:600;letter-spacing:.02em}'
        . '.tjobs-description{color:#374151;font-size:.97rem;line-height:1.85;margin:0 0 2rem}'
        . '.tjobs-description p{font-weight:400!important;color:#374151;line-height:1.85;margin:0 0 1rem}'
        . '.tjobs-description li{font-weight:400!important;margin:.35rem 0}'
        . '.tjobs-description ul,.tjobs-description ol{padding-left:1.5rem;margin:.5rem 0 1rem}'
        . '.tjobs-description h3.tjobs-section-h{font-size:1.05rem;font-weight:700;color:#111827;margin:1.75rem 0 .5rem;padding-bottom:.35rem;border-bottom:2px solid #e5e7eb}'
        . '.tjobs-description h2{font-size:1.15rem;font-weight:700;color:#111827;margin:1.75rem 0 .6rem;padding-bottom:.35rem;border-bottom:2px solid #e5e7eb}'
        . '.tjobs-description img{max-width:100%;height:auto;border-radius:6px}'
        . '.tjobs-apply-cta{background:linear-gradient(135deg,#eff6ff,#f0fdf4);border:1px solid #bfdbfe;border-radius:12px;padding:1.5rem;margin:2rem 0 1rem}'
        . '.tjobs-apply-msg{font-size:.9rem;color:#374151;font-weight:400!important;margin:0 0 1rem}'
        . '.tjobs-apply-btn{display:inline-block;background:#1a73e8;color:#fff!important;padding:13px 32px;border-radius:6px;text-decoration:none!important;font-size:1rem;font-weight:700;letter-spacing:.02em;transition:background .2s,transform .1s;box-shadow:0 2px 8px rgba(26,115,232,.25)}'
        . '.tjobs-apply-btn:hover{background:#1558b0!important;transform:translateY(-1px)}'
        . '.tj360-job-detail{display:flex!important;flex-direction:column!important}'
        . '.tj360-quick-facts{order:1!important}'
        . '.tj360-description{order:2!important}'
        . '.tj360-apply-box{order:3!important;margin:2rem 0 1rem!important}'
        . '@media(max-width:768px){.tjobs-header-card{padding:.85rem 1rem}.tjobs-apply-btn{display:block;text-align:center;padding:14px;border-radius:8px}.tj360-apply-btn{display:block!important;text-align:center!important;padding:14px!important}.tjobs-description{font-size:.93rem;line-height:1.75}}'
        . '</style>' . "\n";
}

// ── Strip legacy per-post <style id="tjobs360-styles"> + embedded JSON-LD
// from the_content. Hard-protects against showing raw CSS as text on mobile
// or in places where the theme escapes <style> tags. Runs at priority 5 so
// our cleanup happens BEFORE wpautop or other heavy filters.
add_filter('the_content', 'tj360_strip_legacy_inline_blocks', 5);
function tj360_strip_legacy_inline_blocks(string $content): string {
    if ($content === '') return $content;
    // Quick bail if no embed markers
    if (strpos($content, 'tjobs360-styles') === false
        && strpos($content, 'application/ld+json') === false) {
        return $content;
    }
    // Strip <style id="tjobs360-styles">...</style>
    $content = preg_replace('#<style\s+id=["\']tjobs360-styles["\'][^>]*>.*?</style>\s*#is', '', $content);
    // Strip embedded JSON-LD (we render fresh schema via tj360_job_schema or RankMath)
    $content = preg_replace('#<script\s+type=["\']application/ld\+json["\']>\s*\{[^<]*"JobPosting"[^<]*</script>\s*#is', '', $content);
    return $content;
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
