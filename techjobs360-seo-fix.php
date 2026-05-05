<?php
/**
 * Plugin Name: TechJobs360 SEO & Schema Fix
 * Plugin URI:  https://techjobs360.com
 * Description: Adds meta descriptions, Open Graph tags, Twitter Cards,
 *              and schema.org JobPosting structured data to every job listing.
 *              Also enqueues the menu-fix JS and master CSS.
 * Version:     1.0.0
 * Author:      TechJobs360
 * License:     GPL-2.0+
 *
 * DEPLOY:
 * 1. Upload this file to:  /wp-content/plugins/techjobs360-seo-fix/techjobs360-seo-fix.php
 * 2. Also upload:          techjobs360-menu-fix.js  to same folder
 * 3. Also upload:          TECHJOBS360-MASTER-FIX.css  to same folder
 * 4. Activate plugin from  WordPress Admin → Plugins
 */

if ( ! defined( 'ABSPATH' ) ) {
    exit;
}

/* ═══════════════════════════════════════════════════════════════════════════
   1. ENQUEUE MASTER CSS + MENU JS
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_enqueue_scripts', 'tj_enqueue_fixes' );

function tj_enqueue_fixes() {
    $plugin_url = plugin_dir_url( __FILE__ );

    // Master CSS (high priority — loads after theme CSS)
    wp_enqueue_style(
        'tj-master-fix',
        $plugin_url . 'TECHJOBS360-MASTER-FIX.css',
        array(),
        '1.0.0'
    );

    // Menu & navigation JS (in footer so DOM is ready)
    wp_enqueue_script(
        'tj-menu-fix',
        $plugin_url . 'techjobs360-menu-fix.js',
        array(),
        '1.0.0',
        true   // load in footer
    );
}

/* ═══════════════════════════════════════════════════════════════════════════
   2. FONT PRELOAD — prevents render-blocking @import
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_preload_fonts', 1 );

function tj_preload_fonts() {
    ?>
    <link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <?php
}

/* ═══════════════════════════════════════════════════════════════════════════
   3. META DESCRIPTION  (only when no Rank Math / Yoast meta present)
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_meta_description', 5 );

function tj_add_meta_description() {
    // Skip if Rank Math or Yoast is active (they handle meta)
    if ( defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' ) ) {
        return;
    }

    $description = '';

    if ( is_singular( 'job_listing' ) ) {
        $post_id     = get_the_ID();
        $job_title   = get_the_title( $post_id );
        $company     = get_post_meta( $post_id, '_company_name', true );
        $location    = get_post_meta( $post_id, '_job_location', true );
        $excerpt     = get_the_excerpt();
        $description = $excerpt
            ? wp_strip_all_tags( $excerpt )
            : sprintf(
                'Apply for %s at %s — %s. Find tech jobs, off-campus drives & remote opportunities on TechJobs360.',
                esc_html( $job_title ),
                esc_html( $company ?: 'Top Company' ),
                esc_html( $location ?: 'Remote / India' )
            );

    } elseif ( is_home() || is_front_page() ) {
        $description = 'TechJobs360 — India\'s Tech Career Hub. Browse 1,000+ live software engineering, cloud, DevOps & remote tech jobs. Updated 24/7. Apply today!';

    } elseif ( is_archive() ) {
        $description = 'Browse tech jobs on TechJobs360. Filter by role, location, experience & job type. Fresher to senior positions across 50+ countries.';

    } elseif ( is_page() ) {
        $description = wp_strip_all_tags( get_the_excerpt() ) ?: get_bloginfo( 'description' );
    }

    if ( $description ) {
        $description = substr( wp_strip_all_tags( $description ), 0, 160 );
        echo '<meta name="description" content="' . esc_attr( $description ) . '">' . "\n";
    }
}

/* ═══════════════════════════════════════════════════════════════════════════
   4. OPEN GRAPH + TWITTER CARD TAGS
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_og_tags', 6 );

function tj_add_og_tags() {
    // Skip if Rank Math / Yoast handles OG
    if ( defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' ) ) {
        return;
    }

    $og_title       = get_the_title();
    $og_url         = get_permalink() ?: home_url( '/' );
    $og_site_name   = get_bloginfo( 'name' );
    $og_type        = 'website';
    $og_description = '';
    $og_image       = '';

    // Use featured image if set
    if ( has_post_thumbnail() ) {
        $img_data = wp_get_attachment_image_src( get_post_thumbnail_id(), 'large' );
        $og_image = $img_data ? $img_data[0] : '';
    }

    // Fallback image — site logo or default share image
    if ( ! $og_image ) {
        $custom_logo_id = get_theme_mod( 'custom_logo' );
        if ( $custom_logo_id ) {
            $logo_data = wp_get_attachment_image_src( $custom_logo_id, 'full' );
            $og_image  = $logo_data ? $logo_data[0] : '';
        }
    }

    if ( is_singular( 'job_listing' ) ) {
        $og_type        = 'article';
        $post_id        = get_the_ID();
        $company        = get_post_meta( $post_id, '_company_name', true );
        $location       = get_post_meta( $post_id, '_job_location', true );
        $og_title       = get_the_title() . ( $company ? ' — ' . $company : '' );
        $og_description = sprintf(
            'Tech job: %s%s%s. Apply on TechJobs360.',
            get_the_title(),
            $company ? ' at ' . $company : '',
            $location ? ' in ' . $location : ''
        );
    } elseif ( is_front_page() || is_home() ) {
        $og_title       = 'TechJobs360 — India\'s Tech Career Hub';
        $og_description = 'Browse 1,000+ live software engineering, cloud, DevOps & remote tech jobs. Updated 24/7.';
    } else {
        $og_description = get_the_excerpt();
    }

    $og_description = substr( wp_strip_all_tags( $og_description ), 0, 200 );

    ?>
    <!-- Open Graph -->
    <meta property="og:title"       content="<?php echo esc_attr( $og_title ); ?>">
    <meta property="og:description" content="<?php echo esc_attr( $og_description ); ?>">
    <meta property="og:url"         content="<?php echo esc_url( $og_url ); ?>">
    <meta property="og:type"        content="<?php echo esc_attr( $og_type ); ?>">
    <meta property="og:site_name"   content="<?php echo esc_attr( $og_site_name ); ?>">
    <?php if ( $og_image ) : ?>
    <meta property="og:image"       content="<?php echo esc_url( $og_image ); ?>">
    <meta property="og:image:width"  content="1200">
    <meta property="og:image:height" content="630">
    <?php endif; ?>

    <!-- Twitter Card -->
    <meta name="twitter:card"        content="summary_large_image">
    <meta name="twitter:title"       content="<?php echo esc_attr( $og_title ); ?>">
    <meta name="twitter:description" content="<?php echo esc_attr( $og_description ); ?>">
    <?php if ( $og_image ) : ?>
    <meta name="twitter:image"       content="<?php echo esc_url( $og_image ); ?>">
    <?php endif; ?>
    <?php
}

/* ═══════════════════════════════════════════════════════════════════════════
   5. SCHEMA.ORG JobPosting STRUCTURED DATA
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_job_schema', 10 );

function tj_add_job_schema() {
    if ( ! is_singular( 'job_listing' ) ) {
        return;
    }

    $post_id  = get_the_ID();
    $post     = get_post( $post_id );

    // Gather WP Job Manager meta fields
    $company      = get_post_meta( $post_id, '_company_name',    true );
    $company_url  = get_post_meta( $post_id, '_company_website', true );
    $location     = get_post_meta( $post_id, '_job_location',    true );
    $job_type     = get_post_meta( $post_id, '_job_type',        true );
    $salary       = get_post_meta( $post_id, '_job_salary',      true );
    $apply_url    = get_post_meta( $post_id, '_application',     true );
    $closing_date = get_post_meta( $post_id, '_job_expires',     true );
    $remote       = get_post_meta( $post_id, '_remote_position', true );

    // Map WP Job Manager job types → schema employment types
    $employment_type_map = array(
        'full-time'  => 'FULL_TIME',
        'part-time'  => 'PART_TIME',
        'contract'   => 'CONTRACTOR',
        'temporary'  => 'TEMPORARY',
        'internship' => 'INTERN',
        'freelance'  => 'OTHER',
        'volunteer'  => 'VOLUNTEER',
    );

    $employment_type = 'FULL_TIME';
    if ( $job_type ) {
        $slug = sanitize_title( $job_type );
        $employment_type = isset( $employment_type_map[ $slug ] )
            ? $employment_type_map[ $slug ]
            : 'FULL_TIME';
    }

    // Build location block — ONLY for on-site jobs.
    // Per Google's JobPosting docs, remote jobs must omit jobLocation entirely
    // and rely on jobLocationType=TELECOMMUTE + applicantLocationRequirements.
    $job_location_block = null;
    if ( ! $remote && $location ) {
        // Try to derive country code from the location string (e.g. "Bengaluru, India")
        $country_code = 'IN'; // default for India-focused job board
        $known_countries = array(
            'india' => 'IN', 'usa' => 'US', 'united states' => 'US',
            'uk' => 'GB', 'united kingdom' => 'GB',
            'germany' => 'DE', 'singapore' => 'SG', 'australia' => 'AU',
            'canada' => 'CA', 'uae' => 'AE', 'remote' => 'IN',
        );
        $loc_lower = strtolower( $location );
        foreach ( $known_countries as $name => $code ) {
            if ( strpos( $loc_lower, $name ) !== false ) {
                $country_code = $code;
                break;
            }
        }

        $job_location_block = array(
            '@type'   => 'Place',
            'address' => array(
                '@type'           => 'PostalAddress',
                'addressLocality' => esc_html( $location ),
                'addressCountry'  => $country_code,
            ),
        );
    }

    // Build applicant location requirements for remote roles
    $applicant_location = null;
    if ( $remote ) {
        $applicant_location = array(
            '@type' => 'Country',
            'name'  => 'Worldwide',
        );
    }

    // Organisation
    $hiring_org = array(
        '@type' => 'Organization',
        'name'  => $company ? esc_html( $company ) : esc_html( get_bloginfo( 'name' ) ),
    );
    if ( $company_url ) {
        $hiring_org['sameAs'] = esc_url( $company_url );
    }

    // Build base schema
    $schema = array(
        '@context'          => 'https://schema.org',
        '@type'             => 'JobPosting',
        'title'             => esc_html( get_the_title( $post_id ) ),
        'description'       => wp_strip_all_tags( $post->post_content ),
        'datePosted'        => get_the_date( 'c', $post_id ),
        'hiringOrganization'=> $hiring_org,
        'employmentType'    => $employment_type,
        'jobLocationType'   => $remote ? 'TELECOMMUTE' : 'ON_SITE',
    );

    // Optional fields — jobLocation only for on-site (remote excluded above)
    if ( ! $remote && $job_location_block ) {
        $schema['jobLocation'] = $job_location_block;
    }

    if ( $applicant_location ) {
        $schema['applicantLocationRequirements'] = $applicant_location;
    }

    if ( $closing_date ) {
        // Convert to ISO 8601 — Google requires this format for rich results
        $timestamp = strtotime( $closing_date );
        if ( $timestamp ) {
            $schema['validThrough'] = date( 'c', $timestamp );
        }
    }

    if ( $apply_url ) {
        $schema['url']         = esc_url( get_permalink( $post_id ) );
        $schema['applyUrl']    = esc_url( $apply_url );
    }

    if ( $salary ) {
        // Detect currency symbol from raw salary string
        $currency_map = array(
            '₹' => 'INR', 'Rs' => 'INR', 'INR' => 'INR',
            '$' => 'USD', 'USD' => 'USD',
            '£' => 'GBP', 'GBP' => 'GBP',
            '€' => 'EUR', 'EUR' => 'EUR',
            'AED' => 'AED', 'SGD' => 'SGD', 'AUD' => 'AUD',
        );
        $currency = null;
        foreach ( $currency_map as $symbol => $code ) {
            if ( mb_strpos( $salary, $symbol ) !== false ) {
                $currency = $code;
                break;
            }
        }
        // No defaulting — if currency cannot be confidently inferred from the
        // raw salary string, $currency stays null and baseSalary is omitted
        // entirely. Publishing wrong currency = bad structured data.

        // Skip baseSalary entirely if no currency could be determined
        if ( ! $currency ) {
            // (don't set $schema['baseSalary'])
        } else {

        // Detect range: "50,000 - 75,000" or "50000-75000" or "50k - 75k"
        $range_pattern = '/([0-9][0-9,\.]*\s*[kK]?)\s*[-–—to]+\s*([0-9][0-9,\.]*\s*[kK]?)/';
        if ( preg_match( $range_pattern, $salary, $range_matches ) ) {
            $parse_num = function( $str ) {
                $str = strtolower( trim( $str ) );
                $num = floatval( preg_replace( '/[^0-9\.]/', '', $str ) );
                if ( substr( $str, -1 ) === 'k' ) {
                    $num *= 1000;
                }
                return $num;
            };
            $min_val = $parse_num( $range_matches[1] );
            $max_val = $parse_num( $range_matches[2] );
            if ( $min_val > 0 && $max_val > 0 && $max_val >= $min_val ) {
                $schema['baseSalary'] = array(
                    '@type'    => 'MonetaryAmount',
                    'currency' => $currency,
                    'value'    => array(
                        '@type'    => 'QuantitativeValue',
                        'minValue' => $min_val,
                        'maxValue' => $max_val,
                        'unitText' => 'YEAR',
                    ),
                );
            }
            // If range parse failed, skip baseSalary entirely — don't publish corrupted data
        } else {
            // Single value
            $numeric_salary = floatval( preg_replace( '/[^0-9\.]/', '', $salary ) );
            // Handle "k" notation: "50k" → 50000
            if ( preg_match( '/[0-9]\s*[kK]\b/', $salary ) ) {
                $numeric_salary *= 1000;
            }
            if ( $numeric_salary > 0 ) {
                $schema['baseSalary'] = array(
                    '@type'    => 'MonetaryAmount',
                    'currency' => $currency,
                    'value'    => array(
                        '@type'    => 'QuantitativeValue',
                        'value'    => $numeric_salary,
                        'unitText' => 'YEAR',
                    ),
                );
            }
            // If $numeric_salary === 0 (ambiguous format), baseSalary is simply omitted
        }

        } // end currency-known branch
    }

    echo '<script type="application/ld+json">'
        . wp_json_encode( $schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE )
        . '</script>' . "\n";
}

/* ═══════════════════════════════════════════════════════════════════════════
   6. ORGANISATION SCHEMA on homepage
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_org_schema', 10 );

function tj_add_org_schema() {
    if ( ! ( is_front_page() || is_home() ) ) {
        return;
    }

    $custom_logo_id = get_theme_mod( 'custom_logo' );
    $logo_url       = '';
    if ( $custom_logo_id ) {
        $logo_data = wp_get_attachment_image_src( $custom_logo_id, 'full' );
        $logo_url  = $logo_data ? $logo_data[0] : '';
    }

    $schema = array(
        '@context'    => 'https://schema.org',
        '@type'       => 'WebSite',
        'name'        => get_bloginfo( 'name' ),
        'url'         => home_url( '/' ),
        'description' => get_bloginfo( 'description' ),
        'potentialAction' => array(
            '@type'       => 'SearchAction',
            'target'      => array(
                '@type'       => 'EntryPoint',
                'urlTemplate' => home_url( '/?s={search_term_string}' ),
            ),
            'query-input' => 'required name=search_term_string',
        ),
    );

    if ( $logo_url ) {
        $schema['image'] = $logo_url;
    }

    echo '<script type="application/ld+json">'
        . wp_json_encode( $schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE )
        . '</script>' . "\n";
}

/* ═══════════════════════════════════════════════════════════════════════════
   7. FIX "INTERNSHIPS" MENU LINK pointing to cybersecurity
   ═══════════════════════════════════════════════════════════════════════════ */

