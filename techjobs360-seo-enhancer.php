<?php
/**
 * Plugin Name: TechJobs360 SEO Enhancer
 * Description: Adds JobPosting schema, meta tags, Open Graph, canonical URLs, WebSite schema, and Search Console optimisations for job listings.
 * Version: 2.0.0
 * Author: TechJobs360
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

// ──────────────────────────────────────────────────────────────────────────────
// HELPERS
// ──────────────────────────────────────────────────────────────────────────────

/**
 * Detect employment type from job title / content.
 */
function _tj360_employment_type( $title, $content = '' ) {
	$text  = strtolower( $title . ' ' . $content );
	$types = [];

	if ( preg_match( '/\b(part[- ]time|part time)\b/', $text ) )      $types[] = 'PART_TIME';
	if ( preg_match( '/\b(contract|freelance|consultant)\b/', $text ) ) $types[] = 'CONTRACTOR';
	if ( preg_match( '/\b(intern(ship)?)\b/', $text ) )                $types[] = 'INTERN';
	if ( preg_match( '/\b(temp(orary)?)\b/', $text ) )                 $types[] = 'TEMPORARY';
	if ( preg_match( '/\b(volunteer)\b/', $text ) )                    $types[] = 'VOLUNTEER';
	if ( empty( $types ) )                                             $types[] = 'FULL_TIME';

	return $types;
}

/**
 * Try to parse a salary range from job content.
 * Returns array ['min'=>int,'max'=>int,'currency'=>string] or null.
 */
function _tj360_parse_salary( $content ) {
	// Match patterns like "$80,000 - $120,000" or "£50k–£70k" or "USD 80000-120000"
	if ( preg_match(
		'/(?:USD|GBP|EUR|£|\$|€)?\s*([\d,]+)[kK]?\s*(?:–|-|to)\s*(?:USD|GBP|EUR|£|\$|€)?\s*([\d,]+)[kK]?/i',
		$content,
		$m
	) ) {
		$min = (int) str_replace( ',', '', $m[1] );
		$max = (int) str_replace( ',', '', $m[2] );
		if ( strpos( $m[0], 'k' ) !== false || strpos( $m[0], 'K' ) !== false ) {
			$min *= 1000;
			$max *= 1000;
		}
		$currency = 'USD';
		if ( preg_match( '/£|GBP/', $m[0] ) ) $currency = 'GBP';
		if ( preg_match( '/€|EUR/', $m[0] ) ) $currency = 'EUR';
		if ( $min > 0 && $max >= $min ) {
			return [ 'min' => $min, 'max' => $max, 'currency' => $currency ];
		}
	}
	return null;
}


// ──────────────────────────────────────────────────────────────────────────────
// 1. ROBOTS & INDEXING CONTROL
// ──────────────────────────────────────────────────────────────────────────────

/**
 * Noindex expired jobs to avoid soft-404 / stale-content penalties.
 * Also set max-image-preview:large for richer snippets.
 */
function tj360_robots_meta() {
	// max-image-preview on every page
	echo '<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">' . "\n";

	if ( is_singular( 'job_listing' ) ) {
		global $post;
		$expires = get_post_meta( $post->ID, '_job_expires', true );
		if ( $expires && strtotime( $expires ) < time() ) {
			// Expired job — noindex, keep following links
			echo '<meta name="robots" content="noindex, follow">' . "\n";
		}
	}

	// Noindex internal search results (prevents duplicate content)
	if ( is_search() ) {
		echo '<meta name="robots" content="noindex, follow">' . "\n";
	}
}
add_action( 'wp_head', 'tj360_robots_meta', 0 );


// ──────────────────────────────────────────────────────────────────────────────
// 2. CANONICAL URLs  (prevents duplicate-content issues in Search Console)
// ──────────────────────────────────────────────────────────────────────────────

function tj360_canonical() {
	if ( is_singular() ) {
		echo '<link rel="canonical" href="' . esc_url( get_permalink() ) . '">' . "\n";
	} elseif ( is_post_type_archive( 'job_listing' ) || is_home() || is_front_page() ) {
		$page = get_query_var( 'paged' );
		$base = esc_url( get_site_url() . '/' );
		$url  = $page > 1 ? esc_url( get_pagenum_link( $page ) ) : $base;
		echo '<link rel="canonical" href="' . $url . '">' . "\n";

		// Pagination rel prev/next for crawl-budget
		if ( $page > 1 ) {
			echo '<link rel="prev" href="' . esc_url( get_pagenum_link( $page - 1 ) ) . '">' . "\n";
		}
		$max_page = $GLOBALS['wp_query']->max_num_pages ?? 1;
		if ( $page < $max_page ) {
			echo '<link rel="next" href="' . esc_url( get_pagenum_link( $page + 1 ) ) . '">' . "\n";
		}
	}
}
add_action( 'wp_head', 'tj360_canonical', 1 );