add_filter( 'wp_nav_menu_objects', 'tj_fix_internship_menu_link', 10, 2 );

function tj_fix_internship_menu_link( $items, $args ) {
    foreach ( $items as $item ) {
        // If menu item says "Internships" but URL has cybersecurity — fix it
        if (
            strtolower( $item->title ) === 'internships' &&
            strpos( $item->url, 'cybersecurity' ) !== false
        ) {
            $item->url = str_replace(
                'job_listing_category=cybersecurity',
                'job_listing_category=internships',
                $item->url
            );
        }
    }
    return $items;
}

/* ═══════════════════════════════════════════════════════════════════════════
   8. CANONICAL URL  (prevent duplicate content)
   ═══════════════════════════════════════════════════════════════════════════ */

add_action( 'wp_head', 'tj_add_canonical', 4 );

function tj_add_canonical() {
    if ( defined( 'RANK_MATH_VERSION' ) || defined( 'WPSEO_VERSION' ) ) {
        return; // Let SEO plugin handle it
    }

    $canonical = '';

    if ( is_singular() ) {
        $canonical = get_permalink();
    } elseif ( is_front_page() || is_home() ) {
        $canonical = home_url( '/' );
    } elseif ( is_archive() ) {
        $canonical = get_term_link( get_queried_object() );
        if ( is_wp_error( $canonical ) ) {
            $canonical = '';
        }
    }

    if ( $canonical ) {
        echo '<link rel="canonical" href="' . esc_url( $canonical ) . '">' . "\n";
    }
}