// ──────────────────────────────────────────────────────────────────────────────
// 3. OPTIMISED PAGE TITLES
// ──────────────────────────────────────────────────────────────────────────────

add_filter( 'document_title_parts', function ( $parts ) {
	if ( is_post_type_archive( 'job_listing' ) || is_home() || is_front_page() ) {
		$count          = wp_count_posts( 'job_listing' )->publish;
		$parts['title'] = sprintf( 'Remote Tech Jobs (%d+) | Software Engineer & Dev Careers', $count );
		unset( $parts['tagline'] );
	} elseif ( is_singular( 'job_listing' ) ) {
		global $post;
		$company  = get_post_meta( $post->ID, '_company_name', true );
		$location = get_post_meta( $post->ID, '_job_location', true ) ?: 'Remote';
		if ( $company ) {
			$parts['title'] = get_the_title() . ' — ' . $company . ' | ' . $location;
		}
	}
	return $parts;
} );


// ──────────────────────────────────────────────────────────────────────────────
// 4. META DESCRIPTIONS
// ──────────────────────────────────────────────────────────────────────────────

function tj360_meta_description() {
	// Skip if Rank Math or Yoast is active (they handle this)
	if ( defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' ) ) {
		return;
	}

	global $post;

	if ( is_singular( 'job_listing' ) ) {
		$title    = get_the_title( $post );
		$company  = get_post_meta( $post->ID, '_company_name', true ) ?: 'a leading company';
		$location = get_post_meta( $post->ID, '_job_location', true ) ?: 'Remote';
		$desc     = "Apply for {$title} at {$company}. {$location}. 100 % remote opportunity. Browse more tech & software jobs at TechJobs360.";
	} elseif ( is_post_type_archive( 'job_listing' ) || is_home() || is_front_page() ) {
		$count = wp_count_posts( 'job_listing' )->publish;
		$desc  = "Discover {$count}+ remote tech jobs updated 4× daily — Software Engineering, Data Science, DevOps, QA, and more. Work from anywhere. Apply free.";
	} else {
		return;
	}

	echo '<meta name="description" content="' . esc_attr( $desc ) . '">' . "\n";
}
add_action( 'wp_head', 'tj360_meta_description', 2 );


// ──────────────────────────────────────────────────────────────────────────────
// 5. OPEN GRAPH + TWITTER CARD
// ──────────────────────────────────────────────────────────────────────────────

function tj360_open_graph() {
	if ( defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' ) ) {
		return;
	}

	global $post;
	$site_url  = get_site_url();
	$site_name = get_bloginfo( 'name' );
	$default_img = $site_url . '/wp-content/uploads/techjobs360-og-default.jpg';

	if ( is_singular( 'job_listing' ) ) {
		$og_title = get_the_title( $post );
		$company  = get_post_meta( $post->ID, '_company_name', true );
		$location = get_post_meta( $post->ID, '_job_location', true ) ?: 'Remote';
		if ( $company ) $og_title .= " at {$company} | {$location}";
		$og_desc  = wp_trim_words( wp_strip_all_tags( get_the_content() ), 30 );
		$og_url   = get_permalink( $post );
		$og_image = get_the_post_thumbnail_url( $post, 'large' ) ?: $default_img;
		$og_type  = 'website';
	} elseif ( is_home() || is_front_page() || is_post_type_archive( 'job_listing' ) ) {
		$count    = wp_count_posts( 'job_listing' )->publish;
		$og_title = "{$site_name} — {$count}+ Remote Tech Jobs Worldwide";
		$og_desc  = "Find {$count}+ remote tech jobs updated 4× daily. Software engineering, data science, DevOps roles from global companies.";
		$og_url   = $site_url;
		$og_image = $default_img;
		$og_type  = 'website';
	} else {
		return;
	}

	echo '<meta property="og:type"        content="' . esc_attr( $og_type )  . '">' . "\n";
	echo '<meta property="og:site_name"   content="' . esc_attr( $site_name ) . '">' . "\n";
	echo '<meta property="og:title"       content="' . esc_attr( $og_title ) . '">' . "\n";
	echo '<meta property="og:description" content="' . esc_attr( $og_desc )  . '">' . "\n";
	echo '<meta property="og:url"         content="' . esc_url( $og_url )    . '">' . "\n";
	echo '<meta property="og:image"       content="' . esc_url( $og_image )  . '">' . "\n";
	echo '<meta property="og:image:width"  content="1200">' . "\n";
	echo '<meta property="og:image:height" content="630">' . "\n";
	echo '<meta name="twitter:card"        content="summary_large_image">'   . "\n";
	echo '<meta name="twitter:title"       content="' . esc_attr( $og_title ) . '">' . "\n";
	echo '<meta name="twitter:description" content="' . esc_attr( $og_desc )  . '">' . "\n";
	echo '<meta name="twitter:image"       content="' . esc_url( $og_image )  . '">' . "\n";
}
add_action( 'wp_head', 'tj360_open_graph', 3 );