/* ═══════════════════════════════════════════════════════════════════════════
   9. LAZY LOADING FOR COMPANY LOGOS  (HTML attribute — correct approach)
   ═══════════════════════════════════════════════════════════════════════════ */

add_filter( 'wp_get_attachment_image_attributes', 'tj_add_lazy_loading', 10, 3 );

function tj_add_lazy_loading( $attr, $attachment, $size ) {
    // Skip admin pages entirely
    if ( is_admin() ) {
        return $attr;
    }

    // Skip if WordPress has already set a loading attribute (eager or lazy)
    if ( isset( $attr['loading'] ) ) {
        // Only add data-placeholder if it's a base64 SVG placeholder
        if ( isset( $attr['src'] ) && strpos( $attr['src'], 'PHN2ZyB4bWxucz' ) !== false ) {
            $attr['data-placeholder'] = '1';
        }
        return $attr;
    }

    // Only force lazy on company logos — never blanket-lazy job listing pages
    // (those have featured images / hero LCPs that should load eager).
    $is_company_logo = isset( $attr['class'] ) && (
        strpos( $attr['class'], 'company-logo' ) !== false ||
        strpos( $attr['class'], 'company_logo' ) !== false ||
        strpos( $attr['class'], 'job_listing-logo' ) !== false
    );

    if ( $is_company_logo ) {
        $attr['loading'] = 'lazy';
    }

    // Tag base64 SVG placeholders for lazy-load plugins regardless
    if ( isset( $attr['src'] ) && strpos( $attr['src'], 'PHN2ZyB4bWxucz' ) !== false ) {
        $attr['data-placeholder'] = '1';
    }

    return $attr;
}

/* ═══════════════════════════════════════════════════════════════════════════
   10. REMOVE QUERY STRINGS FROM STATIC ASSETS (minor perf boost)
   ═══════════════════════════════════════════════════════════════════════════ */

// Note: WordPress automatic ?ver= cache busting on local CSS/JS is intentionally
// left intact. Stripping it would force browsers and CDNs to keep serving stale
// menu-fix / master-fix files after every plugin or theme update.
// The micro-perf gain isn't worth shipping outdated assets to users.