// ──────────────────────────────────────────────────────────────────────────────
// 6. STRUCTURED DATA — WebSite (enables Google Sitelinks Search Box)
// ──────────────────────────────────────────────────────────────────────────────

function tj360_website_schema() {
	if ( ! ( is_home() || is_front_page() ) ) {
		return;
	}

	$schema = [
		'@context' => 'https://schema.org',
		'@type'    => 'WebSite',
		'name'     => get_bloginfo( 'name' ),
		'url'      => get_site_url(),
		'potentialAction' => [
			'@type'       => 'SearchAction',
			'target'      => [
				'@type'       => 'EntryPoint',
				'urlTemplate' => get_site_url() . '/?s={search_term_string}',
			],
			'query-input' => 'required name=search_term_string',
		],
	];

	// Organisation
	$org = [
		'@context' => 'https://schema.org',
		'@type'    => 'Organization',
		'name'     => get_bloginfo( 'name' ),
		'url'      => get_site_url(),
		'logo'     => [
			'@type' => 'ImageObject',
			'url'   => get_site_url() . '/wp-content/uploads/techjobs360-logo.png',
		],
		'sameAs'   => [
			'https://twitter.com/techjobs360',
			'https://www.linkedin.com/company/techjobs360',
		],
	];

	echo '<script type="application/ld+json">' . wp_json_encode( $schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
	echo '<script type="application/ld+json">' . wp_json_encode( $org,    JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
}
add_action( 'wp_head', 'tj360_website_schema', 4 );


// ──────────────────────────────────────────────────────────────────────────────
// 7. STRUCTURED DATA — JobPosting (Google for Jobs rich results)
// ──────────────────────────────────────────────────────────────────────────────

function tj360_job_posting_schema() {
	if ( ! is_singular( 'job_listing' ) ) {
		return;
	}

	// Skip if Rank Math plugin's own schema filter will run
	if ( defined( 'RANK_MATH_VERSION' ) && has_filter( 'rank_math/json_ld', 'techjobs360_add_job_posting_schema' ) ) {
		return;
	}

	global $post;

	$title      = get_the_title( $post );
	$company    = get_post_meta( $post->ID, '_company_name', true ) ?: 'Company';
	$location   = get_post_meta( $post->ID, '_job_location', true ) ?: 'Remote';
	$apply_url  = get_post_meta( $post->ID, '_application', true )  ?: get_permalink( $post );
	$content    = wp_strip_all_tags( get_the_content() );
	$date_posted = get_the_date( 'c', $post );
	$date_modified = get_the_modified_date( 'c', $post );
	$expires    = get_post_meta( $post->ID, '_job_expires', true );
	$valid_through = $expires
		? date( 'c', strtotime( $expires ) )
		: date( 'c', strtotime( $date_posted . ' +90 days' ) );

	// Use full description (Google requires meaningful content)
	$description = $content ?: $title . ' — remote tech job at ' . $company . '.';

	$logo = get_the_post_thumbnail_url( $post, 'large' )
		?: get_site_url() . '/wp-content/uploads/default-company-logo.png';

	$emp_types = _tj360_employment_type( $title, $content );

	$schema = [
		'@context'         => 'https://schema.org/',
		'@type'            => 'JobPosting',
		'title'            => $title,
		'description'      => $description,
		'datePosted'       => $date_posted,
		'dateModified'     => $date_modified,
		'validThrough'     => $valid_through,
		'employmentType'   => $emp_types,
		'identifier'       => [
			'@type' => 'PropertyValue',
			'name'  => $company,
			'value' => $post->ID,
		],
		'hiringOrganization' => [
			'@type'  => 'Organization',
			'name'   => $company,
			'sameAs' => get_site_url(),
			'logo'   => $logo,
		],
		'jobLocation' => [
			'@type'   => 'Place',
			'address' => [
				'@type'          => 'PostalAddress',
				'addressLocality' => $location,
				'addressCountry'  => 'Worldwide',
			],
		],
		'applicantLocationRequirements' => [
			'@type' => 'Country',
			'name'  => 'Worldwide',
		],
		'jobLocationType' => 'TELECOMMUTE',
		'directApply'     => false,
		'url'             => get_permalink( $post ),
		'applicationContact' => [
			'@type' => 'ContactPoint',
			'url'   => $apply_url,
		],
	];

	// Add salary if parseable
	$salary = _tj360_parse_salary( $content );
	if ( $salary ) {
		$schema['baseSalary'] = [
			'@type'    => 'MonetaryAmount',
			'currency' => $salary['currency'],
			'value'    => [
				'@type'    => 'QuantitativeValue',
				'minValue' => $salary['min'],
				'maxValue' => $salary['max'],
				'unitText' => 'YEAR',
			],
		];
	}

	echo '<script type="application/ld+json">' . wp_json_encode( $schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
}
add_action( 'wp_head', 'tj360_job_posting_schema', 5 );


// ──────────────────────────────────────────────────────────────────────────────
// 8. STRUCTURED DATA — BreadcrumbList
// ──────────────────────────────────────────────────────────────────────────────

function tj360_breadcrumb_schema() {
	if ( ! is_singular( 'job_listing' ) ) {
		return;
	}

	global $post;
	$archive_link = get_post_type_archive_link( 'job_listing' ) ?: get_site_url();

	$schema = [
		'@context'        => 'https://schema.org',
		'@type'           => 'BreadcrumbList',
		'itemListElement' => [
			[ '@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => get_site_url() ],
			[ '@type' => 'ListItem', 'position' => 2, 'name' => 'Jobs', 'item' => $archive_link ],
			[ '@type' => 'ListItem', 'position' => 3, 'name' => get_the_title( $post ), 'item' => get_permalink( $post ) ],
		],
	];

	echo '<script type="application/ld+json">' . wp_json_encode( $schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
}
add_action( 'wp_head', 'tj360_breadcrumb_schema', 6 );


// ──────────────────────────────────────────────────────────────────────────────
// 9. STRUCTURED DATA — FAQPage (homepage)
// ──────────────────────────────────────────────────────────────────────────────

function tj360_faq_schema() {
	if ( ! ( is_home() || is_front_page() || is_post_type_archive( 'job_listing' ) ) ) {
		return;
	}

	$schema = [
		'@context'   => 'https://schema.org',
		'@type'      => 'FAQPage',
		'mainEntity' => [
			[
				'@type' => 'Question',
				'name'  => 'How often are jobs updated on TechJobs360?',
				'acceptedAnswer' => [
					'@type' => 'Answer',
					'text'  => 'Jobs are updated automatically 4 times daily (every 6 hours) from multiple global remote job boards including Remotive, RemoteOK, Jobicy, and more.',
				],
			],
			[
				'@type' => 'Question',
				'name'  => 'Are all jobs on TechJobs360 truly remote?',
				'acceptedAnswer' => [
					'@type' => 'Answer',
					'text'  => 'Yes. Every listing on TechJobs360 is a remote position, allowing you to work from anywhere in the world.',
				],
			],
			[
				'@type' => 'Question',
				'name'  => 'How do I apply for a job on TechJobs360?',
				'acceptedAnswer' => [
					'@type' => 'Answer',
					'text'  => 'Click any job listing to view full details, then click the Apply button to be taken directly to the employer\'s application page.',
				],
			],
			[
				'@type' => 'Question',
				'name'  => 'Is TechJobs360 free to use?',
				'acceptedAnswer' => [
					'@type' => 'Answer',
					'text'  => 'Yes. TechJobs360 is completely free for job seekers — no account required to browse or apply.',
				],
			],
			[
				'@type' => 'Question',
				'name'  => 'What types of tech jobs are listed on TechJobs360?',
				'acceptedAnswer' => [
					'@type' => 'Answer',
					'text'  => 'TechJobs360 lists software engineering, web development, data science, machine learning, DevOps, QA, product management, UX design, and many other tech roles.',
				],
			],
		],
	];

	echo '<script type="application/ld+json">' . wp_json_encode( $schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
}
add_action( 'wp_head', 'tj360_faq_schema', 7 );


// ──────────────────────────────────────────────────────────────────────────────
// 10. PERFORMANCE — Resource hints
// ──────────────────────────────────────────────────────────────────────────────

function tj360_resource_hints() {
	echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\n";
	echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
	echo '<link rel="dns-prefetch" href="//www.googletagmanager.com">' . "\n";
	echo '<link rel="dns-prefetch" href="//www.google-analytics.com">' . "\n";
}
add_action( 'wp_head', 'tj360_resource_hints', 1 );


// ──────────────────────────────────────────────────────────────────────────────
// 11. SITEMAP PING on job publish / update
// ──────────────────────────────────────────────────────────────────────────────

function tj360_ping_sitemaps( $new_status, $old_status, $post ) {
	if ( $post->post_type !== 'job_listing' ) {
		return;
	}
	if ( $new_status !== 'publish' ) {
		return;
	}

	$sitemap = esc_url( get_site_url() . '/sitemap.xml' );

	// Ping Google
	wp_remote_get( 'https://www.google.com/ping?sitemap=' . rawurlencode( $sitemap ), [
		'timeout'   => 5,
		'blocking'  => false,
		'sslverify' => true,
	] );

	// Ping Bing
	wp_remote_get( 'https://www.bing.com/ping?sitemap=' . rawurlencode( $sitemap ), [
		'timeout'   => 5,
		'blocking'  => false,
		'sslverify' => true,
	] );
}
add_action( 'transition_post_status', 'tj360_ping_sitemaps', 10, 3 );


// ──────────────────────────────────────────────────────────────────────────────
// 12. MISC — security & WordPress defaults
// ──────────────────────────────────────────────────────────────────────────────

// Remove WordPress version (minor security / noise reduction)
remove_action( 'wp_head', 'wp_generator' );

// Remove unnecessary link tags
remove_action( 'wp_head', 'wlwmanifest_link' );
remove_action( 'wp_head', 'rsd_link' );

// Improve excerpt length for job listings
add_filter( 'excerpt_length', function ( $length ) {
	return is_singular( 'job_listing' ) ? 55 : $length;
} );

// ──────────────────────────────────────────────────────────────────────────────
// 13. ADMIN — "Request Indexing" button on job edit screen
// ──────────────────────────────────────────────────────────────────────────────

function tj360_add_indexing_meta_box() {
	add_meta_box(
		'tj360_indexing',
		'Search Console Indexing',
		'tj360_render_indexing_meta_box',
		'job_listing',
		'side',
		'default'
	);
}
add_action( 'add_meta_boxes', 'tj360_add_indexing_meta_box' );

function tj360_render_indexing_meta_box( $post ) {
	$url          = get_permalink( $post );
	$last_pinged  = get_post_meta( $post->ID, '_tj360_last_ping', true );
	$ping_status  = get_post_meta( $post->ID, '_tj360_ping_status', true );

	wp_nonce_field( 'tj360_request_index_' . $post->ID, 'tj360_nonce' );

	echo '<p style="font-size:12px;margin-bottom:6px;">Auto-pings Google &amp; Bing on publish.</p>';
	if ( $last_pinged ) {
		echo '<p style="font-size:11px;color:#555;">Last pinged: ' . esc_html( human_time_diff( $last_pinged ) ) . ' ago</p>';
		echo '<p style="font-size:11px;color:#555;">Status: ' . esc_html( $ping_status ) . '</p>';
	}
	echo '<button type="submit" name="tj360_request_index" value="1" class="button button-secondary" style="width:100%;">Ping Search Engines Now</button>';
}

function tj360_save_post_ping( $post_id ) {
	if ( ! isset( $_POST['tj360_nonce'] ) ) return;
	if ( ! wp_verify_nonce( $_POST['tj360_nonce'], 'tj360_request_index_' . $post_id ) ) return;
	if ( ! isset( $_POST['tj360_request_index'] ) ) return;
	if ( get_post_type( $post_id ) !== 'job_listing' ) return;

	$sitemap = get_site_url() . '/sitemap.xml';
	$results = [];

	$g = wp_remote_get( 'https://www.google.com/ping?sitemap=' . rawurlencode( $sitemap ), [ 'timeout' => 10 ] );
	$results[] = 'Google: ' . ( is_wp_error( $g ) ? 'error' : wp_remote_retrieve_response_code( $g ) );

	$b = wp_remote_get( 'https://www.bing.com/ping?sitemap=' . rawurlencode( $sitemap ), [ 'timeout' => 10 ] );
	$results[] = 'Bing: ' . ( is_wp_error( $b ) ? 'error' : wp_remote_retrieve_response_code( $b ) );

	update_post_meta( $post_id, '_tj360_last_ping', time() );
	update_post_meta( $post_id, '_tj360_ping_status', implode( ' | ', $results ) );
}
add_action( 'save_post', 'tj360_save_post_ping' );
